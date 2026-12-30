"""StudyMate AI entry point.

Run from the project root:
    python main.py
"""

import logging
import sys

from PySide6.QtWidgets import QApplication

from app.application import StudyMateApplication
from config.settings import APP_NAME


def configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def main() -> int:
    configure_logging()
    qt_app = QApplication(sys.argv)
    qt_app.setApplicationName(APP_NAME)

    controller = StudyMateApplication()
    # Unregister the hotkey however the event loop ends.
    qt_app.aboutToQuit.connect(controller.shutdown)
    controller.start()

    return qt_app.exec()


if __name__ == "__main__":
    sys.exit(main())
