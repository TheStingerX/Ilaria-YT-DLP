"""Ilaria YT-DLP — Complete Desktop GUI for yt-dlp in the Ilaria AI design system."""
from __future__ import annotations

import ctypes
import json
import logging
from pathlib import Path
import sys

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSettings, Qt
from PySide6.QtGui import QCursor, QIcon, QPainter, QPainterPath, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QSplitter,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from command_builder import build_command, format_command_preview
from format_picker import FormatPickerDialog
from options_model import (
    BUILTIN_PRESETS,
    DownloadOptions,
    apply_preset_patch,
    list_user_presets,
    load_user_preset,
    save_user_preset,
)
from tabs.queue_panel import QueuePanel
from tabs.tab_advanced import AdvancedTab
from tabs.tab_audio_pp import AudioPostProcessTab
from tabs.tab_basic import BasicTab
from tabs.tab_console import ConsoleHistoryTab
from tabs.tab_network import NetworkAuthTab
from tabs.tab_playlist import PlaylistFiltersTab
from tabs.tab_sponsorblock import SponsorBlockTab
from tabs.tab_subs_meta import SubsMetaTab
from theme import (
    APP_ROOT,
    ASSETS_DIR,
    configure_combo,
    load_stylesheet,
    make_badge,
    make_button,
    make_card,
    make_label,
    set_badge,
)
from workers import DownloadWorker, ProbeWorker, ToolCheckWorker, UtilityWorker

PRESETS_DIR = APP_ROOT / "presets"
LOGS_DIR = APP_ROOT / "logs"
CONFIG_FILE = APP_ROOT / "config.json"


def _setup_logging() -> None:
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        filename=str(LOGS_DIR / "studio.log"),
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        encoding="utf-8",
    )


def _rounded_icon_pixmap(path: Path, size: int = 48) -> QPixmap:
    pix = QPixmap(str(path))
    if pix.isNull():
        return QPixmap()
    scaled = pix.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatioByExpanding, Qt.TransformationMode.SmoothTransformation)
    out = QPixmap(size, size)
    out.fill(Qt.GlobalColor.transparent)
    painter = QPainter(out)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    clip = QPainterPath()
    clip.addRoundedRect(0, 0, size, size, 12, 12)
    painter.setClipPath(clip)
    painter.drawPixmap(0, 0, scaled)
    painter.end()
    return out


class Studio(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Ilaria YT-DLP")
        ico = ASSETS_DIR / "icon.ico"
        png = ASSETS_DIR / "icon.png"
        if ico.is_file():
            self.setWindowIcon(QIcon(str(ico)))
        elif png.is_file():
            self.setWindowIcon(QIcon(str(png)))

        screen = QApplication.screenAt(QCursor.pos()) or QApplication.primaryScreen()
        available = screen.availableGeometry()
        compact = available.height() < 860
        self.setProperty("compact", compact)
        self.setMinimumSize(min(1040, available.width() - 24), min(640, available.height() - 48))
        self.setAcceptDrops(True)

        self.settings = QSettings("IlariaAI", "IlariaYTDLP")
        self.options = self._load_saved_options()
        self.tools_info: dict = {}
        self.download_worker: DownloadWorker | None = None
        self.probe_worker: ProbeWorker | None = None
        self._dying_probes: list[ProbeWorker] = []
        self.tool_worker: ToolCheckWorker | None = None
        self.util_worker: UtilityWorker | None = None
        self._closing = False

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        v_pad = 10 if compact else 16
        root.setContentsMargins(18, v_pad, 18, v_pad)
        root.setSpacing(8 if compact else 12)

        # --- Header ---
        header = QHBoxLayout()
        header.setSpacing(12)
        if png.is_file():
            logo = QLabel()
            logo.setFixedSize(46 if compact else 52, 46 if compact else 52)
            logo.setPixmap(_rounded_icon_pixmap(png, logo.width()))
            header.addWidget(logo, alignment=Qt.AlignmentFlag.AlignVCenter)

        titles = QVBoxLayout()
        titles.setSpacing(1)
        titles.addWidget(make_label("Ilaria YT-DLP", "compactTitle" if compact else "title"))
        titles.addWidget(make_label("Complete Video, Audio, Metadata & SponsorBlock Download Suite", "muted"))
        header.addLayout(titles, 1)

        badges = QHBoxLayout()
        badges.setSpacing(6)
        self.badge_ytdlp = make_badge("yt-dlp: checking…", "badge")
        self.badge_ffmpeg = make_badge("FFmpeg: checking…", "badge")
        self.badge_js = make_badge("JS Runtime: checking…", "badge")
        badges.addWidget(self.badge_ytdlp, 0, Qt.AlignmentFlag.AlignVCenter)
        badges.addWidget(self.badge_ffmpeg, 0, Qt.AlignmentFlag.AlignVCenter)
        badges.addWidget(self.badge_js, 0, Qt.AlignmentFlag.AlignVCenter)
        header.addLayout(badges)
        root.addLayout(header)

        # --- Preset & Config Toolbar Card ---
        preset_frame = QFrame()
        preset_frame.setObjectName("card")
        preset_lay = QHBoxLayout(preset_frame)
        preset_lay.setContentsMargins(14, 8, 14, 8)
        preset_lay.setSpacing(8)
        preset_lay.addWidget(make_label("Preset:", "brand"))
        self.preset_combo = configure_combo(QComboBox())
        self.preset_combo.setMinimumWidth(270)
        self._populate_presets()
        preset_lay.addWidget(self.preset_combo, 1)
        preset_lay.addWidget(make_button("Apply preset", self._apply_selected_preset))
        preset_lay.addWidget(make_button("Save preset…", self._save_custom_preset))
        preset_lay.addWidget(make_button("Import JSON…", self._import_json_config))
        preset_lay.addWidget(make_button("Export JSON…", self._export_json_config))
        preset_lay.addWidget(make_button("Reset defaults", self._reset_defaults))
        root.addWidget(preset_frame)

        # --- Main Splitter (Queue Left | Options Tabs Right) ---
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        root.addWidget(splitter, 1)

        self.queue_panel = QueuePanel(compact=compact)
        self.queue_panel.setMinimumWidth(340)
        self.queue_panel.queue_changed.connect(self._on_queue_changed)
        self.queue_panel.analyze_requested.connect(self._start_probe)
        self.queue_panel.probe_cancel_requested.connect(self._cancel_probe)
        self.queue_panel.open_format_picker_requested.connect(self._open_format_picker)
        splitter.addWidget(self.queue_panel)

        right_card, right_lay = make_card("", compact=True)
        right_lay.setContentsMargins(10, 10, 10, 10)
        self.tabs = QTabWidget()
        self.tabs.tabBar().setUsesScrollButtons(True)
        self.tabs.tabBar().setElideMode(Qt.TextElideMode.ElideNone)
        right_lay.addWidget(self.tabs, 1)
        splitter.addWidget(right_card)

        splitter.setStretchFactor(0, 2)
        splitter.setStretchFactor(1, 5)
        splitter.setSizes([380, 840])

        self.tab_basic = BasicTab(compact=compact)
        self.tab_audio_pp = AudioPostProcessTab(compact=compact)
        self.tab_subs_meta = SubsMetaTab(compact=compact)
        self.tab_playlist = PlaylistFiltersTab(compact=compact)
        self.tab_sponsorblock = SponsorBlockTab(compact=compact)
        self.tab_network = NetworkAuthTab(compact=compact)
        self.tab_advanced = AdvancedTab(compact=compact)
        self.tab_console = ConsoleHistoryTab(compact=compact)

        self.option_tabs = (
            self.tab_basic,
            self.tab_audio_pp,
            self.tab_subs_meta,
            self.tab_playlist,
            self.tab_sponsorblock,
            self.tab_network,
            self.tab_advanced,
        )
        self.tab_basic.mode_changed.connect(self._on_basic_mode_changed)
        self.tab_basic.audio_settings_changed.connect(self._on_basic_audio_changed)
        self.tab_audio_pp.audio_settings_changed.connect(self._on_pp_audio_changed)
        for tab in self.option_tabs:
            tab.changed.connect(self._on_options_changed)

        self.tab_network.detect_impersonate_requested.connect(lambda: self._run_utility("impersonate"))
        self.tab_advanced.update_ytdlp_requested.connect(lambda ch: self._run_utility("update", ch))
        self.tab_advanced.clear_cache_requested.connect(lambda: self._run_utility("rm_cache"))

        self.tabs.addTab(self.tab_basic, "General && Formats")
        self.tabs.addTab(self.tab_audio_pp, "Audio && PP")
        self.tabs.addTab(self.tab_subs_meta, "Subs && Files")
        self.tabs.addTab(self.tab_playlist, "Playlist && Filters")
        self.tabs.addTab(self.tab_sponsorblock, "SponsorBlock")
        self.tabs.addTab(self.tab_network, "Network && Auth")
        self.tabs.addTab(self.tab_advanced, "Advanced && CLI")
        self.tabs.addTab(self.tab_console, "Log && History")

        # --- Bottom Progress & Action Bar ---
        bottom_card = QFrame()
        bottom_card.setObjectName("card")
        bottom_lay = QVBoxLayout(bottom_card)
        bottom_lay.setContentsMargins(16, 10, 16, 10)
        bottom_lay.setSpacing(8)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 1000)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setFixedHeight(7)
        bottom_lay.addWidget(self.progress_bar)

        self.progress_anim = QPropertyAnimation(self.progress_bar, b"value", self)
        self.progress_anim.setDuration(220)
        self.progress_anim.setEasingCurve(QEasingCurve.Type.OutCubic)

        act_row = QHBoxLayout()
        act_row.setSpacing(8)
        self.status_label = make_label("Add one or more URLs to begin.", "muted")
        self.status_label.setWordWrap(True)
        act_row.addWidget(self.status_label, 1)

        self.metrics_badge = make_badge("Ready", "badge")
        act_row.addWidget(self.metrics_badge)

        self.sim_btn = make_button("Simulate (-s)", lambda: self.start_downloads(simulate_once=True))
        self.cancel_btn = make_button("Cancel", self.cancel_active_task, "danger")
        self.start_btn = make_button("Start Download", lambda: self.start_downloads(simulate_once=False), "primary")
        act_row.addWidget(self.sim_btn)
        act_row.addWidget(self.cancel_btn)
        act_row.addWidget(self.start_btn)
        bottom_lay.addLayout(act_row)
        root.addWidget(bottom_card)

        # Load options into UI and resize gracefully
        self._load_all_tabs(self.options)
        self._update_command_preview()
        self._refresh_action_buttons()

        width = min(1340, available.width() - 32)
        height = min(860 if not compact else available.height() - 42, available.height() - 40)
        self.resize(width, height)
        self.move(
            available.x() + (available.width() - width) // 2,
            available.y() + max(4, (available.height() - height - 24) // 2),
        )
        self.restoreGeometry(self.settings.value("geometry", b""))

        self._run_tool_check()

    # ------------------------------------------------------------------
    # Persistence & Presets
    # ------------------------------------------------------------------
    def _load_saved_options(self) -> DownloadOptions:
        opts = DownloadOptions()
        if CONFIG_FILE.is_file():
            try:
                data = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
                opts = DownloadOptions.from_dict(data)
            except Exception as exc:
                logging.warning("Failed to load config.json: %s", exc)
        # Always start in Video + Audio mode by default
        opts.mode = "video_audio"
        opts.extract_audio = False
        return opts

    def _save_config_file(self) -> None:
        try:
            self._collect_all_tabs()
            CONFIG_FILE.write_text(
                json.dumps(self.options.to_dict(), indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception as exc:
            logging.warning("Failed to save config.json: %s", exc)

    def _populate_presets(self) -> None:
        current = self.preset_combo.currentData()
        self.preset_combo.clear()
        for name in BUILTIN_PRESETS:
            self.preset_combo.addItem(name, ("builtin", name))
        for name in list_user_presets(PRESETS_DIR):
            self.preset_combo.addItem(f"[Custom] {name}", ("user", name))
        if current:
            idx = self.preset_combo.findData(current)
            if idx >= 0:
                self.preset_combo.setCurrentIndex(idx)

    def _apply_selected_preset(self) -> None:
        data = self.preset_combo.currentData()
        if not data:
            return
        kind, name = data
        self._collect_all_tabs()
        if kind == "builtin":
            self.options = apply_preset_patch(self.options, BUILTIN_PRESETS[name])
        else:
            try:
                self.options = load_user_preset(PRESETS_DIR, name)
            except Exception as exc:
                QMessageBox.warning(self, "Preset Error", f"Could not load preset:\n{exc}")
                return
        self._load_all_tabs(self.options)
        self._update_command_preview()
        self.status_label.setText(f"Applied preset: {name}")

    def _save_custom_preset(self) -> None:
        name, ok = QInputDialog.getText(self, "Save Custom Preset", "Preset name:")
        if not ok or not name.strip():
            return
        self._collect_all_tabs()
        save_user_preset(PRESETS_DIR, name.strip(), self.options)
        self._populate_presets()
        idx = self.preset_combo.findData(("user", name.strip()))
        if idx >= 0:
            self.preset_combo.setCurrentIndex(idx)
        self.status_label.setText(f"Saved preset: {name.strip()}")

    def _import_json_config(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Import JSON Config", "", "JSON (*.json)")
        if not path:
            return
        try:
            raw = json.loads(Path(path).read_text(encoding="utf-8"))
            self.options = DownloadOptions.from_dict(raw)
            self._load_all_tabs(self.options)
            self._update_command_preview()
            self.status_label.setText(f"Imported configuration from {Path(path).name}")
        except Exception as exc:
            QMessageBox.warning(self, "Import Error", f"Invalid JSON file:\n{exc}")

    def _export_json_config(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Export JSON Config", "ilaria_ytdlp_preset.json", "JSON (*.json)")
        if not path:
            return
        self._collect_all_tabs()
        Path(path).write_text(json.dumps(self.options.to_dict(), indent=2, ensure_ascii=False), encoding="utf-8")
        self.status_label.setText(f"Exported configuration to {Path(path).name}")

    def _reset_defaults(self) -> None:
        self.options = DownloadOptions()
        self._load_all_tabs(self.options)
        self._update_command_preview()
        self.status_label.setText("Restored default settings (MP4).")

    # ------------------------------------------------------------------
    # Options Sync & Preview
    # ------------------------------------------------------------------
    def _on_basic_mode_changed(self, mode_val: str) -> None:
        is_audio = mode_val == "audio_only"
        fmt = self.tab_basic.audio_out_format.currentData() or "mp3"
        qual = self.tab_basic.audio_out_quality.currentData() or "0"
        self.tab_audio_pp.sync_from_basic(is_audio, fmt, qual)

    def _on_basic_audio_changed(self, fmt: str, qual: str) -> None:
        is_audio = self.tab_basic.mode.currentData() == "audio_only"
        self.tab_audio_pp.sync_from_basic(is_audio or self.tab_audio_pp.extract_audio.isChecked(), fmt, qual)
        self.tab_audio_pp.set_audio_only_mode(is_audio)

    def _on_pp_audio_changed(self, fmt: str, qual: str) -> None:
        self.tab_basic.sync_audio_settings(fmt, qual)

    def _load_all_tabs(self, opts: DownloadOptions) -> None:
        for tab in self.option_tabs:
            tab.load_options(opts)
        if opts.mode == "audio_only":
            self.tab_audio_pp.sync_from_basic(True, opts.audio_format, opts.audio_quality)
        else:
            self.tab_audio_pp.set_audio_only_mode(False)

    def _collect_all_tabs(self) -> None:
        for tab in self.option_tabs:
            tab.save_options(self.options)

    def _on_options_changed(self) -> None:
        self._collect_all_tabs()
        self._update_command_preview()

    def _on_queue_changed(self) -> None:
        self._update_command_preview()
        self._refresh_action_buttons()

    def _update_command_preview(self) -> None:
        urls = self.queue_panel.all_urls() or ["<URL>"]
        cmd = build_command(urls, self.options, for_execution=False)
        self.tab_advanced.set_command_preview(format_command_preview(cmd, mask_secrets=True))

    # ------------------------------------------------------------------
    # Tool Detection & Utilities
    # ------------------------------------------------------------------
    def _run_tool_check(self) -> None:
        self.tool_worker = ToolCheckWorker(
            self.options.ytdlp_path,
            self.options.ffmpeg_location,
            self,
        )
        self.tool_worker.checked.connect(self._on_tools_checked)
        self.tool_worker.finished.connect(self._clear_tool_worker)
        self.tool_worker.start()

    def _on_tools_checked(self, info: dict) -> None:
        self.tools_info = info
        ver = info.get("ytdlp_version")
        if info.get("ytdlp_path") and ver:
            set_badge(self.badge_ytdlp, f"yt-dlp {ver}", "badgeOk")
        elif info.get("ytdlp_path"):
            set_badge(self.badge_ytdlp, "yt-dlp OK", "badgeOk")
        else:
            set_badge(self.badge_ytdlp, "yt-dlp missing", "badgeErr")

        if info.get("ffmpeg_path"):
            set_badge(self.badge_ffmpeg, "FFmpeg OK", "badgeOk")
        else:
            set_badge(self.badge_ffmpeg, "FFmpeg missing", "badgeWarn")

        js_name = info.get("js_runtime")
        if js_name:
            set_badge(self.badge_js, f"JS: {js_name}", "badgeOk")
        else:
            set_badge(self.badge_js, "JS: none", "badgeWarn")

        self._refresh_action_buttons()

    def _clear_tool_worker(self) -> None:
        if self.tool_worker:
            self.tool_worker.deleteLater()
            self.tool_worker = None

    def _run_utility(self, action: str, extra: str = "") -> None:
        if self._is_busy():
            return
        self._collect_all_tabs()
        self.status_label.setText("Running system utility…")
        self.util_worker = UtilityWorker(action, self.options.ytdlp_path, extra, self)
        self.util_worker.output_line.connect(self.tab_console.append_log)
        self.util_worker.targets_detected.connect(self.tab_network.populate_impersonate_targets)
        self.util_worker.finished_report.connect(self._on_utility_finished)
        self.util_worker.finished.connect(self._clear_util_worker)
        self._refresh_action_buttons()
        self.util_worker.start()

    def _on_utility_finished(self, ok: bool, summary: str) -> None:
        self.status_label.setText(summary)
        self.tab_console.append_log(summary, "ok" if ok else "error")
        self._run_tool_check()

    def _clear_util_worker(self) -> None:
        if self.util_worker:
            self.util_worker.deleteLater()
            self.util_worker = None
        self._refresh_action_buttons()

    # ------------------------------------------------------------------
    # Probe & Format Picker
    # ------------------------------------------------------------------
    def _cancel_probe(self) -> None:
        if self.probe_worker is not None:
            old = self.probe_worker
            self.probe_worker = None
            for sig in (old.quick_preview, old.probed, old.failed, old.finished):
                try:
                    sig.disconnect()
                except (RuntimeError, TypeError):
                    pass
            old.requestInterruption()
            self._dying_probes.append(old)
            old.finished.connect(lambda w=old: self._finalize_dying_probe(w))

    def _finalize_dying_probe(self, worker: ProbeWorker) -> None:
        if worker in self._dying_probes:
            self._dying_probes.remove(worker)
        worker.deleteLater()

    def _start_probe(self, url: str) -> None:
        if self._is_busy():
            return
        self._cancel_probe()
        self._collect_all_tabs()
        self.status_label.setText(f"Analyzing media: {url}")
        self.probe_worker = ProbeWorker(url, self.options, self)
        self.probe_worker.quick_preview.connect(self._on_probe_quick)
        self.probe_worker.probed.connect(self._on_probe_ok)
        self.probe_worker.failed.connect(self._on_probe_err)
        self.probe_worker.finished.connect(self._clear_probe_worker)
        self._refresh_action_buttons()
        self.probe_worker.start()

    def _on_probe_quick(self, url: str, quick_info: dict, thumb_bytes: bytes) -> None:
        self.queue_panel.set_quick_preview(url, quick_info, thumb_bytes)
        title = quick_info.get("title") or url
        self.status_label.setText(f"Loading stream formats: {title}")

    def _on_probe_ok(self, url: str, info: dict, thumb_bytes: bytes) -> None:
        self.queue_panel.set_probe_result(url, info, thumb_bytes)
        title = info.get("title") or url
        self.status_label.setText(f"Ready: {title}")

    def _on_probe_err(self, url: str, error: str) -> None:
        self.queue_panel.set_probe_error(url, error)
        self.tab_console.append_log(f"Analysis failed ({url}): {error}", "error")
        self.status_label.setText("Analysis failed. Check Log & History for details.")

    def _clear_probe_worker(self) -> None:
        sender = self.sender()
        if self.probe_worker is not None and (sender is None or sender is self.probe_worker):
            self.probe_worker.deleteLater()
            self.probe_worker = None
        self._refresh_action_buttons()

    def _open_format_picker(self, url: str) -> None:
        info = self.queue_panel.get_cached_probe(url)
        if not info:
            return
        self._collect_all_tabs()
        dlg = FormatPickerDialog(info, current_format=self.options.custom_format, parent=self)
        if dlg.exec() == FormatPickerDialog.DialogCode.Accepted:
            self.tab_basic.set_custom_format(dlg.selected_format)
            if dlg.selected_sub_langs:
                self.tab_subs_meta.set_sub_langs(dlg.selected_sub_langs)
            for sec in dlg.selected_sections:
                self.tab_playlist.append_section(sec)
            self._collect_all_tabs()
            self._update_command_preview()
            self.status_label.setText("Applied selected format/subtitle/chapter choices.")

    # ------------------------------------------------------------------
    # Downloads Execution
    # ------------------------------------------------------------------
    def _is_busy(self) -> bool:
        return any(w is not None for w in (self.download_worker, self.util_worker))

    def _refresh_action_buttons(self) -> None:
        busy = self._is_busy()
        has_items = len(self.queue_panel.all_items()) > 0
        has_ytdlp = bool(self.tools_info.get("ytdlp_path") or self.options.ytdlp_path)
        self.queue_panel.set_busy(busy)
        self.start_btn.setEnabled(has_items and not busy and has_ytdlp)
        self.sim_btn.setEnabled(has_items and not busy and has_ytdlp)
        self.cancel_btn.setEnabled(
            self.download_worker is not None and not self.download_worker.isInterruptionRequested()
        )

    def start_downloads(self, simulate_once: bool = False) -> None:
        items = self.queue_panel.all_items()
        if not items or self._is_busy():
            return
        self._cancel_probe()
        self._collect_all_tabs()
        run_opts = self.options.copy()
        if simulate_once:
            run_opts.simulate = True
            self.tab_console.append_log("▶ Starting simulation (-s) without writing files…", "accent")

        self.queue_panel.reset_statuses()
        self._animate_progress(0)
        set_badge(self.metrics_badge, "Starting…", "badge")
        self.status_label.setText(f"Starting queue of {len(items)} items…")

        self.download_worker = DownloadWorker(items, run_opts, self)
        self.download_worker.item_started.connect(self._on_dl_item_started)
        self.download_worker.progress_updated.connect(self._on_dl_progress)
        self.download_worker.file_completed.connect(self._on_dl_file_completed)
        self.download_worker.item_finished.connect(self._on_dl_item_finished)
        self.download_worker.log_line.connect(self.tab_console.append_log)
        self.download_worker.batch_finished.connect(self._on_dl_batch_finished)
        self.download_worker.finished.connect(self._clear_dl_worker)
        self._refresh_action_buttons()
        self.download_worker.start()

    def _on_dl_item_started(self, row_id: int, url: str) -> None:
        self.queue_panel.set_item_status(row_id, "Running")
        self.status_label.setText(f"Downloading: {url}")

    def _on_dl_progress(self, _row_id: int, pct: float, speed_s: str, eta_s: str, detail: str) -> None:
        if pct < 0:
            self._animate_progress(-1)
            set_badge(self.metrics_badge, f"{speed_s} · ETA {eta_s}", "badge")
        else:
            self._animate_progress(round(pct * 10))
            set_badge(self.metrics_badge, f"{pct:.1f}% · {speed_s} · ETA {eta_s}", "badge")
        self.status_label.setText(detail)

    def _on_dl_file_completed(self, _row_id: int, path: str) -> None:
        self.tab_console.add_completed_file(path)

    def _on_dl_item_finished(self, row_id: int, success: bool, msg: str) -> None:
        status = "Done" if success else ("Cancelled" if msg == "Cancelled" else "Error")
        self.queue_panel.set_item_status(row_id, status)

    def _on_dl_batch_finished(self, completed: int, total: int, cancelled: bool) -> None:
        if cancelled:
            self.status_label.setText(f"Cancelled by user ({completed}/{total} completed).")
            set_badge(self.metrics_badge, "Cancelled", "badgeWarn")
        elif completed == total:
            self.status_label.setText(f"Completed {completed}/{total} items.")
            set_badge(self.metrics_badge, "Done", "badgeOk")
            self._animate_progress(1000)
        else:
            self.status_label.setText(f"Finished: {completed}/{total} completed. Check Log & History for errors.")
            set_badge(self.metrics_badge, "With errors", "badgeErr")

    def _clear_dl_worker(self) -> None:
        if self.download_worker:
            self.download_worker.deleteLater()
            self.download_worker = None
        self._refresh_action_buttons()
        if self._closing:
            self.close()

    def cancel_active_task(self) -> None:
        if self.download_worker:
            self.download_worker.requestInterruption()
            self.status_label.setText("Cancelling download…")
        elif self.probe_worker:
            self.probe_worker.requestInterruption()
            self.status_label.setText("Cancelling analysis…")
        self._refresh_action_buttons()

    def _animate_progress(self, value: int) -> None:
        if value < 0:
            self.progress_anim.stop()
            self.progress_bar.setRange(0, 0)
            return
        if self.progress_bar.maximum() == 0:
            self.progress_bar.setRange(0, 1000)
            self.progress_bar.setValue(0)
        self.progress_anim.stop()
        self.progress_anim.setStartValue(self.progress_bar.value())
        self.progress_anim.setEndValue(max(0, min(1000, value)))
        self.progress_anim.start()

    # ------------------------------------------------------------------
    # Drag & Drop + Close
    # ------------------------------------------------------------------
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls() or event.mimeData().hasText():
            event.acceptProposedAction()

    def dropEvent(self, event):
        mime = event.mimeData()
        urls_to_add: list[str] = []
        if mime.hasUrls():
            for qurl in mime.urls():
                if qurl.isLocalFile():
                    p = Path(qurl.toLocalFile())
                    if p.suffix.lower() == ".txt":
                        self.queue_panel.import_file_path(p)
                else:
                    s = qurl.toString().strip()
                    if s:
                        urls_to_add.append(s)
        elif mime.hasText():
            urls_to_add.extend(mime.text().splitlines())

        if urls_to_add:
            self.queue_panel.add_urls(urls_to_add)
        event.acceptProposedAction()

    def closeEvent(self, event):
        if self._is_busy():
            ans = QMessageBox.question(
                self,
                "Operation in Progress",
                "An active task is still running. Cancel it and close Ilaria YT-DLP?",
            )
            if ans != QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self._closing = True
            self.cancel_active_task()
            event.ignore()
            return

        self._cancel_probe()
        for w in list(self._dying_probes):
            if w.isRunning():
                w.wait(2000)
        if self.tool_worker and self.tool_worker.isRunning():
            self.tool_worker.wait(2000)

        self._save_config_file()
        self.settings.setValue("geometry", self.saveGeometry())
        super().closeEvent(event)


def main():
    _setup_logging()
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("Ilaria.YTDLP")
    app = QApplication(sys.argv)
    app.setApplicationDisplayName("Ilaria YT-DLP")
    ico = ASSETS_DIR / "icon.ico"
    png = ASSETS_DIR / "icon.png"
    if ico.is_file():
        app.setWindowIcon(QIcon(str(ico)))
    elif png.is_file():
        app.setWindowIcon(QIcon(str(png)))
    app.setStyleSheet(load_stylesheet())
    win = Studio()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
