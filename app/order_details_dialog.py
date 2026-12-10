# состав заказа может менять админ
import sqlite3
from decimal import Decimal

from PySide6.QtCore import QDate
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDateEdit,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

import config
from app import database, messages, pricing
from app.dates import format_date

COLUMN_TITLES = [
    "Модель",
    "Производитель",
    "Исполнение",
    "Количество",
    "Цена за единицу",
    "Сумма",
]


class OrderDetailsDialog(QDialog):
    def __init__(self, order, user, parent=None):
        super().__init__(parent)
        self.order = order
        self.user = user
        self.items = []
        self.changed = False
        self.setWindowTitle(f"{config.APP_NAME} — Заказ №{order.order_id}")
        self.resize(940, 560)
        self._build_layout()
        self.reload_items()

    def _build_layout(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)
        title = QLabel(
            f"Заказ №{self.order.order_id}, клиент: {self.order.client_name}"
        )
        title.setObjectName("sectionTitle")
        root.addWidget(title)
        root.addLayout(self._create_date_row())
        self.table = QTableWidget(0, len(COLUMN_TITLES))
        self.table.setHorizontalHeaderLabels(COLUMN_TITLES)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        for column in range(1, len(COLUMN_TITLES)):
            header.setSectionResizeMode(column, QHeaderView.ResizeToContents)
        root.addWidget(self.table, stretch=1)
        self.total_label = QLabel()
        self.total_label.setObjectName("cardTitle")
        root.addWidget(self.total_label)
        root.addLayout(self._create_buttons())

    def _create_date_row(self):
        layout = QHBoxLayout()
        layout.setSpacing(10)
        self.date_edit = None
        if not self.user.is_admin:
            date_text = format_date(self.order.order_date)
            layout.addWidget(QLabel(f"Дата заказа: {date_text}"))
            layout.addStretch(1)
            return layout
        layout.addWidget(QLabel("Дата заказа:"))
        self.date_edit = QDateEdit()
        self.date_edit.setDisplayFormat("dd.MM.yyyy")
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(self._get_order_qdate())
        layout.addWidget(self.date_edit)
        save_button = QPushButton("Сохранить дату")
        save_button.clicked.connect(self.on_save_date_clicked)
        layout.addWidget(save_button)
        layout.addStretch(1)
        return layout

    def _get_order_qdate(self):
        qdate = QDate.fromString(self.order.order_date, "yyyy-MM-dd")
        if not qdate.isValid():
            return QDate.currentDate()
        return qdate

    def _create_buttons(self):
        layout = QHBoxLayout()
        back_button = QPushButton("Назад")
        back_button.setObjectName("secondaryButton")
        back_button.clicked.connect(self.reject)
        layout.addWidget(back_button)
        layout.addStretch(1)
        if self.user.is_admin:
            delete_button = QPushButton("Удалить позицию")
            delete_button.clicked.connect(self.on_delete_item_clicked)
            layout.addWidget(delete_button)
        return layout

    def reload_items(self):
        try:
            self.items = database.load_order_items(self.order.order_id)
        except (sqlite3.Error, OSError) as error:
            messages.show_error(
                self,
                "Ошибка загрузки данных",
                f"Не удалось прочитать состав заказа: {error}",
            )
            self.items = []
        self._fill_table()

    def _fill_table(self):
        self.table.setRowCount(len(self.items))
        total = Decimal("0")
        for row, item in enumerate(self.items):
            unit_price = Decimal(str(item.unit_price))
            line_total = unit_price * item.quantity
            total += line_total
            cells = [
                item.product_name,
                item.manufacturer,
                item.variant_name,
                str(item.quantity),
                pricing.format_price(unit_price),
                pricing.format_price(line_total),
            ]
            for column, text in enumerate(cells):
                self.table.setItem(row, column, QTableWidgetItem(text))
        self.total_label.setText(
            f"Итоговая сумма заказа: {pricing.format_price(total)}"
        )

    def on_save_date_clicked(self):
        new_date = self.date_edit.date().toPython()
        try:
            database.update_order_date(self.order.order_id, new_date)
        except database.OrderError as error:
            messages.show_warning(self, "Дата не изменена", str(error))
            return
        except (sqlite3.Error, OSError) as error:
            messages.show_error(
                self, "Ошибка базы данных", f"Не удалось сохранить дату: {error}"
            )
            return
        self.order.order_date = new_date.isoformat()
        self.changed = True
        messages.show_info(
            self,
            "Дата изменена",
            f"Дата заказа изменена на {new_date.strftime('%d.%m.%Y')}.",
        )

    def on_delete_item_clicked(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self.items):
            messages.show_warning(
                self,
                "Позиция не выбрана",
                "Выберите в таблице позицию, которую нужно удалить.",
            )
            return
        item = self.items[row]
        if len(self.items) == 1:
            self._delete_whole_order()
            return
        confirmed = messages.ask_confirmation(
            self,
            "Удаление позиции",
            f"Удалить из заказа «{item.product_name}» ({item.variant_name}), "
            f"{item.quantity} шт.? Количество вернётся на склад.",
            "Удалить",
            "Отмена",
        )
        if not confirmed:
            return
        try:
            database.delete_order_item(item.order_item_id)
        except database.OrderError as error:
            messages.show_warning(self, "Позиция не удалена", str(error))
            self.reload_items()
            return
        except (sqlite3.Error, OSError) as error:
            messages.show_error(
                self, "Ошибка базы данных", f"Не удалось удалить позицию: {error}"
            )
            return
        self.changed = True
        self.reload_items()

    def _delete_whole_order(self):
        # заказ без позиций не имеет смысла, поэтому удаляем его целиком
        confirmed = messages.ask_confirmation(
            self,
            "Удаление заказа",
            "Это последняя позиция заказа. Если её удалить, заказ будет "
            "удалён целиком, а товар вернётся на склад. Продолжить?",
            "Удалить заказ",
            "Отмена",
        )
        if not confirmed:
            return
        try:
            database.delete_order(self.order.order_id)
        except (database.OrderError, sqlite3.Error, OSError) as error:
            messages.show_error(
                self, "Заказ не удалён", f"Не удалось удалить заказ: {error}"
            )
            return
        self.changed = True
        messages.show_info(
            self, "Заказ удалён", f"Заказ №{self.order.order_id} удалён."
        )
        self.accept()
