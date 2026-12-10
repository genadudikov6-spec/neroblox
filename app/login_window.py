# окно входа без пароля
import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

import config
from app import database, messages, resources
from app.main_window import MainWindow
from app.styles import STYLE_SHEET

LOGO_HEIGHT = 80


class LoginWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.main_window = None
        self.setObjectName("mainWidget")
        self.setWindowTitle(f"{config.APP_NAME} — Вход в систему")
        self.setWindowIcon(resources.load_app_icon())
        self.setStyleSheet(STYLE_SHEET)
        self.setFixedSize(440, 400)
        self._build_layout()

    def _build_layout(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(12)
        logo_pixmap = resources.load_logo(LOGO_HEIGHT)
        if logo_pixmap is not None:
            logo_label = QLabel()
            logo_label.setPixmap(logo_pixmap)
            logo_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(logo_label)
        title = QLabel("Вход в систему")
        title.setObjectName("headerTitle")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)
        layout.addStretch(1)
        layout.addWidget(QLabel("Логин:"))
        self.login_edit = QLineEdit()
        self.login_edit.setPlaceholderText("Введите логин")
        self.login_edit.returnPressed.connect(self.on_login_clicked)
        layout.addWidget(self.login_edit)
        login_button = QPushButton("Войти")
        login_button.clicked.connect(self.on_login_clicked)
        layout.addWidget(login_button)
        guest_button = QPushButton("Войти как гость")
        guest_button.setObjectName("secondaryButton")
        guest_button.clicked.connect(self.on_guest_clicked)
        layout.addWidget(guest_button)
        layout.addStretch(1)

    def on_login_clicked(self):
        login = self.login_edit.text().strip()
        if not login:
            messages.show_warning(
                self,
                "Логин не указан",
                "Введите логин в поле «Логин» и нажмите «Войти». "
                "Пароль вводить не нужно.",
            )
            return
        try:
            user = database.find_user_by_login(login)
        except (sqlite3.Error, OSError) as error:
            messages.show_error(
                self,
                "Ошибка базы данных",
                f"Не удалось проверить логин: {error}",
            )
            return
        if user is None:
            messages.show_error(
                self,
                "Ошибка входа",
                f"Пользователь с логином «{login}» не найден. "
                "Проверьте написание логина и раскладку клавиатуры, "
                "затем повторите попытку.",
            )
            return
        self.open_catalog(user)

    def on_guest_clicked(self):
        self.open_catalog(None)

    def open_catalog(self, user):
        self.main_window = MainWindow(user)
        self.main_window.logout_requested.connect(self.on_logout)
        self.main_window.show()
        self.hide()

    def on_logout(self):
        # сначала показываем вход, чтобы приложение не закрылось
        self.login_edit.clear()
        self.show()
        self.main_window.close()
