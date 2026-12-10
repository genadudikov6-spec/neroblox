"""окно заказа: состав, изменение количества, подтверждение"""
import sqlite3

from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

import config
from app import database, messages, pricing

COLUMN_TITLES = ["Товар", "Исполнение", "Цена", "Количество", "Сумма", ""]
COLUMN_SUM = 4


class CartDialog(QDialog):
    def __init__(self, cart, user, parent=None):
        super().__init__(parent)
        self.cart = cart
        self.user = user
        self.order_created = False
        self.setWindowTitle(f"{config.APP_NAME} — Оформление заказа")
        self.resize(940, 520)
        self._build_layout()
        self._fill_table()

    def _build_layout(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)
        date_text = config.REFERENCE_DATE.strftime("%d.%m.%Y")
        title = QLabel(f"Заказ от {date_text}, клиент: {self.user.full_name}")
        title.setObjectName("sectionTitle")
        root.addWidget(title)
        self.table = QTableWidget(0, len(COLUMN_TITLES))
        self.table.setHorizontalHeaderLabels(COLUMN_TITLES)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionMode(QAbstractItemView.NoSelection)
        self.table.verticalHeader().setVisible(False)
        self.table.verticalHeader().setDefaultSectionSize(42)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for column in range(1, len(COLUMN_TITLES)):
            header.setSectionResizeMode(column, QHeaderView.ResizeToContents)
        root.addWidget(self.table, stretch=1)
        self.total_label = QLabel()
        self.total_label.setObjectName("cardTitle")
        root.addWidget(self.total_label)
        root.addLayout(self._create_buttons())

    def _create_buttons(self):
        layout = QHBoxLayout()
        back_button = QPushButton("Назад")
        back_button.setObjectName("secondaryButton")
        back_button.clicked.connect(self.reject)
        cancel_button = QPushButton("Отказаться от заказа")
        cancel_button.setObjectName("secondaryButton")
        cancel_button.clicked.connect(self.on_cancel_order_clicked)
        self.confirm_button = QPushButton("Подтвердить заказ")
        self.confirm_button.clicked.connect(self.on_confirm_clicked)
        layout.addWidget(back_button)
        layout.addWidget(cancel_button)
        layout.addStretch(1)
        layout.addWidget(self.confirm_button)
        return layout

    def _fill_table(self):
        self.table.setRowCount(len(self.cart.lines))
        for row, line in enumerate(self.cart.lines):
            self._fill_row(row, line)
        self._update_totals()

    def _fill_row(self, row, line):
        product_text = f"{line.manufacturer} │ {line.product_name}"
        self.table.setItem(row, 0, QTableWidgetItem(product_text))
        self.table.setItem(row, 1, QTableWidgetItem(line.variant_name))
        self.table.setItem(
            row, 2, QTableWidgetItem(pricing.format_price(line.unit_price))
        )
        spin_box = QSpinBox()
        spin_box.setRange(1, line.stock)
        spin_box.setValue(line.quantity)
        spin_box.valueChanged.connect(
            lambda value, variant_id=line.product_variant_id: (
                self.on_quantity_changed(variant_id, value)
            )
        )
        self.table.setCellWidget(row, 3, spin_box)
        self.table.setItem(row, COLUMN_SUM, QTableWidgetItem(""))
        delete_button = QPushButton("Удалить")
        delete_button.setObjectName("secondaryButton")
        delete_button.clicked.connect(
            lambda checked=False, variant_id=line.product_variant_id: (
                self.on_remove_clicked(variant_id)
            )
        )
        self.table.setCellWidget(row, 5, delete_button)

    def _update_totals(self):
        for row, line in enumerate(self.cart.lines):
            sum_text = pricing.format_price(line.line_total)
            self.table.item(row, COLUMN_SUM).setText(sum_text)
        total_text = pricing.format_price(self.cart.get_total())
        self.total_label.setText(f"Итого к оплате: {total_text}")
        self.confirm_button.setEnabled(not self.cart.is_empty())

    def on_quantity_changed(self, product_variant_id, quantity):
        self.cart.set_quantity(product_variant_id, quantity)
        self._update_totals()

    def on_remove_clicked(self, product_variant_id):
        line = self.cart.find_line(product_variant_id)
        if line is None:
            return
        confirmed = messages.ask_confirmation(
            self,
            "Удаление позиции",
            f"Удалить из заказа «{line.product_name}» ({line.variant_name})?",
            "Удалить",
            "Оставить",
        )
        if not confirmed:
            return
        self.cart.remove_line(product_variant_id)
        self._fill_table()

    def on_cancel_order_clicked(self):
        if self.cart.is_empty():
            self.reject()
            return
        confirmed = messages.ask_confirmation(
            self,
            "Отказ от заказа",
            "Все выбранные позиции будут удалены из заказа. "
            "Отказаться от заказа?",
            "Отказаться",
            "Вернуться к заказу",
        )
        if not confirmed:
            return
        self.cart.clear()
        self.reject()

    def on_confirm_clicked(self):
        if self.cart.is_empty():
            messages.show_warning(
                self,
                "Заказ пуст",
                "Добавьте в заказ хотя бы одну позицию из каталога.",
            )
            return
        total_text = pricing.format_price(self.cart.get_total())
        confirmed = messages.ask_confirmation(
            self,
            "Подтверждение заказа",
            f"Оформить заказ на сумму {total_text}? "
            "Количество товара на складе будет уменьшено.",
            "Оформить",
            "Вернуться к заказу",
        )
        if not confirmed:
            return
        self._save_order()

    def _save_order(self):
        lines = [
            (line.product_variant_id, line.quantity, float(line.unit_price))
            for line in self.cart.lines
        ]
        try:
            order_id = database.create_order(
                self.user.user_id, config.REFERENCE_DATE, lines
            )
        except database.OrderError as error:
            messages.show_warning(self, "Заказ не оформлен", str(error))
            return
        except (sqlite3.Error, OSError) as error:
            messages.show_error(
                self,
                "Ошибка базы данных",
                f"Не удалось сохранить заказ: {error}. "
                "Заказ не оформлен, повторите попытку.",
            )
            return
        total_text = pricing.format_price(self.cart.get_total())
        self.cart.clear()
        self.order_created = True
        messages.show_info(
            self,
            "Заказ оформлен",
            f"Заказ №{order_id} успешно оформлен на сумму {total_text}.",
        )
        self.accept()
