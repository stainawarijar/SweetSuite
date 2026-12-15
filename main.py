print("Launching SweetSuite...", flush=True)

import ctypes
from datetime import datetime
import logging
import os
import sys

from PyQt6.QtGui import QPalette, QColor
from PyQt6.QtWidgets import QApplication, QStyleFactory
from PyQt6.QtCore import Qt, QTimer, qInstallMessageHandler

from sweet_suite.gui.main_window import MainWindow
from sweet_suite.gui.managers.update_check_manager import UpdateCheckManager


def suppress_qt_warnings(_mode, _context, message):
    """Suppress Qt platform warnings for RDP sessions."""
    if "qt.qpa" in message.lower() or "monitor interface" in message.lower():
        return
    

def setup_logging() -> None:
    """Setup logging."""
    logs_folder = os.path.join(os.getcwd(), "logs")
    os.makedirs(logs_folder, exist_ok=True)
    timestamp = datetime.now().strftime("%d-%m-%Y_%H%M")
    log_path = os.path.join(logs_folder, f"sweetsuite_{timestamp}.log")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(log_path),
            logging.StreamHandler(sys.stdout)
        ]
    )


def configure_webengine_logging() -> None:
    """Keep Chromium's recurring display diagnostics out of the console."""
    flags = os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "")
    # Respect explicit logging settings when debugging WebEngine.
    if "--log-level" not in flags:
        os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = (
            f"{flags} --log-level=3".strip()
        )


def apply_light_palette(app: QApplication) -> None:
    """Forces light-mode on the app window."""
    # Use the cross-platform Fusion style (do this before creating widgets).
    app.setStyle(QStyleFactory.create("Fusion"))
    # Build a light palette based on Qt's examples.
    p = QPalette()
    p.setColor(QPalette.ColorRole.Window, QColor(235, 235, 235))
    p.setColor(QPalette.ColorRole.WindowText, QColor(0, 0, 0))
    p.setColor(QPalette.ColorRole.Base, QColor(255, 255, 255))
    p.setColor(QPalette.ColorRole.AlternateBase, QColor(225, 225, 225))
    p.setColor(QPalette.ColorRole.ToolTipBase, QColor(255, 255, 220))
    p.setColor(QPalette.ColorRole.ToolTipText, QColor(0, 0, 0))
    p.setColor(QPalette.ColorRole.Text, QColor(0, 0, 0))
    p.setColor(QPalette.ColorRole.Button, QColor(210, 210, 210))
    p.setColor(QPalette.ColorRole.ButtonText, QColor(0, 0, 0))
    p.setColor(QPalette.ColorRole.BrightText, QColor(255, 0, 0))
    p.setColor(QPalette.ColorRole.Link, QColor(0, 120, 215))
    p.setColor(QPalette.ColorRole.Highlight, QColor(0, 120, 215))
    p.setColor(QPalette.ColorRole.HighlightedText, QColor(255, 255, 255))
    # Disabled color group – greyed-out text and inputs.
    p.setColor(
        QPalette.ColorGroup.Disabled, 
        QPalette.ColorRole.WindowText, QColor(160, 160, 160)
    )
    p.setColor(
        QPalette.ColorGroup.Disabled, 
        QPalette.ColorRole.Text, QColor(160, 160, 160)
    )
    p.setColor(
        QPalette.ColorGroup.Disabled, 
        QPalette.ColorRole.ButtonText, QColor(160, 160, 160)
    )
    p.setColor(
        QPalette.ColorGroup.Disabled, 
        QPalette.ColorRole.Base, QColor(240, 240, 240)
    )
    p.setColor(
        QPalette.ColorGroup.Disabled, 
        QPalette.ColorRole.Button, QColor(225, 225, 225)
    )
    app.setPalette(p)


def main():
    # Tell Windows to use this process's icon for the taskbar (not python.exe).
    if sys.platform == "win32":
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SweetSuite")
    # Install Qt message handler to suppress warnings.
    qInstallMessageHandler(suppress_qt_warnings)
    # Setup global logging.
    setup_logging()
    logging.info("SweetSuite application started\n")
    # Create instance of QApplication.
    configure_webengine_logging()
    QApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    app = QApplication(sys.argv)
    # Apply Fusion + light palette.
    apply_light_palette(app)
    # Create and show the main window.
    main_window = MainWindow()
    main_window.show()
    update_checker = UpdateCheckManager(main_window)
    app.aboutToQuit.connect(update_checker.stop)
    QTimer.singleShot(0, update_checker.start)
    # Start application's event loop, exit when loop ends.
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
