"""главная форма коталога тур снаряжения"""
import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

import config
from app import database, pricing, resources
from app.product_card import ProductCard

LOGO_HEIGHT = 48

STYLE_SHEET = f"""
* {{
    font-family: {config.FONT_FAMILY};
    font-size: 11pt;
}}
QWidget#mainWidget, QScrollArea, QWidget#cardsContainer {{
    background: {config.COLOR_MAIN_BACKGROUND};
}}
QFrame#header {{
    background: {config.COLOR_ADDITIONAL_BACKGROUND};
}}
QLabel {{
    background: transparent;
}}
QLabel#headerTitle {{
    color: {config.COLOR_ACCENT};
    font-size: 18pt;
    font-weight: bold;
}}
QFrame#productCard {{
    background: {config.COLOR_MAIN_BACKGROUND};
    border: 1px solid {config.COLOR_ACCENT};
    border-radius: 6px;
}}
QFrame#productCard[lowStock="true"] {{
    background: {config.COLOR_LOW_STOCK};
}}
QLabel#cardTitle {{
    font-weight: bold;
    font-size: 13pt;
}}
QLabel#cardPrice {{
    font-size: 13pt;
    font-weight: bold;
    min-width: 150px;
}}
"""


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setObjectName("mainWidget")
        self.setWindowTitle(config.MAIN_WINDOW_TITLE)
        self.setWindowIcon(resources.load_app_icon())
        self.setStyleSheet(STYLE_SHEET)
        self.resize(1000, 720)
        self._build_layout()
        self.reload_catalog()

    def _build_layout(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._create_header())
        root.addWidget(self._create_catalog_area(), stretch=1)

    def _create_header(self):
        header = QFrame()
        header.setObjectName("header")
        layout = QHBoxLayout(header)
        layout.setContentsMargins(16, 8, 16, 8)
        logo_pixmap = resources.load_logo(LOGO_HEIGHT)
        if logo_pixmap is not None:
            logo_label = QLabel()
            logo_label.setPixmap(logo_pixmap)
            layout.addWidget(logo_label)
        title = QLabel("Каталог туристического снаряжения")
        title.setObjectName("headerTitle")
        layout.addWidget(title)
        layout.addStretch(1)
        return header

    def _create_catalog_area(self):
        self.cards_container = QWidget()
        self.cards_container.setObjectName("cardsContainer")
        self.cards_layout = QVBoxLayout(self.cards_container)
        self.cards_layout.setContentsMargins(16, 16, 16, 16)
        self.cards_layout.setSpacing(10)
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setFrameShape(QFrame.NoFrame)
        scroll_area.setWidget(self.cards_container)
        return scroll_area

    def reload_catalog(self):
        # пересчитывает каталог из базы и расчитывает
        self._clear_cards()
        try:
            items = self._load_items()
        except (sqlite3.Error, OSError) as error:
            self._show_load_error(error)
            return
        if not items:
            self.cards_layout.addWidget(QLabel("В каталоге пока нет товаров."))
        for item in items:
            card = ProductCard(item)
            card.clicked.connect(self.on_product_clicked)
            self.cards_layout.addWidget(card)
        self.cards_layout.addStretch(1)

    def _load_items(self):
        period_start, period_end = pricing.get_previous_month_range(
            config.REFERENCE_DATE
        )
        return database.load_catalog(period_start, period_end)

    def _clear_cards(self):
        while self.cards_layout.count():
            layout_item = self.cards_layout.takeAt(0)
            widget = layout_item.widget()
            if widget is not None:
                widget.deleteLater()

    def _show_load_error(self, error):
        QMessageBox.critical(
            self,
            "ошибка загрузки каталога",
            f" {error}",
        )

    def on_product_clicked(self, product_id):
        return None
