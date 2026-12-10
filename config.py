# настройки путей
from datetime import date
from pathlib import Path

PROJECT_DIR = Path(__file__).resolve().parent
DATABASE_FILE = PROJECT_DIR / "tropa.db"
DATABASE_SCRIPT = PROJECT_DIR / "database" / "db_trop.sql"
RESOURCES_DIR = PROJECT_DIR / "resources"
IMAGES_DIR = RESOURCES_DIR / "Images"
LOGO_FILE = RESOURCES_DIR / "logo.png"
ICON_FILE = RESOURCES_DIR / "app.ico"
PLACEHOLDER_FILE = RESOURCES_DIR / "net_picture.png"

APP_NAME = "Тропа"
MAIN_WINDOW_TITLE = "Тропа Каталог туристического снаряжения"

# дата от который осущ заказы
REFERENCE_DATE = date(2027, 6, 1)

DISCOUNT_PERCENT = 25
LOW_STOCK_HIGHLIGHT_LIMIT = 3
FEW_STOCK_LIMIT = 5

# цвета
COLOR_MAIN_BACKGROUND = "#FFFFFF"
COLOR_ADDITIONAL_BACKGROUND = "#E5F1EA"
COLOR_ACCENT = "#24684D"
COLOR_LOW_STOCK = "#FFC5AD"
FONT_FAMILY = "Arial"
