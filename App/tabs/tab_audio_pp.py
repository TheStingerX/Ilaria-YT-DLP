"""Tab 2: Audio & Post-Processing."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QPlainTextEdit,
    QWidget,
)

from options_model import AUDIO_QUALITY_CHOICES, DownloadOptions
from theme import (
    configure_combo,
    make_label,
    make_scroll_tab,
    make_subcard,
    make_switch_row,
    set_combo_data_or_append,
)


class AudioPostProcessTab(QWidget):
    changed = Signal()
    audio_settings_changed = Signal(str, str)

    def __init__(self, compact: bool = False, parent=None):
        super().__init__(parent)
        self._loading = False
        self._audio_only_mode = False

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll, _content, layout = make_scroll_tab(compact)
        outer.addWidget(scroll)

        # --- Audio Extraction ---
        aud_card, aud_lay = make_subcard("Audio Extraction & Conversion")
        sw_ext, self.extract_audio = make_switch_row(
            "Extract audio track only (-x)",
            "Converts video downloads into audio-only files using FFmpeg (--extract-audio).",
            tooltip="-x / --extract-audio",
        )
        self.extract_audio.toggled.connect(self._on_extract_toggled)
        aud_lay.addWidget(sw_ext)

        aud_grid = QGridLayout()
        aud_grid.setHorizontalSpacing(12)
        aud_grid.setVerticalSpacing(8)
        aud_grid.setColumnStretch(0, 1)
        aud_grid.setColumnStretch(1, 1)

        aud_grid.addWidget(make_label("Audio format (--audio-format)", "muted"), 0, 0)
        self.audio_format = configure_combo(QComboBox())
        for fmt in ("best", "mp3", "m4a", "aac", "flac", "wav", "opus", "vorbis", "alac"):
            self.audio_format.addItem(fmt.upper() if fmt != "best" else "Best (best)", fmt)
        self.audio_format.setToolTip("--audio-format")
        self.audio_format.currentIndexChanged.connect(self._on_audio_control_changed)
        aud_grid.addWidget(self.audio_format, 1, 0)

        aud_grid.addWidget(make_label("Audio quality & bitrate (--audio-quality)", "muted"), 0, 1)
        self.audio_quality = configure_combo(QComboBox())
        for label_txt, val in AUDIO_QUALITY_CHOICES:
            self.audio_quality.addItem(label_txt, val)
        self.audio_quality.setToolTip("--audio-quality: choose VBR quality (0=best..10=lowest) or CBR bitrate (e.g. 320K, 192K)")
        self.audio_quality.currentIndexChanged.connect(self._on_audio_control_changed)
        aud_grid.addWidget(self.audio_quality, 1, 1)
        aud_lay.addLayout(aud_grid)
        layout.addWidget(aud_card)

        # --- Video Container & PP Behavior ---
        vid_card, vid_lay = make_subcard("Remux, Re-encode & Post-Processing Behavior")
        vid_grid = QGridLayout()
        vid_grid.setHorizontalSpacing(12)
        vid_grid.setVerticalSpacing(8)
        vid_grid.setColumnStretch(0, 1)
        vid_grid.setColumnStretch(1, 1)

        vid_grid.addWidget(make_label("Remux Video (--remux-video)", "muted"), 0, 0)
        self.remux_video = configure_combo(QComboBox())
        self.remux_video.setEditable(True)
        for val in ("", "mp4", "mkv", "webm", "mov", "avi", "flv", "gif", "aac>m4a/mov>mp4/mkv"):
            self.remux_video.addItem(val or "Disabled", val)
        self.remux_video.setToolTip("--remux-video: remux into target container without re-encoding")
        self.remux_video.currentTextChanged.connect(self._emit_changed)
        vid_grid.addWidget(self.remux_video, 1, 0)

        vid_grid.addWidget(make_label("Re-encode Video (--recode-video)", "muted"), 0, 1)
        self.recode_video = configure_combo(QComboBox())
        self.recode_video.setEditable(True)
        for val in ("", "mp4", "mkv", "webm", "mov", "avi", "flv", "gif"):
            self.recode_video.addItem(val or "Disabled", val)
        self.recode_video.setToolTip("--recode-video: re-encode via FFmpeg (slower)")
        self.recode_video.currentTextChanged.connect(self._emit_changed)
        vid_grid.addWidget(self.recode_video, 1, 1)

        vid_grid.addWidget(make_label("Convert Thumbnails (--convert-thumbnails)", "muted"), 2, 0)
        self.convert_thumbnails = configure_combo(QComboBox())
        for val in ("none", "jpg", "png", "webp"):
            self.convert_thumbnails.addItem("No conversion" if val == "none" else val.upper(), val)
        self.convert_thumbnails.setToolTip("--convert-thumbnails")
        self.convert_thumbnails.currentIndexChanged.connect(self._emit_changed)
        vid_grid.addWidget(self.convert_thumbnails, 3, 0)

        vid_grid.addWidget(make_label("Auto Fixup (--fixup)", "muted"), 2, 1)
        self.fixup = configure_combo(QComboBox())
        for val, lbl in (
            ("detect_or_warn", "detect_or_warn (Default)"),
            ("warn", "warn (Warn only)"),
            ("never", "never (Disabled)"),
            ("force", "force (Always fix)"),
        ):
            self.fixup.addItem(lbl, val)
        self.fixup.setToolTip("--fixup POLICY")
        self.fixup.currentIndexChanged.connect(self._emit_changed)
        vid_grid.addWidget(self.fixup, 3, 1)

        vid_grid.addWidget(make_label("Concat Playlist (--concat-playlist)", "muted"), 4, 0)
        self.concat_playlist = configure_combo(QComboBox())
        for val, lbl in (
            ("multi_video", "multi_video (Default)"),
            ("always", "always (Always concatenate)"),
            ("never", "never (Never concatenate)"),
        ):
            self.concat_playlist.addItem(lbl, val)
        self.concat_playlist.setToolTip("--concat-playlist POLICY")
        self.concat_playlist.currentIndexChanged.connect(self._emit_changed)
        vid_grid.addWidget(self.concat_playlist, 5, 0)
        vid_lay.addLayout(vid_grid)

        for title, sub, attr, tip in (
            ("Keep intermediate video (-k)", "Keep the source video file on disk after post-processing.", "keep_video", "-k / --keep-video"),
            ("Do not overwrite post-processed files", "Prevent overwriting existing post-processed outputs.", "no_post_overwrites", "--no-post-overwrites"),
        ):
            row, sw = make_switch_row(title, sub, tooltip=tip)
            sw.toggled.connect(self._emit_changed)
            setattr(self, attr, sw)
            vid_lay.addWidget(row)
        layout.addWidget(vid_card)

        # --- Embedding ---
        emb_card, emb_lay = make_subcard("Embed Into Media File")
        for title, sub, attr, tip in (
            ("Embed metadata (--embed-metadata)", "Write title, artist, date, and tags into the media container.", "embed_metadata", "--embed-metadata"),
            ("Embed thumbnail as cover art", "Embed the thumbnail image into the audio/video file.", "embed_thumbnail", "--embed-thumbnail"),
            ("Embed chapters (--embed-chapters)", "Add chapter markers to the media file.", "embed_chapters", "--embed-chapters"),
            ("Embed subtitles (--embed-subs)", "Embed subtitle tracks into MP4, MKV, or WebM files.", "embed_subs", "--embed-subs"),
            ("Embed info.json (MKV/MKA)", "Attach the full metadata JSON file inside MKV/MKA files.", "embed_info_json", "--embed-info-json"),
            ("Write metadata to xattrs", "Write Dublin Core / XDG metadata into filesystem extended attributes.", "xattrs", "--xattrs"),
        ):
            row, sw = make_switch_row(title, sub, tooltip=tip)
            sw.toggled.connect(self._emit_changed)
            setattr(self, attr, sw)
            emb_lay.addWidget(row)
        layout.addWidget(emb_card)

        # --- Chapters ---
        chap_card, chap_lay = make_subcard("Chapters & Cuts")
        row_split, self.split_chapters = make_switch_row(
            "Split video by chapters",
            "Export each internal chapter into a separate file.",
            tooltip="--split-chapters",
        )
        self.split_chapters.toggled.connect(self._emit_changed)
        chap_lay.addWidget(row_split)

        row_kf, self.force_keyframes_at_cuts = make_switch_row(
            "Force keyframes at cuts",
            "More accurate section/chapter cuts (slower because edges are re-encoded).",
            tooltip="--force-keyframes-at-cuts",
        )
        self.force_keyframes_at_cuts.toggled.connect(self._emit_changed)
        chap_lay.addWidget(row_kf)

        chap_lay.addWidget(make_label("Remove chapters by regex (one per line, --remove-chapters)", "muted"))
        self.remove_chapters = QPlainTextEdit()
        self.remove_chapters.setObjectName("mono")
        self.remove_chapters.setMaximumHeight(68)
        self.remove_chapters.setPlaceholderText("e.g.\nSponsor\nIntro.*")
        self.remove_chapters.textChanged.connect(self._emit_changed)
        chap_lay.addWidget(self.remove_chapters)
        layout.addWidget(chap_card)

        # --- Power Post-Processing & Exec ---
        pwr_card, pwr_lay = make_subcard("Advanced Metadata, FFmpeg PPA & Command Hooks")

        pwr_lay.addWidget(make_label("Parse Metadata (--parse-metadata, one per line [WHEN:]FROM:TO)", "muted"))
        self.parse_metadata = QPlainTextEdit()
        self.parse_metadata.setObjectName("mono")
        self.parse_metadata.setMaximumHeight(64)
        self.parse_metadata.setPlaceholderText("e.g. title:%(artist)s - %(title)s")
        self.parse_metadata.textChanged.connect(self._emit_changed)
        pwr_lay.addWidget(self.parse_metadata)

        pwr_lay.addWidget(make_label("Replace in Metadata (--replace-in-metadata, format: FIELDS | REGEX | REPLACE)", "muted"))
        self.replace_in_metadata = QPlainTextEdit()
        self.replace_in_metadata.setObjectName("mono")
        self.replace_in_metadata.setMaximumHeight(64)
        self.replace_in_metadata.setPlaceholderText("e.g. title | \\s*\\(Official Video\\) | ")
        self.replace_in_metadata.textChanged.connect(self._emit_changed)
        pwr_lay.addWidget(self.replace_in_metadata)

        pwr_lay.addWidget(make_label("Postprocessor Arguments (--ppa NAME:ARGS, one per line)", "muted"))
        self.postprocessor_args = QPlainTextEdit()
        self.postprocessor_args.setObjectName("mono")
        self.postprocessor_args.setMaximumHeight(64)
        self.postprocessor_args.setPlaceholderText("e.g. ffmpeg:-c:v libx264 -crf 18")
        self.postprocessor_args.textChanged.connect(self._emit_changed)
        pwr_lay.addWidget(self.postprocessor_args)

        pwr_lay.addWidget(make_label("Plugin Postprocessors (--use-postprocessor NAME[:ARGS])", "muted"))
        self.use_postprocessor = QPlainTextEdit()
        self.use_postprocessor.setObjectName("mono")
        self.use_postprocessor.setMaximumHeight(58)
        self.use_postprocessor.textChanged.connect(self._emit_changed)
        pwr_lay.addWidget(self.use_postprocessor)

        pwr_lay.addWidget(make_label("Execute Command (--exec [WHEN:]CMD, one per line)", "muted"))
        self.exec_cmd = QPlainTextEdit()
        self.exec_cmd.setObjectName("mono")
        self.exec_cmd.setMaximumHeight(64)
        self.exec_cmd.setPlaceholderText("e.g. after_move:echo Downloaded %(filepath)q")
        self.exec_cmd.textChanged.connect(self._emit_changed)
        pwr_lay.addWidget(self.exec_cmd)

        layout.addWidget(pwr_card)
        layout.addStretch()

    def _emit_changed(self, *_args):
        if not self._loading:
            self.changed.emit()

    def _on_audio_control_changed(self, *_args):
        if not self._loading:
            fmt = self.audio_format.currentData() or "mp3"
            qual = self.audio_quality.currentData() or "0"
            self.audio_settings_changed.emit(fmt, qual)
            self.changed.emit()

    def set_audio_only_mode(self, is_audio_only: bool) -> None:
        self._audio_only_mode = is_audio_only
        extracting = is_audio_only or self.extract_audio.isChecked()
        self.audio_format.setEnabled(extracting)
        self.audio_quality.setEnabled(extracting)
        self.remux_video.setEnabled(not extracting)
        self.recode_video.setEnabled(not extracting)

    def sync_from_basic(self, is_audio_only: bool, audio_format: str, audio_quality: str) -> None:
        self._loading = True
        try:
            self.extract_audio.setChecked(is_audio_only)
            self.audio_format.setCurrentIndex(max(0, self.audio_format.findData(audio_format)))
            set_combo_data_or_append(self.audio_quality, audio_quality, "0")
            self.set_audio_only_mode(is_audio_only)
        finally:
            self._loading = False

    def _on_extract_toggled(self, _checked: bool):
        self.set_audio_only_mode(self._audio_only_mode)
        self._emit_changed()

    @staticmethod
    def _set_combo_text_or_data(combo: QComboBox, val: str):
        idx = combo.findData(val)
        if idx >= 0:
            combo.setCurrentIndex(idx)
        else:
            combo.setCurrentText(val)

    def load_options(self, opts: DownloadOptions) -> None:
        self._loading = True
        try:
            self.extract_audio.setChecked(opts.extract_audio)
            self.audio_format.setCurrentIndex(max(0, self.audio_format.findData(opts.audio_format)))
            set_combo_data_or_append(self.audio_quality, opts.audio_quality, "0")
            self._set_combo_text_or_data(self.remux_video, opts.remux_video)
            self._set_combo_text_or_data(self.recode_video, opts.recode_video)
            self.convert_thumbnails.setCurrentIndex(max(0, self.convert_thumbnails.findData(opts.convert_thumbnails)))
            self.fixup.setCurrentIndex(max(0, self.fixup.findData(opts.fixup)))
            self.concat_playlist.setCurrentIndex(max(0, self.concat_playlist.findData(opts.concat_playlist)))
            self.keep_video.setChecked(opts.keep_video)
            self.no_post_overwrites.setChecked(opts.no_post_overwrites)
            self.embed_metadata.setChecked(opts.embed_metadata)
            self.embed_thumbnail.setChecked(opts.embed_thumbnail)
            self.embed_chapters.setChecked(opts.embed_chapters)
            self.embed_subs.setChecked(opts.embed_subs)
            self.embed_info_json.setChecked(opts.embed_info_json)
            self.xattrs.setChecked(opts.xattrs)
            self.split_chapters.setChecked(opts.split_chapters)
            self.force_keyframes_at_cuts.setChecked(opts.force_keyframes_at_cuts)
            self.remove_chapters.setPlainText(opts.remove_chapters)
            self.parse_metadata.setPlainText(opts.parse_metadata)
            self.replace_in_metadata.setPlainText(opts.replace_in_metadata)
            self.postprocessor_args.setPlainText(opts.postprocessor_args)
            self.use_postprocessor.setPlainText(opts.use_postprocessor)
            self.exec_cmd.setPlainText(opts.exec_cmd)
            self._on_extract_toggled(opts.extract_audio)
        finally:
            self._loading = False

    def save_options(self, opts: DownloadOptions) -> None:
        opts.extract_audio = self.extract_audio.isChecked()
        opts.audio_format = self.audio_format.currentData()
        opts.audio_quality = self.audio_quality.currentData() or "0"
        remux = self.remux_video.currentText().strip()
        opts.remux_video = "" if remux == "Disabled" else remux
        recode = self.recode_video.currentText().strip()
        opts.recode_video = "" if recode == "Disabled" else recode
        opts.convert_thumbnails = self.convert_thumbnails.currentData()
        opts.fixup = self.fixup.currentData()
        opts.concat_playlist = self.concat_playlist.currentData()
        opts.keep_video = self.keep_video.isChecked()
        opts.no_post_overwrites = self.no_post_overwrites.isChecked()
        opts.embed_metadata = self.embed_metadata.isChecked()
        opts.embed_thumbnail = self.embed_thumbnail.isChecked()
        opts.embed_chapters = self.embed_chapters.isChecked()
        opts.embed_subs = self.embed_subs.isChecked()
        opts.embed_info_json = self.embed_info_json.isChecked()
        opts.xattrs = self.xattrs.isChecked()
        opts.split_chapters = self.split_chapters.isChecked()
        opts.force_keyframes_at_cuts = self.force_keyframes_at_cuts.isChecked()
        opts.remove_chapters = self.remove_chapters.toPlainText().strip()
        opts.parse_metadata = self.parse_metadata.toPlainText().strip()
        opts.replace_in_metadata = self.replace_in_metadata.toPlainText().strip()
        opts.postprocessor_args = self.postprocessor_args.toPlainText().strip()
        opts.use_postprocessor = self.use_postprocessor.toPlainText().strip()
        opts.exec_cmd = self.exec_cmd.toPlainText().strip()
