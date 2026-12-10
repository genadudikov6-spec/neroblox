# добавление заказа менеджера и админа
import sqlite3

from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)

import config
from app import database, messages, pricing
from app.cart import Cart
from app.cart_dialog import CartDialog
from app.product_window import ProductWindow

COLUMN_TITLES = ["Производитель", "Наименование", "Категория", "Цена"]


class NewOrderDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.cart = Cart()
        self.clients = []
        self.items = []
        self.shown_items = []
        self.order_created = False
        self.setWindowTitle(f"{config.APP_NAME} — Новый заказ")
        self.resize(940, 620)
        self._load_data()
        self._build_layout()
        self.fill_table()
        self.search_edit.textChanged.connect(self.fill_table)

    def _load_data(self):
        try:
            self.clients = database.load_clients()
            period_start, period_end = pricing.get_previous_month_range(
                config.REFERENCE_DATE
            )
            self.items = database.load_catalog(period_start, period_end)
        except (sqlite3.Error, OSError) as error:
            messages.show_error(
                self.parent(),
                "Ошибка загрузки данных",
                f"Не удалось прочитать данные из базы: {error}",
            )

    def _build_layout(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)
        root.addLayout(self._create_client_row())
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText("Поиск товара по наименованию")
        self.search_edit.setClearButtonEnabled(True)
        root.addWidget(self.search_edit)
        self.table = QTableWidget(0, len(COLUMN_TITLES))
        self.table.setHorizontalHeaderLabels(COLUMN_TITLES)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.verticalHeader().setVisible(False)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(1, QHeaderView.Stretch)
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.cellDoubleClicked.connect(self.on_cell_double_clicked)
        root.addWidget(self.table, stretch=1)
        root.addLayout(self._create_buttons())

    def _create_client_row(self):
        layout = QHBoxLayout()
        layout.setSpacing(10)
        layout.addWidget(QLabel("Клиент:"))
        self.client_combo = QComboBox()
        for index, client in enumerate(self.clients):
            self.client_combo.addItem(client.full_name, index)
        if not self.clients:
            self.client_combo.addItem("Нет клиентов")
            self.client_combo.setEnabled(False)
        layout.addWidget(self.client_combo, stretch=1)
        date_text = config.REFERENCE_DATE.strftime("%d.%m.%Y")
        layout.addWidget(QLabel(f"Дата заказа: {date_text}"))
        return layout

    def _create_buttons(self):
        layout = QHBoxLayout()
        back_button = QPushButton("Назад")
        back_button.setObjectName("secondaryButton")
        back_button.clicked.connect(self.reject)
        select_button = QPushButton("Выбрать товар")
        select_button.setObjectName("secondaryButton")
        select_button.clicked.connect(self.on_select_clicked)
        self.cart_button = QPushButton()
        self.cart_button.clicked.connect(self.on_cart_clicked)
        layout.addWidget(back_button)
        layout.addStretch(1)
        layout.addWidget(select_button)
        layout.addWidget(self.cart_button)
        if not self.clients:
            select_button.setEnabled(False)
            self.cart_button.setEnabled(False)
        self.update_cart_button()
        return layout

    def fill_table(self, *_):
        search_text = self.search_edit.text().strip().lower()
        self.shown_items = [
            item for item in self.items if search_text in item.name.lower()
        ]
        self.table.setRowCount(len(self.shown_items))
        for row, item in enumerate(self.shown_items):
            price = pricing.calculate_final_price(
                item.base_price, item.was_ordered_last_month
            )
            cells = [
                item.manufacturer,
                item.name,
                item.category,
                pricing.format_price(price),
            ]
            for column, text in enumerate(cells):
                self.table.setItem(row, column, QTableWidgetItem(text))

    def update_cart_button(self):
        self.cart_button.setText(f"Заказ ({len(self.cart.lines)})")

    def on_cell_double_clicked(self, row, column):
        self._open_product(row)

    def on_select_clicked(self):
        row = self.table.currentRow()
        if row < 0 or row >= len(self.shown_items):
            messages.show_warning(
                self,
                "Товар не выбран",
                "Выберите товар в списке (или дважды щёлкните по нему), "
                "затем нажмите «Выбрать товар».",
            )
            return
        self._open_product(row)

    def _open_product(self, row):
        if row < 0 or row >= len(self.shown_items):
            return
        window = ProductWindow(self.shown_items[row], self.cart, self)
        window.exec()
        self.update_cart_button()

    def on_cart_clicked(self):
        if self.cart.is_empty():
            messages.show_info(
                self,
                "Заказ пуст",
                "Сначала выберите товар из списка, укажите исполнение "
                "и количество.",
            )
            return
        client = self.clients[self.client_combo.currentData()]
        dialog = CartDialog(self.cart, client, self)
        dialog.exec()
        self.update_cart_button()
        if dialog.order_created:
            self.order_created = True
            self.accept()

    def reject(self):
        if not self.cart.is_empty():
            confirmed = messages.ask_confirmation(
                self,
                "Закрытие формы",
                "В заказе есть неоформленные позиции. "
                "Если закрыть форму, они будут потеряны. Закрыть?",
                "Закрыть",
                "Остаться",
            )
            if not confirmed:
                return
        super().reject()
