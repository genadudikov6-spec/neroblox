# карта товара в каталоге
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QVBoxLayout

import config
from app import pricing, resources

PICTURE_WIDTH = 150
PICTURE_HEIGHT = 110


class ProductCard(QFrame):
    # каточка изображение описание цена

    clicked = Signal(int)

    def __init__(self, item, parent=None):
        super().__init__(parent)
        self.product_id = item.product_id
        self.setObjectName("productCard")
        self.setProperty("lowStock", pricing.is_low_stock(item.total_stock))
        self.setCursor(Qt.PointingHandCursor)
        self._build_layout(item)

    def _build_layout(self, item):
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(16)
        layout.addWidget(self._create_picture(item))
        layout.addLayout(self._create_info(item), stretch=1)
        layout.addWidget(self._create_price(item))

    def _create_picture(self, item):
        label = QLabel()
        label.setFixedSize(PICTURE_WIDTH, PICTURE_HEIGHT)
        label.setAlignment(Qt.AlignCenter)
        label.setPixmap(
            resources.load_product_picture(
                item.image_file, PICTURE_WIDTH, PICTURE_HEIGHT
            )
        )
        return label

    def _create_info(self, item):
        info = QVBoxLayout()
        info.setSpacing(3)
        title = QLabel(f"{item.manufacturer} │ {item.name}")
        title.setObjectName("cardTitle")
        stock_text = pricing.get_stock_label(item.total_stock)
        info.addWidget(title)
        info.addWidget(QLabel(f"Категория: {item.category}"))
        info.addWidget(QLabel(f"Количество: {stock_text}"))
        info.addWidget(QLabel(f"Материал: {item.material}"))
        return info

    def _create_price(self, item):
        final_price = pricing.calculate_final_price(
            item.base_price, item.was_ordered_last_month
        )
        final_text = pricing.format_price(final_price)
        label = QLabel()
        label.setObjectName("cardPrice")
        label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        label.setTextFormat(Qt.RichText)
        if item.was_ordered_last_month:
            label.setText(final_text)
            return label
        base_text = pricing.format_price(item.base_price)
        old_price = f'<span style="font-weight:normal; font-size:10pt"><s>{base_text}</s></span>'
        label.setText(f"{old_price}<br>{final_text}")
        return label

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.product_id)
        super().mousePressEvent(event)
