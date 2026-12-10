"""окна сообщений: заголовок и пиктограмма зависят от типа"""
from PySide6.QtWidgets import QMessageBox


def show_error(parent, title, text):
    QMessageBox.critical(parent, title, text)


def show_warning(parent, title, text):
    QMessageBox.warning(parent, title, text)


def show_info(parent, title, text):
    QMessageBox.information(parent, title, text)


def ask_confirmation(parent, title, text, yes_text="Да", no_text="Нет"):
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Question)
    box.setWindowTitle(title)
    box.setText(text)
    yes_button = box.addButton(yes_text, QMessageBox.YesRole)
    box.addButton(no_text, QMessageBox.NoRole)
    box.exec()
    return box.clickedButton() is yes_button
