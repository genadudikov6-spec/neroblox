# главная форма каталога
import sqlite3

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

import config
from app import database, messages, pricing, resources
from app.cart import Cart
from app.cart_dialog import CartDialog
from app.orders_window import OrdersWindow
from app.product_card import ProductCard
from app.product_window import ProductWindow
from app.styles import STYLE_SHEET

LOGO_HEIGHT = 48

SORT_NONE = "none"
SORT_PRICE_ASC = "price_asc"
SORT_PRICE_DESC = "price_desc"


class MainWindow(QWidget):
    # user = None означает гостя
    logout_requested = Signal()

    def __init__(self, user=None):
        super().__init__()
        self.user = user
        self.cart = Cart()
        self.all_items = []
        self.search_edit = None
        self.category_combo = None
        self.sort_combo = None
        self.cart_button = None
        self.setObjectName("mainWidget")
        self.setWindowTitle(config.MAIN_WINDOW_TITLE)
        self.setWindowIcon(resources.load_app_icon())
        self.setStyleSheet(STYLE_SHEET)
        self.resize(1000, 720)
        self._build_layout()
        self._load_categories()
        self._connect_filter_signals()
        self.reload_catalog()

    def _build_layout(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._create_header())
        if self.user is not None:
            root.addWidget(self._create_toolbar())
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
        layout.addWidget(self._create_user_panel())
        return header

    def _create_user_panel(self):
        # фио пользователя в правом верхнем углу
        panel = QWidget()
        layout = QHBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        user_label = QLabel()
        user_label.setObjectName("userLabel")
        if self.user is None:
            user_label.setText("Гость")
            button_text = "Войти"
        else:
            user_label.setText(self.user.full_name)
            user_label.setToolTip(self.user.role_name)
            button_text = "Выйти"
        auth_button = QPushButton(button_text)
        auth_button.clicked.connect(self.on_auth_button_clicked)
        layout.addWidget(user_label)
        layout.addWidget(auth_button)
        return panel

    def _create_toolbar(self):
        toolbar = QWidget()
        layout = QHBoxLayout(toolbar)
        layout.setContentsMargins(16, 12, 16, 0)
        layout.setSpacing(10)
        self.search_edit = QLineEdit()
        self.search_edit.setPlaceholderText(
            "Поиск по наименованию и описанию"
        )
        self.search_edit.setClearButtonEnabled(True)
        self.category_combo = QComboBox()
        self.category_combo.addItem("Все категории", None)
        self.sort_combo = QComboBox()
        self.sort_combo.addItem("Без сортировки", SORT_NONE)
        self.sort_combo.addItem("Цена: по возрастанию", SORT_PRICE_ASC)
        self.sort_combo.addItem("Цена: по убыванию", SORT_PRICE_DESC)
        self.cart_button = QPushButton()
        self.cart_button.clicked.connect(self.on_cart_clicked)
        layout.addWidget(self.search_edit, stretch=1)
        layout.addWidget(self.category_combo)
        layout.addWidget(self.sort_combo)
        if self.user.can_manage_orders:
            orders_button = QPushButton("Заказы")
            orders_button.setObjectName("secondaryButton")
            orders_button.clicked.connect(self.on_orders_clicked)
            layout.addWidget(orders_button)
        layout.addWidget(self.cart_button)
        self.update_cart_button()
        return toolbar

    def _load_categories(self):
        if self.category_combo is None:
            return
        try:
            categories = database.load_categories()
        except (sqlite3.Error, OSError) as error:
            self._show_load_error(error)
            return
        for category in categories:
            self.category_combo.addItem(category, category)

    def _connect_filter_signals(self):
        # поиск фильтр сортировка без кнопок
        if self.user is None:
            return
        self.search_edit.textChanged.connect(self.show_items)
        self.category_combo.currentIndexChanged.connect(self.show_items)
        self.sort_combo.currentIndexChanged.connect(self.show_items)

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
        # заново читает каталог из базы и применяет текущие фильтры
        try:
            self.all_items = self._load_items()
        except (sqlite3.Error, OSError) as error:
            self.all_items = []
            self._clear_cards()
            self._show_load_error(error)
            return
        self.show_items()

    def _load_items(self):
        period_start, period_end = pricing.get_previous_month_range(
            config.REFERENCE_DATE
        )
        return database.load_catalog(period_start, period_end)

    def show_items(self, *_):
        self._clear_cards()
        items = self._get_filtered_items()
        if not items:
            self.cards_layout.addWidget(QLabel(self._get_empty_text()))
        for item in items:
            card = ProductCard(item)
            card.clicked.connect(self.on_product_clicked)
            self.cards_layout.addWidget(card)
        self.cards_layout.addStretch(1)

    def _get_empty_text(self):
        if not self.all_items:
            return "В каталоге пока нет товаров."
        return (
            "По вашему запросу ничего не найдено. "
            "Измените строку поиска или категорию."
        )

    def _get_filtered_items(self):
        items = list(self.all_items)
        if self.user is None:
            return items
        category = self.category_combo.currentData()
        if category is not None:
            items = [item for item in items if item.category == category]
        search_text = self.search_edit.text().strip().lower()
        if search_text:
            items = [
                item
                for item in items
                if search_text in item.name.lower()
                or search_text in item.description.lower()
            ]
        return self._sort_items(items)

    def _sort_items(self, items):
        sort_mode = self.sort_combo.currentData()
        if sort_mode == SORT_PRICE_ASC:
            return sorted(items, key=self._get_item_price)
        if sort_mode == SORT_PRICE_DESC:
            return sorted(items, key=self._get_item_price, reverse=True)
        return items

    def _get_item_price(self, item):
        # сортировка по цене которую видит юзер
        return pricing.calculate_final_price(
            item.base_price, item.was_ordered_last_month
        )

    def _clear_cards(self):
        while self.cards_layout.count():
            layout_item = self.cards_layout.takeAt(0)
            widget = layout_item.widget()
            if widget is not None:
                widget.deleteLater()

    def _show_load_error(self, error):
        messages.show_error(
            self,
            "Ошибка загрузки каталога",
            f"Не удалось прочитать данные из базы: {error}",
        )

    def update_cart_button(self):
        if self.cart_button is None:
            return
        self.cart_button.setText(f"Заказ ({len(self.cart.lines)})")

    def on_product_clicked(self, product_id):
        if self.user is None:
            messages.show_info(
                self,
                "Требуется вход",
                "Оформлять заказ могут только авторизованные пользователи. "
                "Нажмите «Войти» в правом верхнем углу и введите свой логин.",
            )
            return
        item = self._find_item(product_id)
        if item is None:
            return
        window = ProductWindow(item, self.cart, self)
        window.exec()
        self.update_cart_button()

    def _find_item(self, product_id):
        for item in self.all_items:
            if item.product_id == product_id:
                return item
        return None

    def on_cart_clicked(self):
        if self.cart.is_empty():
            messages.show_info(
                self,
                "Заказ пуст",
                "В заказе пока нет позиций. Выберите товар в каталоге, "
                "укажите исполнение и количество.",
            )
            return
        dialog = CartDialog(self.cart, self.user, self)
        dialog.exec()
        self.update_cart_button()
        if dialog.order_created:
            # остатки изменились, обновляем каталог
            self.reload_catalog()

    def on_orders_clicked(self):
        # список заказов только для менеджера и администратора
        window = OrdersWindow(self.user, self)
        window.exec()
        # обновление каталога
        self.reload_catalog()

    def on_auth_button_clicked(self):
        if self.user is not None and not self.cart.is_empty():
            confirmed = messages.ask_confirmation(
                self,
                "Выход из системы",
                "В заказе есть неподтверждённые позиции. "
                "При выходе они будут потеряны. Выйти из системы?",
                "Выйти",
                "Остаться",
            )
            if not confirmed:
                return
        self.logout_requested.emit()
