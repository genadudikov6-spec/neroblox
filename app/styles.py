# общий стиль
import config

STYLE_SHEET = f"""
* {{
    font-family: {config.FONT_FAMILY};
    font-size: 11pt;
}}
QWidget#mainWidget, QScrollArea, QWidget#cardsContainer, QDialog {{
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
QLabel#userLabel {{
    font-weight: bold;
}}
QLabel#sectionTitle {{
    color: {config.COLOR_ACCENT};
    font-weight: bold;
}}
QLabel#statusLabel {{
    color: {config.COLOR_ACCENT};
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
QPushButton {{
    background: {config.COLOR_ACCENT};
    color: {config.COLOR_MAIN_BACKGROUND};
    border: 1px solid {config.COLOR_ACCENT};
    border-radius: 4px;
    padding: 6px 16px;
    font-weight: bold;
}}
QPushButton:disabled {{
    background: {config.COLOR_ADDITIONAL_BACKGROUND};
    border: 1px solid {config.COLOR_ADDITIONAL_BACKGROUND};
    color: #7A7A7A;
}}
QPushButton#secondaryButton {{
    background: {config.COLOR_ADDITIONAL_BACKGROUND};
    color: {config.COLOR_ACCENT};
}}
QLineEdit, QComboBox, QSpinBox, QDateEdit {{
    background: {config.COLOR_MAIN_BACKGROUND};
    border: 1px solid {config.COLOR_ACCENT};
    border-radius: 4px;
    padding: 4px 6px;
}}
QTableWidget {{
    background: {config.COLOR_MAIN_BACKGROUND};
    border: 1px solid {config.COLOR_ACCENT};
    gridline-color: {config.COLOR_ADDITIONAL_BACKGROUND};
}}
QTableWidget::item:selected {{
    background: {config.COLOR_ADDITIONAL_BACKGROUND};
    color: #000000;
}}
QHeaderView::section {{
    background: {config.COLOR_ADDITIONAL_BACKGROUND};
    color: {config.COLOR_ACCENT};
    font-weight: bold;
    border: none;
    padding: 4px;
}}
"""
