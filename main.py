
import sys

from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication

import config
from app import resources
from app.main_window import MainWindow


def main():
    application = QApplication(sys.argv)
    application.setApplicationName(config.APP_NAME)
    application.setFont(QFont(config.FONT_FAMILY, 11))
    application.setWindowIcon(resources.load_app_icon())
    window = MainWindow()
    window.show()
    sys.exit(application.exec())


if __name__ == "__main__":
    main()
