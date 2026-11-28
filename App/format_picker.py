"""Modal Ilaria-styled dialog to inspect formats, subtitles, and chapters from -J probe."""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from command_builder import format_bytes
from theme import make_badge, make_button, make_card, make_label


def _fmt_duration(seconds) -> str:
    if seconds is None:
        return "—"
    total = int(float(seconds))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def _cell(text: str, user_data=None) -> QTableWidgetItem:
    item = QTableWidgetItem(text)
    if user_data is not None:
        item.setData(Qt.ItemDataRole.UserRole, user_data)
    item.setFlags(Qt.ItemFlag.ItemIsEnabled | Qt.ItemFlag.ItemIsSelectable)
    return item


class FormatPickerDialog(QDialog):
    """Interactive selector for exact yt-dlp -f stream IDs, subtitles, and chapter cuts."""

    def __init__(self, info: dict, current_format: str = "", parent=None):
        super().__init__(parent)
        self.info = info
        self.selected_format = current_format
        self.selected_sub_langs = ""
        self.selected_sections: list[str] = []

        self._selected_video_id = ""
        self._selected_audio_id = ""

        self.setWindowTitle("Format, Subtitle & Chapter Picker")
        self.resize(1120, 680)

        root = QVBoxLayout(self)
        root.setContentsMargins(18, 16, 18, 16)
        root.setSpacing(12)

        # Header summary card
        hdr_card, hdr = make_card()
        title = info.get("title") or "Analyzed Media"
        uploader = info.get("uploader") or info.get("channel") or "—"
        dur = _fmt_duration(info.get("duration"))
        hdr.addWidget(make_label(title, "section", word_wrap=True))
        meta_row = QHBoxLayout()
        meta_row.addWidget(make_badge(f"Uploader: {uploader}", "badge"))
        meta_row.addWidget(make_badge(f"Duration: {dur}", "badge"))
        formats = info.get("formats") or []
        meta_row.addWidget(make_badge(f"Streams: {len(formats)}", "badgeOk" if formats else "badgeWarn"))
        chapters = info.get("chapters") or []
        if chapters:
            meta_row.addWidget(make_badge(f"Chapters: {len(chapters)}", "badge"))
        meta_row.addStretch()
        hdr.addLayout(meta_row)
        root.addWidget(hdr_card)

        tabs = QTabWidget()
        root.addWidget(tabs, 1)

        # --- Tab 1: Video + Audio Split ---
        va_page = QWidget()
        va_page.setObjectName("transparent")
        va_lay = QHBoxLayout(va_page)
        va_lay.setContentsMargins(10, 10, 10, 10)
        va_lay.setSpacing(10)

        v_card, v_lay = make_card("Video Streams (video-only)", compact=True, object_name="subcard")
        self.video_table = self._make_table(["ID", "Ext", "Resolution", "FPS", "Codec", "Bitrate", "Size", "Notes"])
        self.video_table.itemSelectionChanged.connect(self._on_video_selected)
        v_lay.addWidget(self.video_table, 1)
        va_lay.addWidget(v_card, 1)

        a_card, a_lay = make_card("Audio Streams (audio-only)", compact=True, object_name="subcard")
        self.audio_table = self._make_table(["ID", "Ext", "Language", "Codec", "ABR", "Hz", "Size", "Notes"])
        self.audio_table.itemSelectionChanged.connect(self._on_audio_selected)
        a_lay.addWidget(self.audio_table, 1)
        va_lay.addWidget(a_card, 1)

        tabs.addTab(va_page, "Video + Audio (Recommended)")

        # --- Tab 2: Combined Muxed ---
        comb_page = QWidget()
        comb_page.setObjectName("transparent")
        comb_lay = QVBoxLayout(comb_page)
        comb_lay.setContentsMargins(10, 10, 10, 10)
        self.combined_table = self._make_table(["ID", "Ext", "Resolution", "FPS", "VCodec", "ACodec", "Size", "Notes"])
        self.combined_table.itemSelectionChanged.connect(self._on_combined_selected)
        comb_lay.addWidget(self.combined_table, 1)
        tabs.addTab(comb_page, "Combined Formats")

        # --- Tab 3: Subtitles ---
        sub_page = QWidget()
        sub_page.setObjectName("transparent")
        sub_lay = QVBoxLayout(sub_page)
        sub_lay.setContentsMargins(10, 10, 10, 10)
        sub_lay.setSpacing(8)
        sub_lay.addWidget(make_label("Select one or more rows to populate --sub-langs.", "muted"))
        self.subs_table = self._make_table(["Code", "Language", "Type", "Available Formats"])
        self.subs_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        sub_lay.addWidget(self.subs_table, 1)
        tabs.addTab(sub_page, "Subtitles")

        # --- Tab 4: Chapters ---
        chap_page = QWidget()
        chap_page.setObjectName("transparent")
        chap_lay = QVBoxLayout(chap_page)
        chap_lay.setContentsMargins(10, 10, 10, 10)
        chap_lay.setSpacing(8)
        chap_lay.addWidget(make_label("Select one or more chapters to add them to --download-sections.", "muted"))
        self.chapters_table = self._make_table(["#", "Start", "End", "Chapter Title"])
        self.chapters_table.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        chap_lay.addWidget(self.chapters_table, 1)
        tabs.addTab(chap_page, "Chapters")

        # Populate tables
        self._populate_formats(formats)
        self._populate_subtitles(info.get("subtitles") or {}, info.get("automatic_captions") or {})
        self._populate_chapters(chapters)

        # Bottom preview + action bar
        bottom = QHBoxLayout()
        bottom.setSpacing(8)
        bottom.addWidget(make_label("-f selector:", "strong"))
        self.format_edit = QLineEdit(current_format)
        self.format_edit.setPlaceholderText("e.g. 137+140 or leave empty for automatic")
        bottom.addWidget(self.format_edit, 1)
        bottom.addWidget(make_button("Clear -f", self._clear_format))
        bottom.addWidget(make_button("Cancel", self.reject))
        bottom.addWidget(make_button("Apply Selection", self._accept_selection, "primary"))
        root.addLayout(bottom)

    @staticmethod
    def _make_table(headers: list[str]) -> QTableWidget:
        tbl = QTableWidget(0, len(headers))
        tbl.setHorizontalHeaderLabels(headers)
        tbl.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        tbl.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        tbl.setAlternatingRowColors(False)
        tbl.verticalHeader().setVisible(False)
        tbl.horizontalHeader().setStretchLastSection(True)
        tbl.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        return tbl

    def _populate_formats(self, formats: list[dict]) -> None:
        videos = []
        audios = []
        combined = []
        for f in formats:
            vcodec = f.get("vcodec") or "none"
            acodec = f.get("acodec") or "none"
            if vcodec != "none" and acodec != "none":
                combined.append(f)
            elif vcodec != "none":
                videos.append(f)
            elif acodec != "none":
                audios.append(f)

        videos.sort(key=lambda x: ((x.get("height") or 0), (x.get("fps") or 0), (x.get("tbr") or 0)), reverse=True)
        audios.sort(key=lambda x: ((x.get("abr") or x.get("tbr") or 0), (x.get("asr") or 0)), reverse=True)
        combined.sort(key=lambda x: ((x.get("height") or 0), (x.get("tbr") or 0)), reverse=True)

        self.video_table.setRowCount(len(videos))
        for r, f in enumerate(videos):
            fid = str(f.get("format_id", ""))
            res = f"{f.get('width', '?')}x{f.get('height', '?')}" if f.get("height") else (f.get("resolution") or "—")
            fps = str(int(f["fps"])) if f.get("fps") else "—"
            vbr = f"{int(f.get('vbr') or f.get('tbr') or 0)}k" if (f.get("vbr") or f.get("tbr")) else "—"
            sz = format_bytes(f.get("filesize") or f.get("filesize_approx"))
            note = f.get("format_note") or ""
            vals = [fid, str(f.get("ext", "")), res, fps, str(f.get("vcodec", "")), vbr, sz, note]
            for c, val in enumerate(vals):
                self.video_table.setItem(r, c, _cell(val, fid))

        self.audio_table.setRowCount(len(audios))
        for r, f in enumerate(audios):
            fid = str(f.get("format_id", ""))
            lang = str(f.get("language") or "—")
            abr = f"{int(f.get('abr') or f.get('tbr') or 0)}k" if (f.get("abr") or f.get("tbr")) else "—"
            asr = f"{f['asr']}" if f.get("asr") else "—"
            sz = format_bytes(f.get("filesize") or f.get("filesize_approx"))
            note = f.get("format_note") or ""
            vals = [fid, str(f.get("ext", "")), lang, str(f.get("acodec", "")), abr, asr, sz, note]
            for c, val in enumerate(vals):
                self.audio_table.setItem(r, c, _cell(val, fid))

        self.combined_table.setRowCount(len(combined))
        for r, f in enumerate(combined):
            fid = str(f.get("format_id", ""))
            res = f"{f.get('width', '?')}x{f.get('height', '?')}" if f.get("height") else (f.get("resolution") or "—")
            fps = str(int(f["fps"])) if f.get("fps") else "—"
            sz = format_bytes(f.get("filesize") or f.get("filesize_approx"))
            note = f.get("format_note") or ""
            vals = [fid, str(f.get("ext", "")), res, fps, str(f.get("vcodec", "")), str(f.get("acodec", "")), sz, note]
            for c, val in enumerate(vals):
                self.combined_table.setItem(r, c, _cell(val, fid))

    def _populate_subtitles(self, subs: dict, auto_subs: dict) -> None:
        rows = []
        for lang, items in sorted(subs.items()):
            exts = ", ".join(sorted({str(i.get("ext", "")) for i in items if i.get("ext")}))
            name = (items[0].get("name") if items else "") or lang
            rows.append((lang, name, "Manual", exts))
        for lang, items in sorted(auto_subs.items()):
            exts = ", ".join(sorted({str(i.get("ext", "")) for i in items if i.get("ext")}))
            name = (items[0].get("name") if items else "") or lang
            rows.append((lang, name, "Auto-generated", exts))

        self.subs_table.setRowCount(len(rows))
        for r, (lang, name, kind, exts) in enumerate(rows):
            for c, val in enumerate((lang, name, kind, exts)):
                self.subs_table.setItem(r, c, _cell(val, lang))

    def _populate_chapters(self, chapters: list[dict]) -> None:
        self.chapters_table.setRowCount(len(chapters))
        for r, ch in enumerate(chapters):
            start = float(ch.get("start_time") or 0)
            end = float(ch.get("end_time") or 0)
            s_str = _fmt_duration(start)
            e_str = _fmt_duration(end)
            title = ch.get("title") or f"Chapter {r + 1}"
            section_spec = f"*{s_str}-{e_str}"
            for c, val in enumerate((str(r + 1), s_str, e_str, title)):
                self.chapters_table.setItem(r, c, _cell(val, section_spec))

    def _on_video_selected(self):
        items = self.video_table.selectedItems()
        self._selected_video_id = items[0].data(Qt.ItemDataRole.UserRole) if items else ""
        if self._selected_video_id:
            self.combined_table.clearSelection()
        self._sync_va_expression()

    def _on_audio_selected(self):
        items = self.audio_table.selectedItems()
        self._selected_audio_id = items[0].data(Qt.ItemDataRole.UserRole) if items else ""
        if self._selected_audio_id:
            self.combined_table.clearSelection()
        self._sync_va_expression()

    def _on_combined_selected(self):
        items = self.combined_table.selectedItems()
        if items:
            fid = items[0].data(Qt.ItemDataRole.UserRole)
            self.video_table.clearSelection()
            self.audio_table.clearSelection()
            self._selected_video_id = ""
            self._selected_audio_id = ""
            self.format_edit.setText(fid)

    def _sync_va_expression(self):
        if self._selected_video_id and self._selected_audio_id:
            self.format_edit.setText(f"{self._selected_video_id}+{self._selected_audio_id}")
        elif self._selected_video_id:
            self.format_edit.setText(f"{self._selected_video_id}+ba/b")
        elif self._selected_audio_id:
            self.format_edit.setText(self._selected_audio_id)

    def _clear_format(self):
        self.video_table.clearSelection()
        self.audio_table.clearSelection()
        self.combined_table.clearSelection()
        self._selected_video_id = ""
        self._selected_audio_id = ""
        self.format_edit.clear()

    def _accept_selection(self):
        self.selected_format = self.format_edit.text().strip()

        sub_rows = sorted({idx.row() for idx in self.subs_table.selectedIndexes()})
        if sub_rows:
            langs = []
            for r in sub_rows:
                code = self.subs_table.item(r, 0).data(Qt.ItemDataRole.UserRole)
                if code and code not in langs:
                    langs.append(code)
            self.selected_sub_langs = ",".join(langs)

        chap_rows = sorted({idx.row() for idx in self.chapters_table.selectedIndexes()})
        if chap_rows:
            self.selected_sections = [
                self.chapters_table.item(r, 0).data(Qt.ItemDataRole.UserRole)
                for r in chap_rows
            ]

        self.accept()
