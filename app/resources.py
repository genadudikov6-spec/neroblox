# загрузка ресурсов лого картинка товары
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QIcon, QPixmap

import config


def load_app_icon():
    if not config.ICON_FILE.exists():
        return QIcon()
    return QIcon(str(config.ICON_FILE))


def load_logo(height):
    # лого масштабируется по высоте и сохраняет пропорции
    pixmap = QPixmap(str(config.LOGO_FILE))
    if pixmap.isNull():
        return None
    return pixmap.scaledToHeight(height, Qt.SmoothTransformation)


def _load_pixmap(path):
    if not path.is_file():
        return QPixmap()
    return QPixmap(str(path))


def load_product_picture(file_name, width, height):
    # изборажение товара или заглушка
    pixmap = QPixmap()
    if file_name:
        pixmap = _load_pixmap(config.IMAGES_DIR / file_name)
    if pixmap.isNull():
        pixmap = _load_pixmap(config.PLACEHOLDER_FILE)
    if pixmap.isNull():
        pixmap = QPixmap(width, height)
        pixmap.fill(QColor(config.COLOR_ADDITIONAL_BACKGROUND))
    return pixmap.scaled(
        width, height, Qt.KeepAspectRatio, Qt.SmoothTransformation
    )
