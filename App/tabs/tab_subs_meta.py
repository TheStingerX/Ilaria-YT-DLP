"""Tab 3: Subtitles, Thumbnails & Files."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QSpinBox,
    QWidget,
)

from options_model import DownloadOptions
from theme import configure_combo, make_button, make_label, make_scroll_tab, make_subcard, make_switch_row


class SubsMetaTab(QWidget):
    changed = Signal()

    def __init__(self, compact: bool = False, parent=None):
        super().__init__(parent)
        self._loading = False

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll, _content, layout = make_scroll_tab(compact)
        outer.addWidget(scroll)

        # --- Subtitles ---
        sub_card, sub_lay = make_subcard("Subtitles")
        for title, sub, attr, tip in (
            ("Download subtitles (--write-subs)", "Save available manual subtitle files to disk.", "write_subs", "--write-subs"),
            ("Download auto-generated subtitles", "Save automatic captions (--write-auto-subs).", "write_auto_subs", "--write-auto-subs"),
        ):
            row, sw = make_switch_row(title, sub, tooltip=tip)
            sw.toggled.connect(self._emit_changed)
            setattr(self, attr, sw)
            sub_lay.addWidget(row)

        sub_grid = QGridLayout()
        sub_grid.setHorizontalSpacing(12)
        sub_grid.setVerticalSpacing(8)
        sub_grid.setColumnStretch(0, 2)
        sub_grid.setColumnStretch(1, 1)
        sub_grid.setColumnStretch(2, 1)

        sub_grid.addWidget(make_label("Languages (--sub-langs)", "muted"), 0, 0)
        self.sub_langs = QLineEdit()
        self.sub_langs.setPlaceholderText("e.g. en,it or all,-live_chat")
        self.sub_langs.setToolTip("--sub-langs LANGS")
        self.sub_langs.textChanged.connect(self._emit_changed)
        sub_grid.addWidget(self.sub_langs, 1, 0)

        sub_grid.addWidget(make_label("Preferred format (--sub-format)", "muted"), 0, 1)
        self.sub_format = configure_combo(QComboBox())
        self.sub_format.setEditable(True)
        for val in ("best", "srt/best", "ass/srt/best", "vtt/best"):
            self.sub_format.addItem(val)
        self.sub_format.setToolTip("--sub-format")
        self.sub_format.currentTextChanged.connect(self._emit_changed)
        sub_grid.addWidget(self.sub_format, 1, 1)

        sub_grid.addWidget(make_label("Convert (--convert-subs)", "muted"), 0, 2)
        self.convert_subs = configure_combo(QComboBox())
        for val in ("none", "srt", "ass", "vtt", "lrc"):
            self.convert_subs.addItem("None" if val == "none" else val.upper(), val)
        self.convert_subs.setToolTip("--convert-subs")
        self.convert_subs.currentIndexChanged.connect(self._emit_changed)
        sub_grid.addWidget(self.convert_subs, 1, 2)
        sub_lay.addLayout(sub_grid)

        chips = QHBoxLayout()
        chips.setSpacing(6)
        chips.addWidget(make_label("Quick fill:", "muted"))
        for lang_preset in ("en", "en.*", "en,it", "all", "all,-live_chat", "rechat"):
            chips.addWidget(make_button(lang_preset, lambda _=False, v=lang_preset: self.sub_langs.setText(v), "chip"))
        chips.addStretch()
        sub_lay.addLayout(chips)
        layout.addWidget(sub_card)

        # --- Extra Files & Shortcuts ---
        disk_card, disk_lay = make_subcard("Thumbnails, Disk Metadata & Internet Shortcuts")
        for title, sub, attr, tip in (
            ("Save thumbnail to disk (--write-thumbnail)", "Write the cover thumbnail image as a separate file.", "write_thumbnail", "--write-thumbnail"),
            ("Save all thumbnails (--write-all-thumbnails)", "Download every available thumbnail format/resolution.", "write_all_thumbnails", "--write-all-thumbnails"),
            ("Save description (.description)", "Write video description to a .description file.", "write_description", "--write-description"),
            ("Save metadata JSON (.info.json)", "Write full video metadata to a .info.json file.", "write_info_json", "--write-info-json"),
            ("Clean .info.json (--clean-info-json)", "Strip internal fields such as local filenames from info.json.", "clean_info_json", "--clean-info-json / --no-clean-info-json"),
            ("Retrieve comments (--write-comments)", "Fetch video comments into .info.json (may slow extraction).", "write_comments", "--write-comments"),
            ("Save playlist metafiles (--write-playlist-metafiles)", "Write playlist metadata alongside individual video metadata.", "write_playlist_metafiles", "--write-playlist-metafiles / --no-write-playlist-metafiles"),
        ):
            row, sw = make_switch_row(title, sub, tooltip=tip)
            sw.toggled.connect(self._emit_changed)
            setattr(self, attr, sw)
            disk_lay.addWidget(row)

        link_row = QHBoxLayout()
        link_row.addWidget(make_label("Internet shortcut", "muted"))
        self.internet_shortcut = configure_combo(QComboBox())
        for val, lbl in (
            ("none", "None"),
            ("auto", "Automatic (--write-link)"),
            ("url", "Windows .url (--write-url-link)"),
            ("webloc", "macOS .webloc (--write-webloc-link)"),
            ("desktop", "Linux .desktop (--write-desktop-link)"),
        ):
            self.internet_shortcut.addItem(lbl, val)
        self.internet_shortcut.setToolTip("Write an internet shortcut file next to the download")
        self.internet_shortcut.currentIndexChanged.connect(self._emit_changed)
        link_row.addWidget(self.internet_shortcut, 1)
        disk_lay.addLayout(link_row)
        layout.addWidget(disk_card)

        # --- Output Template & Secondary Paths ---
        tpl_card, tpl_lay = make_subcard("Output Filename Template (-o) & Secondary Paths (-P)")
        tpl_top = QHBoxLayout()
        tpl_top.setSpacing(8)
        self.tpl_preset = configure_combo(QComboBox())
        for lbl, pat in (
            ("Default: Title [ID]", "%(title)s [%(id)s].%(ext)s"),
            ("Title Only", "%(title)s.%(ext)s"),
            ("Uploader / Title [ID]", "%(uploader)s/%(title)s [%(id)s].%(ext)s"),
            ("Playlist / Index - Title", "%(playlist_title)s/%(playlist_index)03d - %(title)s.%(ext)s"),
            ("Date - Title [Resolution]", "%(upload_date)s - %(title)s [%(resolution)s].%(ext)s"),
        ):
            self.tpl_preset.addItem(lbl, pat)
        self.tpl_preset.currentIndexChanged.connect(self._apply_tpl_preset)
        tpl_top.addWidget(make_label("Quick presets:", "muted"))
        tpl_top.addWidget(self.tpl_preset, 1)
        tpl_lay.addLayout(tpl_top)

        self.output_template = QLineEdit()
        self.output_template.setToolTip("-o / --output TEMPLATE")
        self.output_template.textChanged.connect(self._emit_changed)
        tpl_lay.addWidget(self.output_template)

        var_row1 = QHBoxLayout()
        var_row1.setSpacing(5)
        for token in ("%(title)s", "%(id)s", "%(uploader)s", "%(channel)s", "%(upload_date)s"):
            var_row1.addWidget(make_button(token, lambda _=False, t=token: self._insert_token(t), "chip"))
        var_row1.addStretch()
        tpl_lay.addLayout(var_row1)

        var_row2 = QHBoxLayout()
        var_row2.setSpacing(5)
        for token in ("%(playlist_index)03d", "%(playlist_title)s", "%(resolution)s", "%(ext)s"):
            var_row2.addWidget(make_button(token, lambda _=False, t=token: self._insert_token(t), "chip"))
        var_row2.addStretch()
        tpl_lay.addLayout(var_row2)

        path_grid = QGridLayout()
        path_grid.setHorizontalSpacing(8)
        path_grid.setVerticalSpacing(6)
        path_grid.setColumnStretch(1, 1)
        for r, (lbl_txt, attr, tip) in enumerate((
            ("Temp (-P temp:)", "temp_dir", "Temporary intermediate folder (-P temp:DIR)"),
            ("Subtitles (-P subtitle:)", "subtitle_dir", "Separate folder for subtitles (-P subtitle:DIR)"),
            ("Thumbnails (-P thumbnail:)", "thumbnail_dir", "Separate folder for thumbnails (-P thumbnail:DIR)"),
        )):
            path_grid.addWidget(make_label(lbl_txt, "muted"), r, 0)
            edit = QLineEdit()
            edit.setPlaceholderText("Optional (uses main folder if empty)")
            edit.setToolTip(tip)
            edit.textChanged.connect(self._emit_changed)
            setattr(self, attr, edit)
            path_grid.addWidget(edit, r, 1)
            path_grid.addWidget(make_button("Browse…", lambda _=False, e=edit: self._pick_dir(e)), r, 2)
        tpl_lay.addLayout(path_grid)
        layout.addWidget(tpl_card)

        # --- Filenames, Overwrites & Resume ---
        fs_card, fs_lay = make_subcard("Filename Rules, Overwrites & Resume")
        fs_grid = QGridLayout()
        fs_grid.setHorizontalSpacing(12)
        fs_grid.setVerticalSpacing(8)
        fs_grid.setColumnStretch(0, 1)
        fs_grid.setColumnStretch(1, 1)
        fs_grid.setColumnStretch(2, 1)

        fs_grid.addWidget(make_label("Overwrite behavior", "muted"), 0, 0)
        self.overwrite_mode = configure_combo(QComboBox())
        self.overwrite_mode.addItem("Default", "default")
        self.overwrite_mode.addItem("No overwrites (-w)", "no_overwrites")
        self.overwrite_mode.addItem("Force overwrites (--force-overwrites)", "force_overwrites")
        self.overwrite_mode.setToolTip("-w / --force-overwrites")
        self.overwrite_mode.currentIndexChanged.connect(self._emit_changed)
        fs_grid.addWidget(self.overwrite_mode, 1, 0)

        fs_grid.addWidget(make_label("Max filename length (--trim-filenames)", "muted"), 0, 1)
        self.trim_filenames = QSpinBox()
        self.trim_filenames.setRange(0, 500)
        self.trim_filenames.setSpecialValueText("Unlimited")
        self.trim_filenames.setToolTip("--trim-filenames LENGTH (0 = disabled)")
        self.trim_filenames.valueChanged.connect(self._emit_changed)
        fs_grid.addWidget(self.trim_filenames, 1, 1)

        fs_grid.addWidget(make_label("N/A placeholder (--output-na-placeholder)", "muted"), 0, 2)
        self.output_na_placeholder = QLineEdit()
        self.output_na_placeholder.setToolTip("--output-na-placeholder TEXT (default NA)")
        self.output_na_placeholder.textChanged.connect(self._emit_changed)
        fs_grid.addWidget(self.output_na_placeholder, 1, 2)
        fs_lay.addLayout(fs_grid)

        for title, sub, attr, tip in (
            ("ASCII filenames only (--restrict-filenames)", "Avoid spaces, '&', and non-ASCII characters in filenames.", "restrict_filenames", "--restrict-filenames"),
            ("Windows-safe filenames (--windows-filenames)", "Force filenames to be strictly Windows-compatible.", "windows_filenames", "--windows-filenames"),
            ("Resume partial downloads (-c / --continue)", "Resume interrupted downloads instead of restarting from scratch.", "continue_dl", "-c / --no-continue"),
            ("Use .part temporary files (--part)", "Download into .part files before renaming on completion.", "use_part", "--part / --no-part"),
            ("Use server Last-Modified time (--mtime)", "Set output file modification timestamp from HTTP Last-Modified header.", "mtime", "--mtime"),
        ):
            row, sw = make_switch_row(title, sub, tooltip=tip)
            sw.toggled.connect(self._emit_changed)
            setattr(self, attr, sw)
            fs_lay.addWidget(row)

        layout.addWidget(fs_card)
        layout.addStretch()

    def _emit_changed(self, *_args):
        if not self._loading:
            self.changed.emit()

    def _apply_tpl_preset(self):
        if self._loading:
            return
        pat = self.tpl_preset.currentData()
        if pat:
            self.output_template.setText(pat)

    def _insert_token(self, token: str):
        cur = self.output_template.text()
        pos = self.output_template.cursorPosition()
        self.output_template.setText(cur[:pos] + token + cur[pos:])
        self.output_template.setFocus()

    def _pick_dir(self, target: QLineEdit):
        chosen = QFileDialog.getExistingDirectory(self, "Select Folder", target.text().strip())
        if chosen:
            target.setText(chosen)

    def set_sub_langs(self, langs: str):
        self.sub_langs.setText(langs)
        if langs and not (self.write_subs.isChecked() or self.write_auto_subs.isChecked()):
            self.write_subs.setChecked(True)

    def load_options(self, opts: DownloadOptions) -> None:
        self._loading = True
        try:
            self.write_subs.setChecked(opts.write_subs)
            self.write_auto_subs.setChecked(opts.write_auto_subs)
            self.sub_langs.setText(opts.sub_langs)
            self.sub_format.setCurrentText(opts.sub_format)
            self.convert_subs.setCurrentIndex(max(0, self.convert_subs.findData(opts.convert_subs)))
            self.write_thumbnail.setChecked(opts.write_thumbnail)
            self.write_all_thumbnails.setChecked(opts.write_all_thumbnails)
            self.write_description.setChecked(opts.write_description)
            self.write_info_json.setChecked(opts.write_info_json)
            self.clean_info_json.setChecked(opts.clean_info_json)
            self.write_comments.setChecked(opts.write_comments)
            self.write_playlist_metafiles.setChecked(opts.write_playlist_metafiles)
            self.internet_shortcut.setCurrentIndex(max(0, self.internet_shortcut.findData(opts.internet_shortcut)))
            self.output_template.setText(opts.output_template)
            self.temp_dir.setText(opts.temp_dir)
            self.subtitle_dir.setText(opts.subtitle_dir)
            self.thumbnail_dir.setText(opts.thumbnail_dir)
            self.overwrite_mode.setCurrentIndex(max(0, self.overwrite_mode.findData(opts.overwrite_mode)))
            self.trim_filenames.setValue(opts.trim_filenames)
            self.output_na_placeholder.setText(opts.output_na_placeholder)
            self.restrict_filenames.setChecked(opts.restrict_filenames)
            self.windows_filenames.setChecked(opts.windows_filenames)
            self.continue_dl.setChecked(opts.continue_dl)
            self.use_part.setChecked(opts.use_part)
            self.mtime.setChecked(opts.mtime)
        finally:
            self._loading = False

    def save_options(self, opts: DownloadOptions) -> None:
        opts.write_subs = self.write_subs.isChecked()
        opts.write_auto_subs = self.write_auto_subs.isChecked()
        opts.sub_langs = self.sub_langs.text().strip()
        opts.sub_format = self.sub_format.currentText().strip() or "best"
        opts.convert_subs = self.convert_subs.currentData()
        opts.write_thumbnail = self.write_thumbnail.isChecked()
        opts.write_all_thumbnails = self.write_all_thumbnails.isChecked()
        opts.write_description = self.write_description.isChecked()
        opts.write_info_json = self.write_info_json.isChecked()
        opts.clean_info_json = self.clean_info_json.isChecked()
        opts.write_comments = self.write_comments.isChecked()
        opts.write_playlist_metafiles = self.write_playlist_metafiles.isChecked()
        opts.internet_shortcut = self.internet_shortcut.currentData()
        opts.output_template = self.output_template.text().strip()
        opts.temp_dir = self.temp_dir.text().strip()
        opts.subtitle_dir = self.subtitle_dir.text().strip()
        opts.thumbnail_dir = self.thumbnail_dir.text().strip()
        opts.overwrite_mode = self.overwrite_mode.currentData()
        opts.trim_filenames = self.trim_filenames.value()
        opts.output_na_placeholder = self.output_na_placeholder.text().strip() or "NA"
        opts.restrict_filenames = self.restrict_filenames.isChecked()
        opts.windows_filenames = self.windows_filenames.isChecked()
        opts.continue_dl = self.continue_dl.isChecked()
        opts.use_part = self.use_part.isChecked()
        opts.mtime = self.mtime.isChecked()
