# список заказа для менеджера и админа
import sqlite3
from decimal import Decimal

from PySide6.QtWidgets import (
    QAbstractItemView,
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
from app.new_order_dialog import NewOrderDialog
from app.order_details_dialog import OrderDetailsDialog

COLUMN_TITLES = ["№ заказа", "Дата заказа", "Клиент", "Сумма"]


class OrdersWindow(QDialog):
    def __init__(self, user, parent=None):
        super().__init__(parent)
        self.user = user
        self.orders = []
        self.setWindowTitle(f"{config.APP_NAME} — Заказы")
        self.resize(940, 560)
        self._build_layout()
        self.reload_orders()

    def _build_layout(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)
        title = QLabel("Список заказов")
        title.setObjectName("sectionTitle")
        root.addWidget(title)
        self.table = QTableWidget(0, len(COLUMN_TITLES))
        self.table.setHorizontalHeaderLabels(COLUMN_TITLES)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        for column in (0, 1, 3):
            header.setSectionResizeMode(column, QHeaderView.ResizeToContents)
        self.table.cellDoubleClicked.connect(self.on_cell_double_clicked)
        root.addWidget(self.table, stretch=1)
        root.addLayout(self._create_buttons())

    def _create_buttons(self):
        layout = QHBoxLayout()
        back_button = QPushButton("Назад")
        back_button.setObjectName("secondaryButton")
        back_button.clicked.connect(self.reject)
        details_button = QPushButton("Состав заказа")
        details_button.setObjectName("secondaryButton")
        details_button.clicked.connect(self.on_details_clicked)
        delete_button = QPushButton("Удалить заказ")
        delete_button.setObjectName("secondaryButton")
        delete_button.clicked.connect(self.on_delete_clicked)
        add_button = QPushButton("Добавить заказ")
        add_button.clicked.connect(self.on_add_clicked)
        layout.addWidget(back_button)
        layout.addStretch(1)
        layout.addWidget(details_button)
        layout.addWidget(delete_button)
        layout.addWidget(add_button)
        return layout

    def reload_orders(self):
        # обновление списка после добавления
        try:
            self.orders = database.load_orders()
        except (sqlite3.Error, OSError) as error:
            messages.show_error(
                self,
                "Ошибка загрузки заказов",
                f"Не удалось прочитать заказы из базы: {error}",
            )
            self.orders = []
        self.table.setRowCount(len(self.orders))
        for row, order in enumerate(self.orders):
            cells = [
                str(order.order_id),
                format_date(order.order_date),
                order.client_name,
                pricing.format_price(Decimal(str(order.total))),
            ]
            for column, text in enumerate(cells):
                self.table.setItem(row, column, QTableWidgetItem(text))

    def _get_selected_order(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self.orders):
            messages.show_warning(
                self,
                "Заказ не выбран",
                "Выберите заказ в списке и повторите действие.",
            )
            return None
        return self.orders[row]

    def on_cell_double_clicked(self, row, column):
        if 0 <= row < len(self.orders):
            self._open_details(self.orders[row])

    def on_details_clicked(self):
        order = self._get_selected_order()
        if order is not None:
            self._open_details(order)

    def _open_details(self, order):
        dialog = OrderDetailsDialog(order, self.user, self)
        dialog.exec()
        self.reload_orders()

    def on_add_clicked(self):
        dialog = NewOrderDialog(self)
        dialog.exec()
        self.reload_orders()

    def on_delete_clicked(self):
        order = self._get_selected_order()
        if order is None:
            return
        confirmed = messages.ask_confirmation(
            self,
            "Удаление заказа",
            f"Удалить заказ №{order.order_id} клиента {order.client_name}? "
            "Товары из заказа вернутся на склад. Действие нельзя отменить.",
            "Удалить",
            "Отмена",
        )
        if not confirmed:
            return
        try:
            database.delete_order(order.order_id)
        except database.OrderError as error:
            messages.show_warning(self, "Заказ не удалён", str(error))
        except (sqlite3.Error, OSError) as error:
            messages.show_error(
                self,
                "Ошибка базы данных",
                f"Не удалось удалить заказ: {error}",
            )
        self.reload_orders()
