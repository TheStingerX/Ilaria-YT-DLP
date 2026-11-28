"""Shared Ilaria dark-lavender theme helpers and custom widgets."""
from pathlib import Path

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel, QPushButton,
    QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

APP_ROOT = Path(__file__).resolve().parent
ASSETS_DIR = APP_ROOT / "assets"


def load_stylesheet() -> str:
    qss_path = ASSETS_DIR / "style.qss"
    text = qss_path.read_text(encoding="utf-8")
    chevron = (ASSETS_DIR / "chevron.png").as_posix()
    return text.replace("__CHEVRON__", chevron)


def make_label(text: str, object_name: str = "", word_wrap: bool = False) -> QLabel:
    lbl = QLabel(text)
    if object_name:
        lbl.setObjectName(object_name)
    lbl.setTextFormat(Qt.TextFormat.PlainText)
    lbl.setWordWrap(word_wrap)
    return lbl


def make_badge(text: str, tone: str = "badge") -> QLabel:
    """tone: 'badge' | 'badgeOk' | 'badgeWarn' | 'badgeErr'"""
    lbl = make_label(text, tone)
    lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
    lbl.setSizePolicy(QSizePolicy.Policy.Maximum, QSizePolicy.Policy.Fixed)
    return lbl


def set_badge(lbl: QLabel, text: str, tone: str = "badge") -> None:
    lbl.setText(text)
    lbl.setObjectName(tone)
    lbl.style().unpolish(lbl)
    lbl.style().polish(lbl)


def make_card(heading: str = "", compact: bool = False, object_name: str = "card") -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName(object_name)
    layout = QVBoxLayout(frame)
    v_margin = 10 if compact else 15
    layout.setContentsMargins(16, v_margin, 16, v_margin)
    layout.setSpacing(6 if compact else 10)
    if heading:
        layout.addWidget(make_label(heading, "section" if object_name == "card" else "subsection"))
    return frame, layout


def make_subcard(heading: str = "") -> tuple[QFrame, QVBoxLayout]:
    frame = QFrame()
    frame.setObjectName("subcard")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(14, 11, 14, 11)
    layout.setSpacing(8)
    if heading:
        layout.addWidget(make_label(heading, "subsection"))
    return frame, layout


def make_divider() -> QFrame:
    line = QFrame()
    line.setObjectName("divider")
    line.setFrameShape(QFrame.Shape.HLine)
    return line


def make_button(text: str, callback=None, object_name: str = "", tooltip: str = "") -> QPushButton:
    btn = QPushButton(text)
    if object_name:
        btn.setObjectName(object_name)
    btn.setCursor(Qt.CursorShape.PointingHandCursor)
    if tooltip:
        btn.setToolTip(tooltip)
    if callback is not None:
        btn.clicked.connect(callback)
    return btn


def configure_combo(combo: QComboBox) -> QComboBox:
    combo.setCursor(Qt.CursorShape.PointingHandCursor)
    view = combo.view()
    if view is not None:
        view.setObjectName("outputFormats")
    return combo


def set_combo_data_or_append(combo: QComboBox, value: str, fallback: str = "0") -> None:
    target = (value or fallback).strip()
    idx = combo.findData(target)
    if idx < 0:
        idx = combo.findData(target.upper())
    if idx < 0 and target:
        combo.addItem(target, target)
        idx = combo.findData(target)
    combo.setCurrentIndex(max(0, idx))


def make_scroll_tab(compact: bool = False) -> tuple[QScrollArea, QWidget, QVBoxLayout]:
    scroll = QScrollArea()
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.Shape.NoFrame)
    content = QWidget()
    content.setObjectName("scrollContent")
    layout = QVBoxLayout(content)
    margin = 10 if compact else 14
    layout.setContentsMargins(margin, margin, margin, margin)
    layout.setSpacing(10 if compact else 12)
    scroll.setWidget(content)
    return scroll, content, layout


class Switch(QCheckBox):
    """Lavender pill toggle switch matching Ilaria Dataset Studio."""

    def __init__(self, checked: bool = False, tooltip: str = "", parent=None):
        super().__init__(parent)
        self.setFixedSize(36, 24)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setChecked(checked)
        if tooltip:
            self.setToolTip(tooltip)

    def paintEvent(self, _event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        enabled = self.isEnabled()
        checked = self.isChecked()
        if not enabled:
            track = QColor("#302d42" if checked else "#252838")
            knob = QColor("#8f8a9e" if checked else "#666b80")
        else:
            track = QColor("#b6a5ff" if checked else "#393e54")
            knob = QColor("#ffffff" if checked else "#aeb5cb")
        painter.setBrush(track)
        painter.drawRoundedRect(QRectF(1, 3.5, 34, 17), 8.5, 8.5)
        painter.setBrush(knob)
        painter.drawEllipse(QRectF(19.5 if checked else 3.5, 5.5, 13, 13))
        if self.hasFocus():
            painter.setPen(QPen(QColor("#d1c4ff"), 1))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(0.5, 2.5, 35, 19), 9.5, 9.5)


def make_switch_row(
    title: str,
    subtitle: str = "",
    checked: bool = False,
    tooltip: str = "",
) -> tuple[QWidget, Switch]:
    row = QWidget()
    row.setObjectName("transparent")
    layout = QHBoxLayout(row)
    layout.setContentsMargins(0, 2, 0, 2)
    layout.setSpacing(10)

    texts = QVBoxLayout()
    texts.setContentsMargins(0, 0, 0, 0)
    texts.setSpacing(1)
    title_lbl = make_label(title, "strong")
    texts.addWidget(title_lbl)
    if subtitle:
        sub_lbl = make_label(subtitle, "muted", word_wrap=True)
        texts.addWidget(sub_lbl)
    layout.addLayout(texts, 1)

    sw = Switch(checked=checked, tooltip=tooltip)
    if tooltip:
        row.setToolTip(tooltip)
    layout.addWidget(sw, alignment=Qt.AlignmentFlag.AlignVCenter)
    return row, sw
