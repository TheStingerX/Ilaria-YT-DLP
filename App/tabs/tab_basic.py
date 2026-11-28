"""Tab 1: General & Formats."""
from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QUrl, Signal
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QWidget,
)

from options_model import AUDIO_QUALITY_CHOICES, DownloadOptions
from theme import (
    configure_combo,
    make_button,
    make_label,
    make_scroll_tab,
    make_subcard,
    make_switch_row,
    set_combo_data_or_append,
)


class BasicTab(QWidget):
    changed = Signal()
    mode_changed = Signal(str)
    audio_settings_changed = Signal(str, str)

    def __init__(self, compact: bool = False, parent=None):
        super().__init__(parent)
        self._loading = False

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll, _content, layout = make_scroll_tab(compact)
        outer.addWidget(scroll)

        # --- Output Folder ---
        dest_card, dest_lay = make_subcard("Output Folder (-P)")
        row_dir = QHBoxLayout()
        row_dir.setSpacing(8)
        self.output_dir = QLineEdit()
        self.output_dir.setToolTip("Main output directory (-P)")
        self.output_dir.textChanged.connect(self._emit_changed)
        row_dir.addWidget(self.output_dir, 1)
        row_dir.addWidget(make_button("Browse…", self._browse_dir))
        row_dir.addWidget(make_button("Open", self._open_dir))
        dest_lay.addLayout(row_dir)
        layout.addWidget(dest_card)

        # --- Mode & Quality ---
        fmt_card, fmt_lay = make_subcard("Mode & Video/Audio Quality")
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(8)
        grid.setColumnStretch(0, 1)
        grid.setColumnStretch(1, 1)

        grid.addWidget(make_label("Download mode", "muted"), 0, 0)
        self.mode = configure_combo(QComboBox())
        self.mode.addItem("Video + Audio (Best)", "video_audio")
        self.mode.addItem("Audio Only", "audio_only")
        self.mode.addItem("Video Only (Muted)", "video_only")
        self.mode.addItem("Custom format (-f)", "custom")
        self.mode.addItem("yt-dlp Preset Alias (-t)", "preset_alias")
        self.mode.setToolTip("Selects the yt-dlp -f format expression or -t preset alias")
        self.mode.currentIndexChanged.connect(self._on_mode_changed)
        grid.addWidget(self.mode, 1, 0)

        grid.addWidget(make_label("Preset Alias (-t)", "muted"), 0, 1)
        self.preset_alias = configure_combo(QComboBox())
        for label_txt, val in (
            ("None", ""),
            ("mp4 (Compatible H.264 + AAC)", "mp4"),
            ("mkv (MKV Merge/Remux)", "mkv"),
            ("mp3 (MP3 Extraction)", "mp3"),
            ("aac (AAC Extraction)", "aac"),
            ("sleep (Anti-rate-limit delays)", "sleep"),
        ):
            self.preset_alias.addItem(label_txt, val)
        self.preset_alias.setToolTip("-t / --preset-alias")
        self.preset_alias.currentIndexChanged.connect(self._emit_changed)
        grid.addWidget(self.preset_alias, 1, 1)

        # Video resolution & FPS (hidden in Audio Only mode)
        self.res_label = make_label("Max resolution", "muted")
        grid.addWidget(self.res_label, 2, 0)
        self.max_resolution = configure_combo(QComboBox())
        for label_txt, val in (
            ("Best available", "best"),
            ("8K (4320p)", "4320"),
            ("4K (2160p)", "2160"),
            ("1440p (QHD)", "1440"),
            ("1080p (Full HD)", "1080"),
            ("720p (HD)", "720"),
            ("480p (SD)", "480"),
            ("360p", "360"),
            ("240p", "240"),
            ("Worst (Lowest)", "worst"),
        ):
            self.max_resolution.addItem(label_txt, val)
        self.max_resolution.setToolTip("[height<=N] constraint in -f selector")
        self.max_resolution.currentIndexChanged.connect(self._emit_changed)
        grid.addWidget(self.max_resolution, 3, 0)

        self.fps_label = make_label("Max FPS", "muted")
        grid.addWidget(self.fps_label, 2, 1)
        self.max_fps = configure_combo(QComboBox())
        self.max_fps.addItem("Any FPS", "any")
        self.max_fps.addItem("Max 60 FPS", "60")
        self.max_fps.addItem("Max 30 FPS", "30")
        self.max_fps.setToolTip("[fps<=N] constraint in -f selector")
        self.max_fps.currentIndexChanged.connect(self._emit_changed)
        grid.addWidget(self.max_fps, 3, 1)

        # Audio-only output format & quality (shown ONLY in Audio Only mode in same cells)
        self.audio_out_label = make_label("Audio output format (-x --audio-format)", "muted")
        grid.addWidget(self.audio_out_label, 2, 0)
        self.audio_out_format = configure_combo(QComboBox())
        for label_txt, val in (
            ("MP3", "mp3"),
            ("M4A", "m4a"),
            ("FLAC (Lossless)", "flac"),
            ("WAV", "wav"),
            ("Opus", "opus"),
            ("AAC", "aac"),
            ("Vorbis (OGG)", "vorbis"),
            ("ALAC", "alac"),
            ("Best native audio", "best"),
        ):
            self.audio_out_format.addItem(label_txt, val)
        self.audio_out_format.setToolTip("Output format when downloading Audio Only (-x --audio-format)")
        self.audio_out_format.currentIndexChanged.connect(self._on_audio_control_changed)
        grid.addWidget(self.audio_out_format, 3, 0)

        self.audio_qual_label = make_label("Audio quality & bitrate (--audio-quality)", "muted")
        grid.addWidget(self.audio_qual_label, 2, 1)
        self.audio_out_quality = configure_combo(QComboBox())
        for label_txt, val in AUDIO_QUALITY_CHOICES:
            self.audio_out_quality.addItem(label_txt, val)
        self.audio_out_quality.setToolTip("--audio-quality: choose VBR quality (0=best..10=lowest) or CBR bitrate (e.g. 320K, 192K)")
        self.audio_out_quality.currentIndexChanged.connect(self._on_audio_control_changed)
        grid.addWidget(self.audio_out_quality, 3, 1)

        self.vcodec_label = make_label("Preferred Video Codec (-S)", "muted")
        grid.addWidget(self.vcodec_label, 4, 0)
        self.video_codec = configure_combo(QComboBox())
        for label_txt, val in (
            ("Automatic", "auto"),
            ("H.264 / AVC (Compatibility)", "h264"),
            ("VP9", "vp9"),
            ("AV1 (High efficiency)", "av01"),
            ("H.265 / HEVC", "h265"),
        ):
            self.video_codec.addItem(label_txt, val)
        self.video_codec.setToolTip("Format sort preference -S vcodec:<codec>")
        self.video_codec.currentIndexChanged.connect(self._emit_changed)
        grid.addWidget(self.video_codec, 5, 0)

        grid.addWidget(make_label("Preferred Audio Codec (-S)", "muted"), 4, 1)
        self.audio_codec = configure_combo(QComboBox())
        for label_txt, val in (
            ("Automatic", "auto"),
            ("AAC (m4a / MP4)", "aac"),
            ("Opus (WebM / MKV)", "opus"),
            ("MP3", "mp3"),
            ("FLAC", "flac"),
            ("Vorbis", "vorbis"),
        ):
            self.audio_codec.addItem(label_txt, val)
        self.audio_codec.setToolTip("Format sort preference -S acodec:<codec>")
        self.audio_codec.currentIndexChanged.connect(self._emit_changed)
        grid.addWidget(self.audio_codec, 5, 1)

        self.merge_label = make_label("Merge Container (--merge-output-format)", "muted")
        grid.addWidget(self.merge_label, 6, 0)
        self.merge_output_format = configure_combo(QComboBox())
        for label_txt, val in (
            ("Automatic", "auto"),
            ("MP4 (Default)", "mp4"),
            ("MKV", "mkv"),
            ("WebM", "webm"),
            ("MOV", "mov"),
            ("AVI", "avi"),
            ("FLV", "flv"),
        ):
            self.merge_output_format.addItem(label_txt, val)
        self.merge_output_format.setToolTip("--merge-output-format")
        self.merge_output_format.currentIndexChanged.connect(self._emit_changed)
        grid.addWidget(self.merge_output_format, 7, 0)

        grid.addWidget(make_label("Check downloadable formats", "muted"), 6, 1)
        self.check_formats = configure_combo(QComboBox())
        self.check_formats.addItem("Default", "default")
        self.check_formats.addItem("Check (--check-formats)", "check")
        self.check_formats.addItem("Check all (--check-all-formats)", "check_all")
        self.check_formats.addItem("Do not check (--no-check-formats)", "no_check")
        self.check_formats.setToolTip("--check-formats / --check-all-formats / --no-check-formats")
        self.check_formats.currentIndexChanged.connect(self._emit_changed)
        grid.addWidget(self.check_formats, 7, 1)

        fmt_lay.addLayout(grid)
        layout.addWidget(fmt_card)

        # --- Selector & Advanced Sort ---
        adv_card, adv_lay = make_subcard("Format Selector (-f) & Sorting (-S)")
        adv_grid = QGridLayout()
        adv_grid.setHorizontalSpacing(12)
        adv_grid.setVerticalSpacing(8)
        adv_grid.setColumnStretch(0, 1)
        adv_grid.setColumnStretch(1, 1)

        adv_grid.addWidget(make_label("Format expression (-f)", "muted"), 0, 0)
        self.custom_format = QLineEdit()
        self.custom_format.setPlaceholderText("e.g. 137+140 or bv*[height<=1080]+ba/b")
        self.custom_format.setToolTip("-f / --format (overrides resolution/FPS when filled)")
        self.custom_format.textChanged.connect(self._emit_changed)
        adv_grid.addWidget(self.custom_format, 1, 0)

        adv_grid.addWidget(make_label("Custom sort order (-S)", "muted"), 0, 1)
        self.format_sort = QLineEdit()
        self.format_sort.setPlaceholderText("e.g. res,fps,hdr:12,codec:av1:vp9:h264")
        self.format_sort.setToolTip("-S / --format-sort")
        self.format_sort.textChanged.connect(self._emit_changed)
        adv_grid.addWidget(self.format_sort, 1, 1)
        adv_lay.addLayout(adv_grid)

        sw1, self.format_sort_force = make_switch_row(
            "Force sort order (-S-force)",
            "Give -S sort order precedence over default fields.",
            tooltip="--format-sort-force",
        )
        sw2, self.format_sort_reset = make_switch_row(
            "Reset default sort order",
            "Disregard previous sort order and start fresh (--format-sort-reset).",
            tooltip="--format-sort-reset",
        )
        sw3, self.prefer_free_formats = make_switch_row(
            "Prefer free formats",
            "Prefer open video containers over non-free ones of equal quality (--prefer-free-formats).",
            tooltip="--prefer-free-formats",
        )
        sw4, self.video_multistreams = make_switch_row(
            "Allow multiple video streams",
            "Merge multiple video tracks into one output file (--video-multistreams).",
            tooltip="--video-multistreams",
        )
        sw5, self.audio_multistreams = make_switch_row(
            "Allow multiple audio streams",
            "Merge multiple audio tracks into one output file (--audio-multistreams).",
            tooltip="--audio-multistreams",
        )
        for row, sw in (
            (sw1, self.format_sort_force),
            (sw2, self.format_sort_reset),
            (sw3, self.prefer_free_formats),
            (sw4, self.video_multistreams),
            (sw5, self.audio_multistreams),
        ):
            sw.toggled.connect(self._emit_changed)
            adv_lay.addWidget(row)

        layout.addWidget(adv_card)
        layout.addStretch()
        self._apply_mode_visibility("video_audio")

    def _emit_changed(self, *_args):
        if not self._loading:
            self.changed.emit()

    def _on_audio_control_changed(self, *_args):
        if not self._loading:
            fmt = self.audio_out_format.currentData() or "mp3"
            qual = self.audio_out_quality.currentData() or "0"
            self.audio_settings_changed.emit(fmt, qual)
            self.changed.emit()

    def _apply_mode_visibility(self, mode_val: str) -> None:
        is_audio = mode_val == "audio_only"
        is_video = mode_val in ("video_audio", "video_only")

        for w in (self.audio_out_label, self.audio_out_format, self.audio_qual_label, self.audio_out_quality):
            w.setVisible(is_audio)

        for w in (
            self.res_label, self.max_resolution,
            self.fps_label, self.max_fps,
            self.vcodec_label, self.video_codec,
            self.merge_label, self.merge_output_format,
        ):
            w.setVisible(not is_audio)

        self.preset_alias.setEnabled(mode_val == "preset_alias")
        self.max_resolution.setEnabled(is_video)
        self.max_fps.setEnabled(is_video)
        self.video_multistreams.setEnabled(not is_audio)

    def _on_mode_changed(self, *_args):
        m = self.mode.currentData()
        self._apply_mode_visibility(m)
        if not self._loading:
            self.mode_changed.emit(m)
            self.changed.emit()

    def _browse_dir(self):
        chosen = QFileDialog.getExistingDirectory(
            self, "Select Output Folder", self.output_dir.text().strip()
        )
        if chosen:
            self.output_dir.setText(chosen)

    def _open_dir(self):
        path = Path(self.output_dir.text().strip() or ".")
        path.mkdir(parents=True, exist_ok=True)
        if os.name == "nt":
            os.startfile(str(path))
        else:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))

    def set_custom_format(self, fmt: str):
        self.custom_format.setText(fmt)
        if fmt and self.mode.currentData() in ("preset_alias", "audio_only"):
            idx = self.mode.findData("custom")
            if idx >= 0:
                self.mode.setCurrentIndex(idx)

    def sync_audio_settings(self, audio_format: str, audio_quality: str) -> None:
        self._loading = True
        try:
            idx = self.audio_out_format.findData(audio_format)
            self.audio_out_format.setCurrentIndex(max(0, idx))
            set_combo_data_or_append(self.audio_out_quality, audio_quality, "0")
        finally:
            self._loading = False

    def load_options(self, opts: DownloadOptions) -> None:
        self._loading = True
        try:
            self.output_dir.setText(opts.output_dir)
            self.mode.setCurrentIndex(max(0, self.mode.findData(opts.mode)))
            self.preset_alias.setCurrentIndex(max(0, self.preset_alias.findData(opts.preset_alias)))
            self.max_resolution.setCurrentIndex(max(0, self.max_resolution.findData(opts.max_resolution)))
            self.max_fps.setCurrentIndex(max(0, self.max_fps.findData(opts.max_fps)))
            self.audio_out_format.setCurrentIndex(max(0, self.audio_out_format.findData(opts.audio_format)))
            set_combo_data_or_append(self.audio_out_quality, opts.audio_quality, "0")
            self.video_codec.setCurrentIndex(max(0, self.video_codec.findData(opts.video_codec)))
            self.audio_codec.setCurrentIndex(max(0, self.audio_codec.findData(opts.audio_codec)))
            self.merge_output_format.setCurrentIndex(max(0, self.merge_output_format.findData(opts.merge_output_format)))
            self.check_formats.setCurrentIndex(max(0, self.check_formats.findData(opts.check_formats)))
            self.custom_format.setText(opts.custom_format)
            self.format_sort.setText(opts.format_sort)
            self.format_sort_force.setChecked(opts.format_sort_force)
            self.format_sort_reset.setChecked(opts.format_sort_reset)
            self.prefer_free_formats.setChecked(opts.prefer_free_formats)
            self.video_multistreams.setChecked(opts.video_multistreams)
            self.audio_multistreams.setChecked(opts.audio_multistreams)
            self._apply_mode_visibility(opts.mode)
        finally:
            self._loading = False

    def save_options(self, opts: DownloadOptions) -> None:
        opts.output_dir = self.output_dir.text().strip()
        opts.mode = self.mode.currentData()
        opts.preset_alias = self.preset_alias.currentData()
        opts.max_resolution = self.max_resolution.currentData()
        opts.max_fps = self.max_fps.currentData()
        opts.audio_format = self.audio_out_format.currentData() or "mp3"
        opts.audio_quality = self.audio_out_quality.currentData() or "0"
        opts.video_codec = self.video_codec.currentData()
        opts.audio_codec = self.audio_codec.currentData()
        opts.merge_output_format = self.merge_output_format.currentData()
        opts.check_formats = self.check_formats.currentData()
        opts.custom_format = self.custom_format.text().strip()
        opts.format_sort = self.format_sort.text().strip()
        opts.format_sort_force = self.format_sort_force.isChecked()
        opts.format_sort_reset = self.format_sort_reset.isChecked()
        opts.prefer_free_formats = self.prefer_free_formats.isChecked()
        opts.video_multistreams = self.video_multistreams.isChecked()
        opts.audio_multistreams = self.audio_multistreams.isChecked()
