"""Tab 4: Playlist, Filters & Cuts."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QSpinBox,
    QWidget,
)

from options_model import DownloadOptions
from theme import configure_combo, make_button, make_label, make_scroll_tab, make_subcard, make_switch_row


class PlaylistFiltersTab(QWidget):
    changed = Signal()

    def __init__(self, compact: bool = False, parent=None):
        super().__init__(parent)
        self._loading = False

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll, _content, layout = make_scroll_tab(compact)
        outer.addWidget(scroll)

        # --- Playlist ---
        pl_card, pl_lay = make_subcard("Playlist Handling")
        pl_grid = QGridLayout()
        pl_grid.setHorizontalSpacing(12)
        pl_grid.setVerticalSpacing(8)
        pl_grid.setColumnStretch(0, 1)
        pl_grid.setColumnStretch(1, 1)

        pl_grid.addWidget(make_label("Playlist URL behavior", "muted"), 0, 0)
        self.playlist_mode = configure_combo(QComboBox())
        self.playlist_mode.addItem("Smart Auto — single video on video+list links (Default)", "auto")
        self.playlist_mode.addItem("Single video only (--no-playlist)", "single")
        self.playlist_mode.addItem("Download full playlist (--yes-playlist)", "playlist")
        self.playlist_mode.setToolTip("--no-playlist / --yes-playlist")
        self.playlist_mode.currentIndexChanged.connect(self._emit_changed)
        pl_grid.addWidget(self.playlist_mode, 1, 0)

        pl_grid.addWidget(make_label("Items / Ranges (-I / --playlist-items)", "muted"), 0, 1)
        self.playlist_items = QLineEdit()
        self.playlist_items.setPlaceholderText("e.g. 1:5,8,-3::2 or 1-10")
        self.playlist_items.setToolTip("-I / --playlist-items ITEM_SPEC")
        self.playlist_items.textChanged.connect(self._emit_changed)
        pl_grid.addWidget(self.playlist_items, 1, 1)

        pl_grid.addWidget(make_label("Max downloads (--max-downloads)", "muted"), 2, 0)
        self.max_downloads = QSpinBox()
        self.max_downloads.setRange(0, 100000)
        self.max_downloads.setSpecialValueText("Unlimited")
        self.max_downloads.setToolTip("--max-downloads NUMBER (0 = unlimited)")
        self.max_downloads.valueChanged.connect(self._emit_changed)
        pl_grid.addWidget(self.max_downloads, 3, 0)

        pl_grid.addWidget(make_label("Skip playlist after N errors", "muted"), 2, 1)
        self.skip_playlist_after_errors = QSpinBox()
        self.skip_playlist_after_errors.setRange(0, 10000)
        self.skip_playlist_after_errors.setSpecialValueText("Never")
        self.skip_playlist_after_errors.setToolTip("--skip-playlist-after-errors N")
        self.skip_playlist_after_errors.valueChanged.connect(self._emit_changed)
        pl_grid.addWidget(self.skip_playlist_after_errors, 3, 1)
        pl_lay.addLayout(pl_grid)

        for title, sub, attr, tip in (
            ("Random order (--playlist-random)", "Download playlist entries in randomized order.", "playlist_random", "--playlist-random"),
            ("Lazy playlist (--lazy-playlist)", "Process entries as received without parsing the full playlist upfront.", "lazy_playlist", "--lazy-playlist"),
            ("Flat playlist (--flat-playlist)", "Do not extract full details for every playlist entry.", "flat_playlist", "--flat-playlist"),
        ):
            row, sw = make_switch_row(title, sub, tooltip=tip)
            sw.toggled.connect(self._emit_changed)
            setattr(self, attr, sw)
            pl_lay.addWidget(row)
        layout.addWidget(pl_card)

        # --- Download Archive ---
        arch_card, arch_lay = make_subcard("Download Archive (--download-archive)")
        row_arch, self.use_download_archive = make_switch_row(
            "Use download archive file to skip duplicates",
            "Records downloaded video IDs and skips them on future runs.",
            tooltip="--download-archive FILE",
        )
        self.use_download_archive.toggled.connect(self._emit_changed)
        arch_lay.addWidget(row_arch)

        arch_row = QHBoxLayout()
        arch_row.setSpacing(8)
        self.download_archive_path = QLineEdit()
        self.download_archive_path.setPlaceholderText("Path to archive.txt")
        self.download_archive_path.setToolTip("--download-archive FILE")
        self.download_archive_path.textChanged.connect(self._emit_changed)
        arch_row.addWidget(self.download_archive_path, 1)
        arch_row.addWidget(make_button("Browse…", self._pick_archive))
        arch_lay.addLayout(arch_row)

        for title, sub, attr, tip in (
            ("Stop on existing archive entry (--break-on-existing)", "Stop processing when encountering a video already in the archive.", "break_on_existing", "--break-on-existing"),
            ("Reset limits per input URL (--break-per-input)", "Reset --max-downloads and break conditions per input URL.", "break_per_input", "--break-per-input"),
            ("Write archive even when simulating", "Update archive file even when -s / --simulate is active.", "force_write_archive", "--force-write-archive"),
        ):
            row, sw = make_switch_row(title, sub, tooltip=tip)
            sw.toggled.connect(self._emit_changed)
            setattr(self, attr, sw)
            arch_lay.addWidget(row)
        layout.addWidget(arch_card)

        # --- Video Filters ---
        flt_card, flt_lay = make_subcard("Date, Filesize, Age & Expression Filters")
        flt_grid = QGridLayout()
        flt_grid.setHorizontalSpacing(12)
        flt_grid.setVerticalSpacing(8)
        flt_grid.setColumnStretch(0, 1)
        flt_grid.setColumnStretch(1, 1)
        flt_grid.setColumnStretch(2, 1)

        flt_grid.addWidget(make_label("Exact date (--date)", "muted"), 0, 0)
        self.date_exact = QLineEdit()
        self.date_exact.setPlaceholderText("YYYYMMDD or today-1week")
        self.date_exact.setToolTip("--date DATE")
        self.date_exact.textChanged.connect(self._emit_changed)
        flt_grid.addWidget(self.date_exact, 1, 0)

        flt_grid.addWidget(make_label("Uploaded after (--dateafter)", "muted"), 0, 1)
        self.date_after = QLineEdit()
        self.date_after.setPlaceholderText("YYYYMMDD or now-1month")
        self.date_after.setToolTip("--dateafter DATE")
        self.date_after.textChanged.connect(self._emit_changed)
        flt_grid.addWidget(self.date_after, 1, 1)

        flt_grid.addWidget(make_label("Uploaded before (--datebefore)", "muted"), 0, 2)
        self.date_before = QLineEdit()
        self.date_before.setPlaceholderText("YYYYMMDD or yesterday")
        self.date_before.setToolTip("--datebefore DATE")
        self.date_before.textChanged.connect(self._emit_changed)
        flt_grid.addWidget(self.date_before, 1, 2)

        flt_grid.addWidget(make_label("Min filesize (--min-filesize)", "muted"), 2, 0)
        self.min_filesize = QLineEdit()
        self.min_filesize.setPlaceholderText("e.g. 500k or 5M")
        self.min_filesize.setToolTip("--min-filesize SIZE")
        self.min_filesize.textChanged.connect(self._emit_changed)
        flt_grid.addWidget(self.min_filesize, 3, 0)

        flt_grid.addWidget(make_label("Max filesize (--max-filesize)", "muted"), 2, 1)
        self.max_filesize = QLineEdit()
        self.max_filesize.setPlaceholderText("e.g. 50M or 2G")
        self.max_filesize.setToolTip("--max-filesize SIZE")
        self.max_filesize.textChanged.connect(self._emit_changed)
        flt_grid.addWidget(self.max_filesize, 3, 1)

        flt_grid.addWidget(make_label("Age limit (--age-limit)", "muted"), 2, 2)
        self.age_limit = QSpinBox()
        self.age_limit.setRange(0, 99)
        self.age_limit.setSpecialValueText("None")
        self.age_limit.setToolTip("--age-limit YEARS")
        self.age_limit.valueChanged.connect(self._emit_changed)
        flt_grid.addWidget(self.age_limit, 3, 2)
        flt_lay.addLayout(flt_grid)

        flt_lay.addWidget(make_label("Generic filters (--match-filters, one per line)", "muted"))
        self.match_filters = QPlainTextEdit()
        self.match_filters.setObjectName("mono")
        self.match_filters.setMaximumHeight(64)
        self.match_filters.setPlaceholderText("e.g. !is_live & duration < 1800")
        self.match_filters.textChanged.connect(self._emit_changed)
        flt_lay.addWidget(self.match_filters)

        flt_lay.addWidget(make_label("Break on reject filters (--break-match-filters, one per line)", "muted"))
        self.break_match_filters = QPlainTextEdit()
        self.break_match_filters.setObjectName("mono")
        self.break_match_filters.setMaximumHeight(58)
        self.break_match_filters.textChanged.connect(self._emit_changed)
        flt_lay.addWidget(self.break_match_filters)
        layout.addWidget(flt_card)

        # --- Time Sections / Cuts & Livestreams ---
        sec_card, sec_lay = make_subcard("Time Range / Chapter Cuts (--download-sections) & Livestreams")
        helper = QHBoxLayout()
        helper.setSpacing(6)
        helper.addWidget(make_label("From:", "muted"))
        self.sec_start = QLineEdit()
        self.sec_start.setPlaceholderText("00:00:30")
        self.sec_start.setMaximumWidth(110)
        helper.addWidget(self.sec_start)
        helper.addWidget(make_label("To:", "muted"))
        self.sec_end = QLineEdit()
        self.sec_end.setPlaceholderText("00:02:15 or inf")
        self.sec_end.setMaximumWidth(110)
        helper.addWidget(self.sec_end)
        helper.addWidget(make_button("Add range", self._add_time_section))
        helper.addWidget(make_button("+ *from-url", lambda: self.append_section("*from-url"), "chip"))
        helper.addStretch()
        sec_lay.addLayout(helper)

        sec_lay.addWidget(make_label("Time ranges or chapter regexes (one per line, requires FFmpeg)", "muted"))
        self.download_sections = QPlainTextEdit()
        self.download_sections.setObjectName("mono")
        self.download_sections.setMaximumHeight(72)
        self.download_sections.setPlaceholderText("e.g.\n*00:01:00-00:02:30\n*from-url\nIntro")
        self.download_sections.textChanged.connect(self._emit_changed)
        sec_lay.addWidget(self.download_sections)

        live_grid = QGridLayout()
        live_grid.setHorizontalSpacing(12)
        live_grid.setVerticalSpacing(8)
        live_grid.setColumnStretch(0, 1)
        live_grid.setColumnStretch(1, 1)

        live_grid.addWidget(make_label("Wait for scheduled live (--wait-for-video)", "muted"), 0, 0)
        self.wait_for_video = QLineEdit()
        self.wait_for_video.setPlaceholderText("Seconds or min-max (e.g. 10-60)")
        self.wait_for_video.setToolTip("--wait-for-video MIN[-MAX]")
        self.wait_for_video.textChanged.connect(self._emit_changed)
        live_grid.addWidget(self.wait_for_video, 1, 0)

        live_grid.addWidget(make_label("HLS MPEG-TS container", "muted"), 0, 1)
        self.hls_use_mpegts = configure_combo(QComboBox())
        self.hls_use_mpegts.addItem("Automatic", "auto")
        self.hls_use_mpegts.addItem("Enabled (--hls-use-mpegts)", "on")
        self.hls_use_mpegts.addItem("Disabled (--no-hls-use-mpegts)", "off")
        self.hls_use_mpegts.setToolTip("--hls-use-mpegts / --no-hls-use-mpegts")
        self.hls_use_mpegts.currentIndexChanged.connect(self._emit_changed)
        live_grid.addWidget(self.hls_use_mpegts, 1, 1)
        sec_lay.addLayout(live_grid)

        row_live, self.live_from_start = make_switch_row(
            "Download livestreams from start (--live-from-start)",
            "Experimental (YouTube & Twitch): capture stream from the beginning instead of live edge.",
            tooltip="--live-from-start",
        )
        self.live_from_start.toggled.connect(self._emit_changed)
        sec_lay.addWidget(row_live)

        layout.addWidget(sec_card)
        layout.addStretch()

    def _emit_changed(self, *_args):
        if not self._loading:
            self.changed.emit()

    def _pick_archive(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Select Archive File", self.download_archive_path.text().strip() or "archive.txt",
            "Text files (*.txt);;All files (*)",
        )
        if path:
            self.download_archive_path.setText(path)
            self.use_download_archive.setChecked(True)

    def _add_time_section(self):
        s = self.sec_start.text().strip() or "00:00:00"
        e = self.sec_end.text().strip() or "inf"
        self.append_section(f"*{s}-{e}")

    def append_section(self, section: str):
        cur = self.download_sections.toPlainText().strip()
        lines = [ln for ln in cur.splitlines() if ln.strip()]
        if section not in lines:
            lines.append(section)
            self.download_sections.setPlainText("\n".join(lines))

    def load_options(self, opts: DownloadOptions) -> None:
        self._loading = True
        try:
            self.playlist_mode.setCurrentIndex(max(0, self.playlist_mode.findData(opts.playlist_mode)))
            self.playlist_items.setText(opts.playlist_items)
            self.max_downloads.setValue(opts.max_downloads)
            self.skip_playlist_after_errors.setValue(opts.skip_playlist_after_errors)
            self.playlist_random.setChecked(opts.playlist_random)
            self.lazy_playlist.setChecked(opts.lazy_playlist)
            self.flat_playlist.setChecked(opts.flat_playlist)
            self.use_download_archive.setChecked(opts.use_download_archive)
            self.download_archive_path.setText(opts.download_archive_path)
            self.break_on_existing.setChecked(opts.break_on_existing)
            self.break_per_input.setChecked(opts.break_per_input)
            self.force_write_archive.setChecked(opts.force_write_archive)
            self.date_exact.setText(opts.date_exact)
            self.date_after.setText(opts.date_after)
            self.date_before.setText(opts.date_before)
            self.min_filesize.setText(opts.min_filesize)
            self.max_filesize.setText(opts.max_filesize)
            self.age_limit.setValue(opts.age_limit)
            self.match_filters.setPlainText(opts.match_filters)
            self.break_match_filters.setPlainText(opts.break_match_filters)
            self.download_sections.setPlainText(opts.download_sections)
            self.wait_for_video.setText(opts.wait_for_video)
            self.hls_use_mpegts.setCurrentIndex(max(0, self.hls_use_mpegts.findData(opts.hls_use_mpegts)))
            self.live_from_start.setChecked(opts.live_from_start)
        finally:
            self._loading = False

    def save_options(self, opts: DownloadOptions) -> None:
        opts.playlist_mode = self.playlist_mode.currentData()
        opts.playlist_items = self.playlist_items.text().strip()
        opts.max_downloads = self.max_downloads.value()
        opts.skip_playlist_after_errors = self.skip_playlist_after_errors.value()
        opts.playlist_random = self.playlist_random.isChecked()
        opts.lazy_playlist = self.lazy_playlist.isChecked()
        opts.flat_playlist = self.flat_playlist.isChecked()
        opts.use_download_archive = self.use_download_archive.isChecked()
        opts.download_archive_path = self.download_archive_path.text().strip()
        opts.break_on_existing = self.break_on_existing.isChecked()
        opts.break_per_input = self.break_per_input.isChecked()
        opts.force_write_archive = self.force_write_archive.isChecked()
        opts.date_exact = self.date_exact.text().strip()
        opts.date_after = self.date_after.text().strip()
        opts.date_before = self.date_before.text().strip()
        opts.min_filesize = self.min_filesize.text().strip()
        opts.max_filesize = self.max_filesize.text().strip()
        opts.age_limit = self.age_limit.value()
        opts.match_filters = self.match_filters.toPlainText().strip()
        opts.break_match_filters = self.break_match_filters.toPlainText().strip()
        opts.download_sections = self.download_sections.toPlainText().strip()
        opts.wait_for_video = self.wait_for_video.text().strip()
        opts.hls_use_mpegts = self.hls_use_mpegts.currentData()
        opts.live_from_start = self.live_from_start.isChecked()
