# =============================================================================
# Xevo Code Editor — Entry Point
# Avvia l'applicazione principale Xevo (PyQt6).
# =============================================================================
import sys
import os

# Garantiamo che la cartella di Xevo sia nel PYTHONPATH (utile per PyInstaller)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFontDatabase

from ui.main_window import XevoMainWindow
from ui.splash import XevoSplash


def main():
    """Funzione principale: crea l'app, mostra lo splash, apre la finestra."""
    app = QApplication(sys.argv)
    app.setApplicationName("Xevo")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("Xevo")

    # Splash screen iniziale (1.5s con fade-in)
    splash = XevoSplash()
    splash.show()
    app.processEvents()

    # Finestra principale (creata in background mentre lo splash è visibile)
    window = XevoMainWindow()

    # Quando lo splash termina, mostriamo la finestra principale
    def _show_main():
        window.show()
        splash.finish(window)

    splash.start(on_finish=_show_main, duration_ms=1500)

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
