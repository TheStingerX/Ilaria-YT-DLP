"""Tab 5: SponsorBlock (all 11 official categories)."""
from __future__ import annotations

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QLineEdit,
    QWidget,
)

from options_model import DownloadOptions, SPONSORBLOCK_CATEGORIES
from theme import configure_combo, make_button, make_label, make_scroll_tab, make_subcard


class SponsorBlockTab(QWidget):
    changed = Signal()

    def __init__(self, compact: bool = False, parent=None):
        super().__init__(parent)
        self._loading = False
        self._cat_combos: dict[str, QComboBox] = {}

        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        scroll, _content, layout = make_scroll_tab(compact)
        outer.addWidget(scroll)

        # --- General Mode ---
        top_card, top_lay = make_subcard("SponsorBlock Mode")
        top_lay.addWidget(make_label(
            "Use the SponsorBlock API to remove segments or mark chapters for sponsors, intros, outros, etc.",
            "muted",
            word_wrap=True,
        ))
        mode_row = QHBoxLayout()
        mode_row.addWidget(make_label("Active mode", "strong"))
        self.sponsorblock_mode = configure_combo(QComboBox())
        for val, lbl in (
            ("off", "Off (no SponsorBlock flags)"),
            ("custom", "Custom per category (table below)"),
            ("mark_all", "Mark all categories as chapters (--sponsorblock-mark all)"),
            ("remove_default", "Remove default categories: all,-filler (--sponsorblock-remove default)"),
            ("no_sponsorblock", "Explicitly disable (--no-sponsorblock)"),
        ):
            self.sponsorblock_mode.addItem(lbl, val)
        self.sponsorblock_mode.currentIndexChanged.connect(self._on_mode_changed)
        mode_row.addWidget(self.sponsorblock_mode, 1)
        top_lay.addLayout(mode_row)

        quick = QHBoxLayout()
        quick.setSpacing(6)
        quick.addWidget(make_label("Quick actions:", "muted"))
        quick.addWidget(make_button("Mark all", self._preset_mark_all, "chip"))
        quick.addWidget(make_button("Remove all (no filler)", self._preset_remove_all, "chip"))
        quick.addWidget(make_button("Sponsor only", self._preset_sponsor_only, "chip"))
        quick.addWidget(make_button("Reset", self._preset_reset, "chip"))
        quick.addStretch()
        top_lay.addLayout(quick)
        layout.addWidget(top_card)

        # --- Categories ---
        cat_card, cat_lay = make_subcard("Per-Category Configuration")
        grid = QGridLayout()
        grid.setHorizontalSpacing(12)
        grid.setVerticalSpacing(6)
        grid.setColumnStretch(0, 2)
        grid.setColumnStretch(1, 1)

        for r, (cat_id, desc, can_remove) in enumerate(SPONSORBLOCK_CATEGORIES):
            lbl = make_label(f"{cat_id} — {desc}")
            combo = configure_combo(QComboBox())
            combo.addItem("Ignore", "ignore")
            combo.addItem("Mark chapter", "mark")
            if can_remove:
                combo.addItem("Remove segment", "remove")
            combo.setToolTip(
                f"SponsorBlock category '{cat_id}'"
                + ("" if can_remove else " (removal unsupported by yt-dlp; chapter marking only)")
            )
            combo.currentIndexChanged.connect(self._on_category_changed)
            self._cat_combos[cat_id] = combo
            grid.addWidget(lbl, r, 0)
            grid.addWidget(combo, r, 1)

        cat_lay.addLayout(grid)
        layout.addWidget(cat_card)

        # --- Customization ---
        cfg_card, cfg_lay = make_subcard("Chapter Title & API Server")
        cfg_grid = QGridLayout()
        cfg_grid.setHorizontalSpacing(12)
        cfg_grid.setVerticalSpacing(8)
        cfg_grid.setColumnStretch(0, 1)
        cfg_grid.setColumnStretch(1, 1)

        cfg_grid.addWidget(make_label("Chapter title template (--sponsorblock-chapter-title)", "muted"), 0, 0)
        self.sponsorblock_chapter_title = QLineEdit()
        self.sponsorblock_chapter_title.setPlaceholderText("[SponsorBlock]: %(category_names)l")
        self.sponsorblock_chapter_title.setToolTip("--sponsorblock-chapter-title TEMPLATE")
        self.sponsorblock_chapter_title.textChanged.connect(self._emit_changed)
        cfg_grid.addWidget(self.sponsorblock_chapter_title, 1, 0)

        cfg_grid.addWidget(make_label("SponsorBlock API URL (--sponsorblock-api)", "muted"), 0, 1)
        self.sponsorblock_api = QLineEdit()
        self.sponsorblock_api.setPlaceholderText("https://sponsor.ajay.app")
        self.sponsorblock_api.setToolTip("--sponsorblock-api URL")
        self.sponsorblock_api.textChanged.connect(self._emit_changed)
        cfg_grid.addWidget(self.sponsorblock_api, 1, 1)

        cfg_lay.addLayout(cfg_grid)
        layout.addWidget(cfg_card)
        layout.addStretch()

    def _emit_changed(self, *_args):
        if not self._loading:
            self.changed.emit()

    def _on_mode_changed(self, *_args):
        is_custom = self.sponsorblock_mode.currentData() == "custom"
        for combo in self._cat_combos.values():
            combo.setEnabled(is_custom)
        self._emit_changed()

    def _on_category_changed(self, *_args):
        if not self._loading:
            self.changed.emit()

    def _apply_categories(self, mode: str, mapping: dict[str, str]):
        self._loading = True
        try:
            self.sponsorblock_mode.setCurrentIndex(max(0, self.sponsorblock_mode.findData(mode)))
            for cat_id, combo in self._cat_combos.items():
                val = mapping.get(cat_id, "ignore")
                idx = combo.findData(val)
                combo.setCurrentIndex(max(0, idx))
            is_custom = mode == "custom"
            for combo in self._cat_combos.values():
                combo.setEnabled(is_custom)
        finally:
            self._loading = False
        self.changed.emit()

    def _preset_mark_all(self):
        self._apply_categories("custom", {cat: "mark" for cat, _, _ in SPONSORBLOCK_CATEGORIES})

    def _preset_remove_all(self):
        mapping = {}
        for cat, _, can_remove in SPONSORBLOCK_CATEGORIES:
            if not can_remove or cat == "filler":
                mapping[cat] = "ignore"
            else:
                mapping[cat] = "remove"
        self._apply_categories("custom", mapping)

    def _preset_sponsor_only(self):
        mapping = {cat: ("remove" if cat == "sponsor" else "ignore") for cat, _, _ in SPONSORBLOCK_CATEGORIES}
        self._apply_categories("custom", mapping)

    def _preset_reset(self):
        self._apply_categories("off", {cat: "ignore" for cat, _, _ in SPONSORBLOCK_CATEGORIES})

    def load_options(self, opts: DownloadOptions) -> None:
        self._loading = True
        try:
            self.sponsorblock_mode.setCurrentIndex(max(0, self.sponsorblock_mode.findData(opts.sponsorblock_mode)))
            for cat_id, combo in self._cat_combos.items():
                val = opts.sponsorblock_categories.get(cat_id, "ignore")
                combo.setCurrentIndex(max(0, combo.findData(val)))
            self.sponsorblock_chapter_title.setText(opts.sponsorblock_chapter_title)
            self.sponsorblock_api.setText(opts.sponsorblock_api)
            is_custom = opts.sponsorblock_mode == "custom"
            for combo in self._cat_combos.values():
                combo.setEnabled(is_custom)
        finally:
            self._loading = False

    def save_options(self, opts: DownloadOptions) -> None:
        opts.sponsorblock_mode = self.sponsorblock_mode.currentData()
        opts.sponsorblock_categories = {
            cat_id: combo.currentData() for cat_id, combo in self._cat_combos.items()
        }
        opts.sponsorblock_chapter_title = self.sponsorblock_chapter_title.text().strip()
        opts.sponsorblock_api = self.sponsorblock_api.text().strip()
