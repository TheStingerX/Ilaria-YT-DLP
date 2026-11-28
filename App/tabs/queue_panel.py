"""Left-column URL Queue and Media Inspector panel."""
from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QRectF, Qt, Signal
from PySide6.QtGui import QColor, QKeySequence, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from theme import make_badge, make_button, make_label, make_subcard, set_badge


def _fmt_duration(seconds) -> str:
    if seconds is None:
        return "—"
    total = int(float(seconds))
    h, rem = divmod(total, 3600)
    m, s = divmod(rem, 60)
    return f"{h:d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def _extract_max_resolution(info: dict) -> tuple[str, str]:
    """Return (badge_text, tooltip_text) for the maximum original source video resolution."""
    formats = info.get("formats") or []
    candidates: list[tuple[int, int, float, int, int]] = []
    for fmt in formats:
        if not isinstance(fmt, dict):
            continue
        vcodec = (fmt.get("vcodec") or "").strip().lower()
        ext = (fmt.get("ext") or "").strip().lower()
        proto = (fmt.get("protocol") or "").strip().lower()
        note = (fmt.get("format_note") or "").strip().lower()
        if vcodec == "none" or ext == "mhtml" or proto == "mhtml" or "storyboard" in note:
            continue
        w = int(fmt.get("width") or 0)
        h = int(fmt.get("height") or 0)
        if w <= 0 and h <= 0:
            continue
        fps = float(fmt.get("fps") or 0)
        short_side = min(w, h) if (w and h) else max(w, h)
        candidates.append((short_side, w * h, fps, w, h))

    if not candidates and (info.get("vcodec") or "").strip().lower() != "none":
        w = int(info.get("width") or 0)
        h = int(info.get("height") or 0)
        if w > 0 or h > 0:
            fps = float(info.get("fps") or 0)
            short_side = min(w, h) if (w and h) else max(w, h)
            candidates.append((short_side, w * h, fps, w, h))

    if candidates:
        short_side, _area, fps, w, h = max(candidates)
        if short_side == 4320:
            label = "Max: 8K"
        elif short_side == 2160:
            label = "Max: 4K"
        else:
            label = f"Max: {short_side}p"
        fps_part = f", {int(round(fps))} fps" if fps > 0 else ""
        if w > 0 and h > 0:
            tip = f"Original max resolution: {w}×{h} ({short_side}p{fps_part})"
        else:
            tip = f"Original max resolution: {short_side}p{fps_part}"
        return label, tip

    if info.get("_type") == "playlist":
        return "Max: Playlist", "Playlist preview — resolution varies per video"

    has_audio = any(
        isinstance(fmt, dict) and (fmt.get("acodec") or "none").strip().lower() != "none"
        for fmt in formats
    ) or (info.get("acodec") or "none").strip().lower() != "none"
    if has_audio:
        return "Audio only", "No video streams detected (audio-only source)"
    return "Max: —", "Maximum resolution unavailable"


class ThumbnailBox(QWidget):
    """Self-painted rounded thumbnail box with zero QSS border bleed."""

    def __init__(self, width: int = 136, height: int = 78, parent=None):
        super().__init__(parent)
        self.setFixedSize(width, height)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, False)
        self._pixmap: QPixmap | None = None
        self._placeholder = "No\npreview"

    def set_image_bytes(self, raw: bytes) -> bool:
        pix = QPixmap()
        if not raw or not pix.loadFromData(raw):
            return False
        self._pixmap = pix
        self.update()
        return True

    def set_placeholder(self, text: str) -> None:
        self._pixmap = None
        self._placeholder = text
        self.update()

    def paintEvent(self, _event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        rect = QRectF(0.5, 0.5, self.width() - 1.0, self.height() - 1.0)
        clip = QPainterPath()
        clip.addRoundedRect(rect, 10.0, 10.0)

        painter.save()
        painter.setClipPath(clip)
        painter.fillRect(rect, QColor("#191c29"))

        if self._pixmap is not None and not self._pixmap.isNull():
            iw, ih = self._pixmap.width(), self._pixmap.height()
            tw, th = rect.width(), rect.height()
            if iw > 0 and ih > 0:
                scale = max(tw / iw, th / ih)
                dw, dh = iw * scale, ih * scale
                dx = rect.left() + (tw - dw) / 2.0
                dy = rect.top() + (th - dh) / 2.0
                painter.drawPixmap(QRectF(dx, dy, dw, dh), self._pixmap, QRectF(0, 0, iw, ih))
        else:
            font = painter.font()
            font.setPointSizeF(9.0)
            painter.setFont(font)
            painter.setPen(QColor("#858aa0"))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, self._placeholder)
        painter.restore()

        painter.setPen(QPen(QColor("#2d3044"), 1.0))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(rect, 10.0, 10.0)


class UrlLineEdit(QLineEdit):
    """QLineEdit that immediately emits pasted URLs on Ctrl+V or context-menu paste."""

    urls_pasted = Signal(list)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._last_len = 0
        self.textEdited.connect(self._on_text_edited)

    def keyPressEvent(self, event):
        if event.matches(QKeySequence.StandardKey.Paste):
            clip = QApplication.clipboard().text().strip()
            lines = [
                ln.strip()
                for ln in clip.splitlines()
                if ln.strip() and not ln.strip().startswith(("#", ";", "]"))
            ]
            if lines and any("://" in ln for ln in lines):
                self.clear()
                self._last_len = 0
                self.urls_pasted.emit(lines)
                event.accept()
                return
        super().keyPressEvent(event)

    def _on_text_edited(self, text: str) -> None:
        delta = len(text) - self._last_len
        self._last_len = len(text)
        s = text.strip()
        if s.startswith(("http://", "https://")) and "." in s:
            clip = QApplication.clipboard().text().strip()
            if s == clip or delta >= 10:
                self.clear()
                self._last_len = 0
                lines = [ln.strip() for ln in s.splitlines() if ln.strip()]
                if lines:
                    self.urls_pasted.emit(lines)


class QueuePanel(QFrame):
    queue_changed = Signal()
    analyze_requested = Signal(str)
    probe_cancel_requested = Signal()
    open_format_picker_requested = Signal(str)

    def __init__(self, compact: bool = False, parent=None):
        super().__init__(parent)
        self.setObjectName("card")
        self._next_id = 1
        self._probe_cache: dict[str, tuple[dict, bytes]] = {}
        self._analyzing_url: str | None = None
        self._busy = False

        layout = QVBoxLayout(self)
        v_margin = 10 if compact else 15
        layout.setContentsMargins(16, v_margin, 16, v_margin)
        layout.setSpacing(8 if compact else 10)

        # Header row
        hdr = QHBoxLayout()
        hdr.addWidget(make_label("Queue & Media", "section"))
        hdr.addStretch()
        self.count_badge = make_badge("0 items", "badgeWarn")
        hdr.addWidget(self.count_badge)
        layout.addLayout(hdr)

        hint = make_label(
            "Paste a URL to add and preview it automatically, or drag and drop .txt files / links here.",
            "muted",
            word_wrap=True,
        )
        layout.addWidget(hint)

        # URL input bar
        input_row = QHBoxLayout()
        input_row.setSpacing(6)
        self.url_input = UrlLineEdit()
        self.url_input.setPlaceholderText("Paste https://youtube.com/watch?v=... or any media URL")
        self.url_input.returnPressed.connect(self._add_from_input)
        self.url_input.urls_pasted.connect(self.add_urls)
        input_row.addWidget(self.url_input, 1)
        self.paste_btn = make_button("Paste", self._paste_clipboard, tooltip="Paste from clipboard, add, and auto-analyze")
        self.add_btn = make_button("Add", self._add_from_input, "primary")
        input_row.addWidget(self.paste_btn)
        input_row.addWidget(self.add_btn)
        layout.addLayout(input_row)

        # Queue list
        self.queue_list = QListWidget()
        self.queue_list.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.queue_list.setMinimumHeight(140)
        self.queue_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.queue_list.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.queue_list.currentRowChanged.connect(self._on_selection_changed)
        layout.addWidget(self.queue_list, 1)

        # Queue buttons (two compact rows so no label ever clips)
        btn_row1 = QHBoxLayout()
        btn_row1.setSpacing(6)
        self.analyze_btn = make_button("Analyze", self._request_analyze, "primary", tooltip="Re-run metadata and stream probe using yt-dlp -J")
        self.remove_btn = make_button("Remove", self.remove_selected)
        self.clear_btn = make_button("Clear", self.clear_queue)
        btn_row1.addWidget(self.analyze_btn)
        btn_row1.addWidget(self.remove_btn)
        btn_row1.addWidget(self.clear_btn)
        btn_row1.addStretch()
        layout.addLayout(btn_row1)

        btn_row2 = QHBoxLayout()
        btn_row2.setSpacing(6)
        self.import_btn = make_button("Import .txt", self.import_batch_file)
        self.export_btn = make_button("Export .txt", self.export_batch_file)
        btn_row2.addWidget(self.import_btn)
        btn_row2.addWidget(self.export_btn)
        btn_row2.addStretch()
        layout.addLayout(btn_row2)

        # Media Inspector Subcard
        insp_frame, insp = make_subcard("Media Preview")
        layout.addWidget(insp_frame)

        insp_top = QHBoxLayout()
        insp_top.setSpacing(12)
        self.thumb_label = ThumbnailBox(136, 78)
        insp_top.addWidget(self.thumb_label)

        meta_col = QVBoxLayout()
        meta_col.setSpacing(4)
        self.media_title = make_label("Paste or select a URL to preview", "strong", word_wrap=True)
        self.media_subtitle = make_label("Displays thumbnail, duration, streams, subtitles, and chapters automatically.", "muted", word_wrap=True)
        meta_col.addWidget(self.media_title)
        meta_col.addWidget(self.media_subtitle)
        badge_row = QHBoxLayout()
        badge_row.setSpacing(6)
        self.media_kind_badge = make_badge("Ready", "badge")
        self.media_formats_badge = make_badge("0 streams", "badge")
        badge_row.addWidget(self.media_kind_badge)
        badge_row.addWidget(self.media_formats_badge)
        badge_row.addStretch()
        meta_col.addLayout(badge_row)
        insp_top.addLayout(meta_col, 1)
        insp.addLayout(insp_top)

        insp_actions = QHBoxLayout()
        insp_actions.setSpacing(8)
        self.media_res_badge = make_badge("Max: —", "badge")
        self.media_res_badge.setToolTip("Maximum resolution of the original source video")
        self.picker_btn = make_button(
            "Formats / subs / chapters…",
            self._open_picker,
            tooltip="Open interactive stream, subtitle, and chapter selector",
        )
        self.picker_btn.setEnabled(False)
        insp_actions.addWidget(self.media_res_badge, 0, Qt.AlignmentFlag.AlignVCenter)
        insp_actions.addStretch()
        insp_actions.addWidget(self.picker_btn)
        insp.addLayout(insp_actions)

        self._refresh_buttons()

    def set_busy(self, busy: bool) -> None:
        self._busy = busy
        self._refresh_buttons()

    def _refresh_buttons(self) -> None:
        count = self.queue_list.count()
        set_badge(self.count_badge, f"{count} {'item' if count == 1 else 'items'}", "badge" if count else "badgeWarn")
        cur = self.selected_url()
        has_sel = cur is not None
        self.add_btn.setEnabled(not self._busy)
        self.paste_btn.setEnabled(not self._busy)
        self.remove_btn.setEnabled(has_sel and not self._busy)
        self.clear_btn.setEnabled(count > 0 and not self._busy)
        self.import_btn.setEnabled(not self._busy)
        self.export_btn.setEnabled(count > 0)
        self.analyze_btn.setEnabled(has_sel and not self._busy)
        self.picker_btn.setEnabled(bool(cur and cur in self._probe_cache and not self._busy))

    def _add_from_input(self) -> None:
        raw = self.url_input.text().strip()
        if not raw:
            return
        added = self.add_urls(raw.splitlines())
        if added:
            self.url_input.clear()
            self.url_input._last_len = 0

    def _paste_clipboard(self) -> None:
        text = QApplication.clipboard().text().strip()
        if not text:
            return
        lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith(("#", ";", "]"))]
        if lines:
            self.add_urls(lines)

    def add_urls(self, urls: list[str], auto_analyze: bool = True) -> int:
        existing = {self._item_data(i)["url"]: i for i in range(self.queue_list.count())}
        added = 0
        first_added_row = -1
        first_existing_row = -1
        for raw in urls:
            for part in raw.splitlines():
                url = part.strip()
                if not url or url.startswith(("#", ";", "]")):
                    continue
                if url in existing:
                    if first_existing_row < 0:
                        first_existing_row = existing[url]
                    continue
                row_id = self._next_id
                self._next_id += 1
                item = QListWidgetItem(f"[Queued]  {url}")
                item.setData(
                    Qt.ItemDataRole.UserRole,
                    {"id": row_id, "url": url, "status": "Queued", "title": ""},
                )
                item.setToolTip(url)
                if first_added_row < 0:
                    first_added_row = self.queue_list.count()
                self.queue_list.addItem(item)
                existing[url] = self.queue_list.count() - 1
                added += 1

        if added and auto_analyze and first_added_row >= 0:
            self.queue_list.setCurrentRow(first_added_row)
        elif added and self.queue_list.currentRow() < 0 and self.queue_list.count():
            self.queue_list.setCurrentRow(0)
        elif not added and first_existing_row >= 0 and len(urls) == 1:
            self.queue_list.setCurrentRow(first_existing_row)

        self._refresh_buttons()
        if added:
            self.queue_changed.emit()
        return added

    def _item_data(self, row: int) -> dict:
        return self.queue_list.item(row).data(Qt.ItemDataRole.UserRole)

    def _update_item_label(self, item: QListWidgetItem) -> None:
        data = item.data(Qt.ItemDataRole.UserRole)
        label = data["title"] or data["url"]
        item.setText(f"[{data['status']}]  {label}")
        item.setToolTip(f"{data['url']}\nStatus: {data['status']}")

    def all_items(self) -> list[tuple[int, str]]:
        return [(self._item_data(i)["id"], self._item_data(i)["url"]) for i in range(self.queue_list.count())]

    def all_urls(self) -> list[str]:
        return [self._item_data(i)["url"] for i in range(self.queue_list.count())]

    def selected_url(self) -> str | None:
        item = self.queue_list.currentItem()
        if not item:
            return None
        return item.data(Qt.ItemDataRole.UserRole)["url"]

    def set_item_status(self, row_id: int, status: str, title: str = "") -> None:
        for i in range(self.queue_list.count()):
            item = self.queue_list.item(i)
            data = item.data(Qt.ItemDataRole.UserRole)
            if data["id"] == row_id:
                data["status"] = status
                if title:
                    data["title"] = title
                item.setData(Qt.ItemDataRole.UserRole, data)
                self._update_item_label(item)
                break

    def reset_statuses(self) -> None:
        for i in range(self.queue_list.count()):
            item = self.queue_list.item(i)
            data = item.data(Qt.ItemDataRole.UserRole)
            data["status"] = "Queued"
            item.setData(Qt.ItemDataRole.UserRole, data)
            self._update_item_label(item)

    def remove_selected(self) -> None:
        row = self.queue_list.currentRow()
        if row >= 0:
            removed_url = self._item_data(row)["url"]
            if removed_url == self._analyzing_url:
                self._analyzing_url = None
                self.probe_cancel_requested.emit()
            self.queue_list.takeItem(row)
            self._refresh_buttons()
            self.queue_changed.emit()

    def clear_queue(self) -> None:
        had_probe = self._analyzing_url is not None
        self._analyzing_url = None
        self.queue_list.clear()
        if had_probe:
            self.probe_cancel_requested.emit()
        self._refresh_buttons()
        self.queue_changed.emit()

    def import_batch_file(self) -> None:
        path, _ = QFileDialog.getOpenFileName(
            self, "Import URL List (.txt)", "", "Text files (*.txt);;All files (*)"
        )
        if not path:
            return
        self.import_file_path(Path(path))

    def import_file_path(self, path: Path) -> int:
        if not path.is_file():
            return 0
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        return self.add_urls(lines)

    def export_batch_file(self) -> None:
        urls = self.all_urls()
        if not urls:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Export URL List", "urls_ytdlp.txt", "Text files (*.txt)"
        )
        if not path:
            return
        Path(path).write_text("\n".join(urls) + "\n", encoding="utf-8")

    def _begin_analyze(self, url: str, *, force: bool = False) -> None:
        if not url:
            return
        if force:
            self._probe_cache.pop(url, None)
        elif url in self._probe_cache or url == self._analyzing_url:
            return
        self._analyzing_url = url
        self.thumb_label.set_placeholder("Loading\npreview…")
        self.media_title.setText("Fetching media info…")
        self.media_subtitle.setText(url)
        set_badge(self.media_kind_badge, "Analyzing…", "badge")
        set_badge(self.media_formats_badge, "Checking streams…", "badge")
        set_badge(self.media_res_badge, "Max: …", "badge")
        self.media_res_badge.setToolTip("Detecting maximum original resolution…")
        self._refresh_buttons()
        self.analyze_requested.emit(url)

    def _request_analyze(self) -> None:
        url = self.selected_url()
        if url:
            self._begin_analyze(url, force=True)

    def set_quick_preview(self, url: str, quick_info: dict, thumb_bytes: bytes) -> None:
        if url in self._probe_cache:
            return
        title = quick_info.get("title") or ""
        if title:
            for i in range(self.queue_list.count()):
                item = self.queue_list.item(i)
                data = item.data(Qt.ItemDataRole.UserRole)
                if data["url"] == url and not data["title"]:
                    data["title"] = title
                    item.setData(Qt.ItemDataRole.UserRole, data)
                    self._update_item_label(item)
        if self.selected_url() == url:
            self.thumb_label.set_image_bytes(thumb_bytes)
            if title:
                self.media_title.setText(title)
            uploader = quick_info.get("uploader") or "Loading stream details…"
            self.media_subtitle.setText(uploader)
            set_badge(self.media_kind_badge, "Preview", "badge")
            set_badge(self.media_formats_badge, "Loading streams…", "badge")
            set_badge(self.media_res_badge, "Max: …", "badge")
            self.media_res_badge.setToolTip("Detecting maximum original resolution…")

    def set_probe_result(self, url: str, info: dict, thumb_bytes: bytes) -> None:
        if self._analyzing_url == url:
            self._analyzing_url = None
        self._probe_cache[url] = (info, thumb_bytes)
        title = info.get("title") or ""
        if title:
            for i in range(self.queue_list.count()):
                item = self.queue_list.item(i)
                data = item.data(Qt.ItemDataRole.UserRole)
                if data["url"] == url:
                    data["title"] = title
                    item.setData(Qt.ItemDataRole.UserRole, data)
                    self._update_item_label(item)
        if self.selected_url() == url:
            self._render_inspector(url)
        self._refresh_buttons()

    def set_probe_error(self, url: str, error: str) -> None:
        if self._analyzing_url == url:
            self._analyzing_url = None
        if self.selected_url() == url and url not in self._probe_cache:
            self.media_title.setText("Analysis failed")
            self.media_subtitle.setText(error[:240])
            set_badge(self.media_kind_badge, "Error", "badgeErr")
            set_badge(self.media_formats_badge, "—", "badge")
            set_badge(self.media_res_badge, "Max: —", "badge")
            self.media_res_badge.setToolTip("Resolution unavailable")
        self._refresh_buttons()

    def get_cached_probe(self, url: str) -> dict | None:
        entry = self._probe_cache.get(url)
        return entry[0] if entry else None

    def _on_selection_changed(self, _row: int) -> None:
        url = self.selected_url()
        if url and url in self._probe_cache:
            self._render_inspector(url)
        elif url:
            self._begin_analyze(url, force=False)
        else:
            self.thumb_label.set_placeholder("No\npreview")
            self.media_title.setText("Paste or select a URL to preview")
            self.media_subtitle.setText("Displays thumbnail, duration, streams, subtitles, and chapters automatically.")
            set_badge(self.media_kind_badge, "Ready", "badge")
            set_badge(self.media_formats_badge, "0 streams", "badge")
            set_badge(self.media_res_badge, "Max: —", "badge")
            self.media_res_badge.setToolTip("Maximum resolution of the original source video")
        self._refresh_buttons()

    def _render_inspector(self, url: str) -> None:
        info, thumb_bytes = self._probe_cache[url]
        if not self.thumb_label.set_image_bytes(thumb_bytes):
            self.thumb_label.set_placeholder("Preview\nN/A")

        title = info.get("title") or url
        uploader = info.get("uploader") or info.get("channel") or "Unknown uploader"
        dur = _fmt_duration(info.get("duration"))
        is_playlist = info.get("_type") == "playlist"
        is_live = bool(info.get("is_live"))
        entries = info.get("entries") or []
        formats = info.get("formats") or []

        self.media_title.setText(title)
        if is_playlist:
            self.media_subtitle.setText(f"{uploader} · Playlist with {len(entries)} entries")
            set_badge(self.media_kind_badge, f"Playlist ({len(entries)})", "badgeWarn")
        elif is_live:
            self.media_subtitle.setText(f"{uploader} · Live stream")
            set_badge(self.media_kind_badge, "LIVE", "badgeErr")
        else:
            self.media_subtitle.setText(f"{uploader} · Duration {dur}")
            set_badge(self.media_kind_badge, "Video / Media", "badgeOk")

        set_badge(self.media_formats_badge, f"{len(formats)} streams", "badge" if formats else "badgeWarn")
        res_text, res_tip = _extract_max_resolution(info)
        set_badge(self.media_res_badge, res_text, "badge")
        self.media_res_badge.setToolTip(res_tip)

    def _open_picker(self) -> None:
        url = self.selected_url()
        if url and url in self._probe_cache:
            self.open_format_picker_requested.emit(url)
