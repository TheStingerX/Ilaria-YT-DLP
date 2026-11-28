"""Tab 7: Advanced, Tools & Live CLI Preview."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QApplication,
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QPlainTextEdit,
    QWidget,
)

from options_model import DownloadOptions
from theme import configure_combo, make_button, make_label, make_scroll_tab, make_subcard, make_switch_row


class AdvancedTab(QWidget):
    changed = Signal()
    update_ytdlp_requested = Signal(str)
    clear_cache_requested = Signal()

    def __init__(self, compact: bool = False, parent=None):
        super().__init__(parent)
        self._loading = False

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll, _content, layout = make_scroll_tab(compact)
        outer.addWidget(scroll)

        # --- Binaries & JS Runtime ---
        bin_card, bin_lay = make_subcard("Executables, FFmpeg & JavaScript Runtime")
        bin_grid = QGridLayout()
        bin_grid.setHorizontalSpacing(8)
        bin_grid.setVerticalSpacing(8)
        bin_grid.setColumnStretch(1, 1)

        bin_grid.addWidget(make_label("yt-dlp", "muted"), 0, 0)
        self.ytdlp_path = QLineEdit()
        self.ytdlp_path.setPlaceholderText("Auto-detected from PATH")
        self.ytdlp_path.textChanged.connect(self._emit_changed)
        bin_grid.addWidget(self.ytdlp_path, 0, 1)
        bin_grid.addWidget(make_button("Browse…", self._pick_ytdlp), 0, 2)

        upd_box = QHBoxLayout()
        upd_box.setSpacing(6)
        self.update_channel = configure_combo(QComboBox())
        for ch in ("stable", "nightly", "master"):
            self.update_channel.addItem(ch, ch)
        upd_box.addWidget(self.update_channel)
        upd_box.addWidget(make_button("Update yt-dlp", lambda: self.update_ytdlp_requested.emit(self.update_channel.currentData())))
        bin_grid.addLayout(upd_box, 0, 3)

        bin_grid.addWidget(make_label("FFmpeg (--ffmpeg-location)", "muted"), 1, 0)
        self.ffmpeg_location = QLineEdit()
        self.ffmpeg_location.setPlaceholderText("Auto-detected from PATH")
        self.ffmpeg_location.textChanged.connect(self._emit_changed)
        bin_grid.addWidget(self.ffmpeg_location, 1, 1)
        bin_grid.addWidget(make_button("Browse…", self._pick_ffmpeg), 1, 2)
        bin_grid.addWidget(make_button("Clear cache", self.clear_cache_requested.emit), 1, 3)
        bin_lay.addLayout(bin_grid)

        js_grid = QGridLayout()
        js_grid.setHorizontalSpacing(10)
        js_grid.setVerticalSpacing(8)
        js_grid.setColumnStretch(0, 1)
        js_grid.setColumnStretch(1, 2)
        js_grid.setColumnStretch(2, 1)

        js_grid.addWidget(make_label("JS Runtime (--js-runtimes)", "muted"), 0, 0)
        self.js_runtime = configure_combo(QComboBox())
        for val, lbl in (
            ("auto", "Automatic"),
            ("deno", "Deno"),
            ("node", "Node.js"),
            ("bun", "Bun"),
            ("quickjs", "QuickJS"),
            ("none", "Disable (--no-js-runtimes)"),
        ):
            self.js_runtime.addItem(lbl, val)
        self.js_runtime.currentIndexChanged.connect(self._emit_changed)
        js_grid.addWidget(self.js_runtime, 1, 0)

        js_grid.addWidget(make_label("JS runtime path (optional)", "muted"), 0, 1)
        self.js_runtime_path = QLineEdit()
        self.js_runtime_path.setPlaceholderText("Leave empty for auto")
        self.js_runtime_path.textChanged.connect(self._emit_changed)
        js_grid.addWidget(self.js_runtime_path, 1, 1)

        js_grid.addWidget(make_label("Remote components", "muted"), 0, 2)
        self.remote_components = configure_combo(QComboBox())
        for val, lbl in (
            ("none", "None"),
            ("ejs:github", "ejs:github"),
            ("ejs:npm", "ejs:npm"),
        ):
            self.remote_components.addItem(lbl, val)
        self.remote_components.setToolTip("--remote-components")
        self.remote_components.currentIndexChanged.connect(self._emit_changed)
        js_grid.addWidget(self.remote_components, 1, 2)
        bin_lay.addLayout(js_grid)
        layout.addWidget(bin_card)

        # --- External Downloader & Extractors ---
        ext_card, ext_lay = make_subcard("External Downloader, Extractors & Config")
        ext_grid = QGridLayout()
        ext_grid.setHorizontalSpacing(12)
        ext_grid.setVerticalSpacing(8)
        ext_grid.setColumnStretch(0, 1)
        ext_grid.setColumnStretch(1, 1)

        ext_grid.addWidget(make_label("Downloader (--downloader)", "muted"), 0, 0)
        self.downloader = configure_combo(QComboBox())
        self.downloader.setEditable(True)
        for d in ("default", "native", "aria2c", "ffmpeg", "curl", "wget", "axel", "httpie"):
            self.downloader.addItem(d, d)
        self.downloader.setToolTip("--downloader [PROTO:]NAME")
        self.downloader.currentTextChanged.connect(self._emit_changed)
        ext_grid.addWidget(self.downloader, 1, 0)

        ext_grid.addWidget(make_label("Search prefix (--default-search)", "muted"), 0, 1)
        self.default_search = configure_combo(QComboBox())
        for s in ("default", "auto", "auto_warning", "ytsearch", "ytsearch5", "ytsearch10", "scsearch", "error"):
            self.default_search.addItem(s, s)
        self.default_search.currentIndexChanged.connect(self._emit_changed)
        ext_grid.addWidget(self.default_search, 1, 1)

        ext_grid.addWidget(make_label("Extractors (--use-extractors)", "muted"), 2, 0)
        self.use_extractors = QLineEdit()
        self.use_extractors.setPlaceholderText("e.g. default,-generic")
        self.use_extractors.textChanged.connect(self._emit_changed)
        ext_grid.addWidget(self.use_extractors, 3, 0)

        ext_grid.addWidget(make_label("Compatibility (--compat-options)", "muted"), 2, 1)
        self.compat_options = QLineEdit()
        self.compat_options.setPlaceholderText("e.g. youtube-dl")
        self.compat_options.textChanged.connect(self._emit_changed)
        ext_grid.addWidget(self.compat_options, 3, 1)

        ext_grid.addWidget(make_label("Config path (--config-locations)", "muted"), 4, 0)
        self.config_locations = QLineEdit()
        self.config_locations.textChanged.connect(self._emit_changed)
        ext_grid.addWidget(self.config_locations, 5, 0)

        ext_grid.addWidget(make_label("Plugin dirs (--plugin-dirs)", "muted"), 4, 1)
        self.plugin_dirs = QLineEdit()
        self.plugin_dirs.textChanged.connect(self._emit_changed)
        ext_grid.addWidget(self.plugin_dirs, 5, 1)

        ext_grid.addWidget(make_label("Cache dir (--cache-dir)", "muted"), 6, 0)
        self.cache_dir = QLineEdit()
        self.cache_dir.textChanged.connect(self._emit_changed)
        ext_grid.addWidget(self.cache_dir, 7, 0)

        ext_grid.addWidget(make_label("Encoding (--encoding)", "muted"), 6, 1)
        self.encoding = QLineEdit()
        self.encoding.setPlaceholderText("e.g. utf-8")
        self.encoding.textChanged.connect(self._emit_changed)
        ext_grid.addWidget(self.encoding, 7, 1)
        ext_lay.addLayout(ext_grid)

        ext_lay.addWidget(make_label("External downloader arguments (--downloader-args NAME:ARGS, one per line)", "muted"))
        self.downloader_args = QPlainTextEdit()
        self.downloader_args.setObjectName("mono")
        self.downloader_args.setMaximumHeight(56)
        self.downloader_args.setPlaceholderText("e.g. aria2c:-x 16 -k 1M")
        self.downloader_args.textChanged.connect(self._emit_changed)
        ext_lay.addWidget(self.downloader_args)

        ext_lay.addWidget(make_label("Extractor arguments (--extractor-args IE_KEY:ARGS, one per line)", "muted"))
        self.extractor_args = QPlainTextEdit()
        self.extractor_args.setObjectName("mono")
        self.extractor_args.setMaximumHeight(56)
        self.extractor_args.setPlaceholderText("e.g. youtube:player_client=web,android")
        self.extractor_args.textChanged.connect(self._emit_changed)
        ext_lay.addWidget(self.extractor_args)

        for title, sub, attr, tip in (
            ("Ignore dynamic DASH manifests (--ignore-dynamic-mpd)", "Do not process dynamic DASH manifests.", "ignore_dynamic_mpd", "--ignore-dynamic-mpd"),
            ("Split HLS on discontinuity (--hls-split-discontinuity)", "Split HLS playlists at discontinuities such as ad breaks.", "hls_split_discontinuity", "--hls-split-discontinuity"),
            ("Ignore external config files (--ignore-config)", "Do not read system/user yt-dlp configuration files.", "ignore_config", "--ignore-config"),
            ("Disable disk caching (--no-cache-dir)", "Disable filesystem caching.", "no_cache_dir", "--no-cache-dir"),
        ):
            row, sw = make_switch_row(title, sub, tooltip=tip)
            sw.toggled.connect(self._emit_changed)
            setattr(self, attr, sw)
            ext_lay.addWidget(row)
        layout.addWidget(ext_card)

        # --- Simulation, Errors, Print & Debug ---
        dbg_card, dbg_lay = make_subcard("Simulation, Error Handling, Printing & Debug")
        for title, sub, attr, tip in (
            ("Ignore errors (-i / --ignore-errors)", "Continue processing on download or post-processing errors.", "ignore_errors", "-i / --ignore-errors"),
            ("Abort on error (--abort-on-error)", "Stop downloading further items when an error occurs.", "abort_on_error", "--abort-on-error"),
            ("Simulate only (-s / --simulate)", "Do not download video or write files to disk.", "simulate", "-s / --simulate"),
            ("Skip video download (--skip-download)", "Write metadata/subtitles/thumbnails without downloading video.", "skip_download", "--skip-download"),
            ("Ignore 'No video formats' error", "Useful when extracting metadata only (--ignore-no-formats-error).", "ignore_no_formats_error", "--ignore-no-formats-error"),
            ("Mark watched (--mark-watched)", "Mark videos as watched when authenticated.", "mark_watched", "--mark-watched"),
            ("Verbose logging (-v / --verbose)", "Print detailed debugging information to console.", "verbose", "-v / --verbose"),
            ("Suppress warnings (--no-warnings)", "Hide non-critical yt-dlp warnings.", "no_warnings", "--no-warnings"),
            ("Print HTTP traffic (--print-traffic)", "Display sent and received HTTP traffic.", "print_traffic", "--print-traffic"),
            ("Dump JSON metadata (-j / --dump-json)", "Print JSON information for each item.", "dump_json", "-j / --dump-json"),
        ):
            row, sw = make_switch_row(title, sub, tooltip=tip)
            sw.toggled.connect(self._emit_changed)
            setattr(self, attr, sw)
            dbg_lay.addWidget(row)

        dbg_lay.addWidget(make_label("Load .info.json (--load-info-json)", "muted"))
        load_row = QHBoxLayout()
        self.load_info_json = QLineEdit()
        self.load_info_json.textChanged.connect(self._emit_changed)
        load_row.addWidget(self.load_info_json, 1)
        load_row.addWidget(make_button("Browse…", self._pick_info_json))
        dbg_lay.addLayout(load_row)

        dbg_lay.addWidget(make_label("Print to console (-O [WHEN:]TEMPLATE, one per line)", "muted"))
        self.print_templates = QPlainTextEdit()
        self.print_templates.setObjectName("mono")
        self.print_templates.setMaximumHeight(54)
        self.print_templates.textChanged.connect(self._emit_changed)
        dbg_lay.addWidget(self.print_templates)

        dbg_lay.addWidget(make_label("Print to file (--print-to-file TEMPLATE | FILE_PATH, one per line)", "muted"))
        self.print_to_file = QPlainTextEdit()
        self.print_to_file.setObjectName("mono")
        self.print_to_file.setMaximumHeight(54)
        self.print_to_file.textChanged.connect(self._emit_changed)
        dbg_lay.addWidget(self.print_to_file)

        dbg_lay.addWidget(make_label("Extra raw CLI arguments (appended verbatim)", "muted"))
        self.extra_args = QLineEdit()
        self.extra_args.setPlaceholderText("e.g. --geo-bypass-country US --write-auto-subs")
        self.extra_args.textChanged.connect(self._emit_changed)
        dbg_lay.addWidget(self.extra_args)
        layout.addWidget(dbg_card)

        # --- Live Command Preview ---
        cmd_card, cmd_lay = make_subcard("Live CLI Command Preview")
        cmd_hdr = QHBoxLayout()
        cmd_hdr.addWidget(make_label("Command assembled in real time from GUI controls:", "muted"))
        cmd_hdr.addStretch()
        cmd_hdr.addWidget(make_button("Copy command", self._copy_preview, "primary"))
        cmd_lay.addLayout(cmd_hdr)

        self.command_preview = QPlainTextEdit()
        self.command_preview.setObjectName("mono")
        self.command_preview.setReadOnly(True)
        self.command_preview.setMinimumHeight(88)
        self.command_preview.setMaximumHeight(130)
        cmd_lay.addWidget(self.command_preview)
        layout.addWidget(cmd_card)
        layout.addStretch()

    def _emit_changed(self, *_args):
        if not self._loading:
            self.changed.emit()

    def _pick_ytdlp(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select yt-dlp Executable", "", "Executables (*.exe);;All files (*)")
        if path:
            self.ytdlp_path.setText(path)

    def _pick_ffmpeg(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select FFmpeg Executable", "", "Executables (*.exe);;All files (*)")
        if path:
            self.ffmpeg_location.setText(path)

    def _pick_info_json(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select .info.json File", "", "JSON (*.json);;All files (*)")
        if path:
            self.load_info_json.setText(path)

    def _copy_preview(self):
        QApplication.clipboard().setText(self.command_preview.toPlainText())

    def set_command_preview(self, text: str) -> None:
        self.command_preview.setPlainText(text)

    def load_options(self, opts: DownloadOptions) -> None:
        self._loading = True
        try:
            self.ytdlp_path.setText(opts.ytdlp_path)
            self.ffmpeg_location.setText(opts.ffmpeg_location)
            self.js_runtime.setCurrentIndex(max(0, self.js_runtime.findData(opts.js_runtime)))
            self.js_runtime_path.setText(opts.js_runtime_path)
            self.remote_components.setCurrentIndex(max(0, self.remote_components.findData(opts.remote_components)))
            idx = self.downloader.findData(opts.downloader)
            if idx >= 0:
                self.downloader.setCurrentIndex(idx)
            else:
                self.downloader.setCurrentText(opts.downloader)
            self.default_search.setCurrentIndex(max(0, self.default_search.findData(opts.default_search)))
            self.use_extractors.setText(opts.use_extractors)
            self.compat_options.setText(opts.compat_options)
            self.config_locations.setText(opts.config_locations)
            self.plugin_dirs.setText(opts.plugin_dirs)
            self.cache_dir.setText(opts.cache_dir)
            self.encoding.setText(opts.encoding)
            self.downloader_args.setPlainText(opts.downloader_args)
            self.extractor_args.setPlainText(opts.extractor_args)
            self.ignore_dynamic_mpd.setChecked(opts.ignore_dynamic_mpd)
            self.hls_split_discontinuity.setChecked(opts.hls_split_discontinuity)
            self.ignore_config.setChecked(opts.ignore_config)
            self.no_cache_dir.setChecked(opts.no_cache_dir)
            self.ignore_errors.setChecked(opts.ignore_errors)
            self.abort_on_error.setChecked(opts.abort_on_error)
            self.simulate.setChecked(opts.simulate)
            self.skip_download.setChecked(opts.skip_download)
            self.ignore_no_formats_error.setChecked(opts.ignore_no_formats_error)
            self.mark_watched.setChecked(opts.mark_watched)
            self.verbose.setChecked(opts.verbose)
            self.no_warnings.setChecked(opts.no_warnings)
            self.print_traffic.setChecked(opts.print_traffic)
            self.dump_json.setChecked(opts.dump_json)
            self.load_info_json.setText(opts.load_info_json)
            self.print_templates.setPlainText(opts.print_templates)
            self.print_to_file.setPlainText(opts.print_to_file)
            self.extra_args.setText(opts.extra_args)
        finally:
            self._loading = False

    def save_options(self, opts: DownloadOptions) -> None:
        opts.ytdlp_path = self.ytdlp_path.text().strip()
        opts.ffmpeg_location = self.ffmpeg_location.text().strip()
        opts.js_runtime = self.js_runtime.currentData()
        opts.js_runtime_path = self.js_runtime_path.text().strip()
        opts.remote_components = self.remote_components.currentData()
        opts.downloader = self.downloader.currentText().strip() or "default"
        opts.default_search = self.default_search.currentData()
        opts.use_extractors = self.use_extractors.text().strip()
        opts.compat_options = self.compat_options.text().strip()
        opts.config_locations = self.config_locations.text().strip()
        opts.plugin_dirs = self.plugin_dirs.text().strip()
        opts.cache_dir = self.cache_dir.text().strip()
        opts.encoding = self.encoding.text().strip()
        opts.downloader_args = self.downloader_args.toPlainText().strip()
        opts.extractor_args = self.extractor_args.toPlainText().strip()
        opts.ignore_dynamic_mpd = self.ignore_dynamic_mpd.isChecked()
        opts.hls_split_discontinuity = self.hls_split_discontinuity.isChecked()
        opts.ignore_config = self.ignore_config.isChecked()
        opts.no_cache_dir = self.no_cache_dir.isChecked()
        opts.ignore_errors = self.ignore_errors.isChecked()
        opts.abort_on_error = self.abort_on_error.isChecked()
        opts.simulate = self.simulate.isChecked()
        opts.skip_download = self.skip_download.isChecked()
        opts.ignore_no_formats_error = self.ignore_no_formats_error.isChecked()
        opts.mark_watched = self.mark_watched.isChecked()
        opts.verbose = self.verbose.isChecked()
        opts.no_warnings = self.no_warnings.isChecked()
        opts.print_traffic = self.print_traffic.isChecked()
        opts.dump_json = self.dump_json.isChecked()
        opts.load_info_json = self.load_info_json.text().strip()
        opts.print_templates = self.print_templates.toPlainText().strip()
        opts.print_to_file = self.print_to_file.toPlainText().strip()
        opts.extra_args = self.extra_args.text().strip()
