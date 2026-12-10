# форма просмотра моделей
import sqlite3
from decimal import Decimal

from PySide6.QtCore import Qt, QRegularExpression
from PySide6.QtGui import QRegularExpressionValidator
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

import config
from app import database, messages, pricing, resources
from app.cart import CartLine

PICTURE_WIDTH = 260
PICTURE_HEIGHT = 200


class ProductWindow(QDialog):
    def __init__(self, item, cart, parent=None):
        super().__init__(parent)
        self.item = item
        self.cart = cart
        self.variants = []
        self.available_variants = []
        self.setWindowTitle(f"{config.APP_NAME} — {item.name}")
        self.resize(780, 700)
        self._load_variants()
        self._build_layout()

    def _load_variants(self):
        try:
            self.variants = database.load_variants(self.item.product_id)
        except (sqlite3.Error, OSError) as error:
            messages.show_error(
                self.parent(),
                "Ошибка загрузки данных",
                f"Не удалось получить остатки по исполнениям {error}",
            )
            self.variants = []
        self.available_variants = [
            variant for variant in self.variants if variant.stock_quantity > 0
        ]

    def _build_layout(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)
        root.addLayout(self._create_summary())
        root.addWidget(self._create_section_title("Описание:"))
        description = QLabel(self.item.description or "Описание отсутствует.")
        description.setWordWrap(True)
        root.addWidget(description)
        root.addWidget(self._create_section_title("Остатки по исполнениям:"))
        root.addWidget(self._create_variants_table())
        root.addWidget(self._create_section_title("Добавить в заказ:"))
        root.addLayout(self._create_order_form())
        self.status_label = QLabel("")
        self.status_label.setObjectName("statusLabel")
        root.addWidget(self.status_label)
        root.addStretch(1)
        root.addLayout(self._create_bottom_buttons())

    def _create_section_title(self, text):
        label = QLabel(text)
        label.setObjectName("sectionTitle")
        return label

    def _create_summary(self):
        layout = QHBoxLayout()
        layout.setSpacing(16)
        picture = QLabel()
        picture.setFixedSize(PICTURE_WIDTH, PICTURE_HEIGHT)
        picture.setAlignment(Qt.AlignCenter)
        picture.setPixmap(
            resources.load_product_picture(
                self.item.image_file, PICTURE_WIDTH, PICTURE_HEIGHT
            )
        )
        layout.addWidget(picture)
        info = QVBoxLayout()
        info.setSpacing(4)
        title = QLabel(self.item.name)
        title.setObjectName("cardTitle")
        title.setWordWrap(True)
        info.addWidget(title)
        info.addWidget(QLabel(f"Производитель: {self.item.manufacturer}"))
        info.addWidget(QLabel(f"Категория: {self.item.category}"))
        info.addWidget(QLabel(f"Материал: {self.item.material}"))
        info.addWidget(self._create_price_label())
        info.addStretch(1)
        layout.addLayout(info, stretch=1)
        return layout

    def _create_price_label(self):
        final_price = self._get_final_price()
        final_text = pricing.format_price(final_price)
        label = QLabel()
        label.setObjectName("cardPrice")
        label.setTextFormat(Qt.RichText)
        if self.item.was_ordered_last_month:
            label.setText(f"Цена: {final_text}")
            return label
        base_text = pricing.format_price(self.item.base_price)
        old_price = f'<span style="font-weight:normal"><s>{base_text}</s></span>'
        label.setText(f"Цена: {old_price} {final_text}")
        return label

    def _get_final_price(self):
        return pricing.calculate_final_price(
            self.item.base_price, self.item.was_ordered_last_month
        )

    def _create_variants_table(self):
        table = QTableWidget(len(self.variants), 2)
        table.setHorizontalHeaderLabels(["Исполнение", "Остаток, шт."])
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        table.setSelectionMode(QAbstractItemView.NoSelection)
        table.verticalHeader().setVisible(False)
        table.horizontalHeader().setStretchLastSection(True)
        table.setColumnWidth(0, 300)
        table.setMaximumHeight(170)
        for row, variant in enumerate(self.variants):
            table.setItem(row, 0, QTableWidgetItem(variant.variant_name))
            table.setItem(
                row, 1, QTableWidgetItem(str(variant.stock_quantity))
            )
        return table

    def _create_order_form(self):
        layout = QHBoxLayout()
        layout.setSpacing(10)
        self.variant_combo = QComboBox()
        for index, variant in enumerate(self.available_variants):
            self.variant_combo.addItem(
                f"{variant.variant_name} (в наличии {variant.stock_quantity})",
                index,
            )
        self.quantity_edit = QLineEdit()
        self.quantity_edit.setPlaceholderText("Количество")
        self.quantity_edit.setFixedWidth(120)
        self.quantity_edit.setValidator(
            QRegularExpressionValidator(QRegularExpression(r"\d{0,6}"))
        )
        self.quantity_edit.returnPressed.connect(self.on_add_clicked)
        self.add_button = QPushButton("Добавить в заказ")
        self.add_button.clicked.connect(self.on_add_clicked)
        layout.addWidget(QLabel("Исполнение:"))
        layout.addWidget(self.variant_combo, stretch=1)
        layout.addWidget(self.quantity_edit)
        layout.addWidget(self.add_button)
        if not self.available_variants:
            self._disable_order_form()
        return layout

    def _disable_order_form(self):
        self.variant_combo.setEnabled(False)
        self.quantity_edit.setEnabled(False)
        self.add_button.setEnabled(False)
        self.variant_combo.addItem("Нет в наличии")

    def _create_bottom_buttons(self):
        layout = QHBoxLayout()
        back_button = QPushButton("Назад")
        back_button.setObjectName("secondaryButton")
        back_button.clicked.connect(self.reject)
        layout.addWidget(back_button)
        layout.addStretch(1)
        return layout

    def _read_quantity(self):
        text = self.quantity_edit.text().strip()
        if not text:
            messages.show_warning(
                self,
                "Количество не указано",
                "Введите количество единиц товара "
                "и нажмите «Добавить в заказ».",
            )
            return None
        try:
            quantity = int(text)
        except ValueError:
            quantity = 0
        if quantity <= 0:
            messages.show_warning(
                self,
                "Некорректное количество",
                "Количество должно быть целым числом больше нуля. "
                "Исправьте значение и повторите попытку.",
            )
            return None
        return quantity

    def on_add_clicked(self):
        quantity = self._read_quantity()
        if quantity is None:
            return
        variant = self.available_variants[self.variant_combo.currentData()]
        in_cart = self.cart.get_quantity(variant.product_variant_id)
        can_add = variant.stock_quantity - in_cart
        if quantity > can_add:
            messages.show_warning(
                self,
                "Недостаточно товара",
                f"Исполнение «{variant.variant_name}»: в наличии "
                f"{variant.stock_quantity} шт., уже в заказе {in_cart} шт. "
                f"Можно добавить не более {can_add} шт. "
                "Уменьшите количество или выберите другое исполнение.",
            )
            return
        self.cart.add_line(
            CartLine(
                product_variant_id=variant.product_variant_id,
                product_name=self.item.name,
                manufacturer=self.item.manufacturer,
                variant_name=variant.variant_name,
                unit_price=Decimal(self._get_final_price()),
                quantity=quantity,
                stock=variant.stock_quantity,
            )
        )
        self.quantity_edit.clear()
        self.status_label.setText(
            f"Добавлено в заказ: {variant.variant_name}, {quantity} шт. "
            "Выберите другое исполнение или нажмите «Назад» и откройте заказ."
        )
