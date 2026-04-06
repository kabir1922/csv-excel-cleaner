"""
CSV / Excel Cleaner - Main Entry Point
Initializes the PyQt5 application and launches the main window.
"""

import sys
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QFont, QIcon
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("CSV / Excel Cleaner")
    app.setOrganizationName("DataTools")

    # Load stylesheet
    try:
        with open("ui/styles.css", "r") as f:
            app.setStyleSheet(f.read())
    except FileNotFoundError:
        pass  # Styles are optional

    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
