# =============================================================================
# Xevo — Splash Screen
# Schermata nera all'avvio con logo Xevo (fade-in), testo "Loading Xevo..."
# e progress bar quadrata. Durata default 1500ms.
# =============================================================================
from PyQt6.QtCore import Qt, QTimer, QRect, QPropertyAnimation, QEasingCurve
from PyQt6.QtGui import QPainter, QColor, QFont, QPen
from PyQt6.QtWidgets import (QSplashScreen, QWidget, QVBoxLayout, QLabel,
                             QProgressBar, QGraphicsOpacityEffect, QApplication)


class XevoSplash(QWidget):
    """Splash screen custom (non usa QSplashScreen per più controllo)."""

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint
                            | Qt.WindowType.SplashScreen
                            | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, False)
        self.setFixedSize(420, 260)
        self._progress = 0
        self._on_finish = None

        # Centra sulla primary screen
        screen = QApplication.primaryScreen().availableGeometry()
        self.move(screen.center().x() - self.width() // 2,
                  screen.center().y() - self.height() // 2)

        # Effetto opacity per il fade-in
        self._opacity = QGraphicsOpacityEffect(self)
        self._opacity.setOpacity(0.0)
        self.setGraphicsEffect(self._opacity)

    # ------------------------------------------------------------------
    def paintEvent(self, event):
        p = QPainter(self)
        # Background nero puro
        p.fillRect(self.rect(), QColor("#000000"))

        # Bordo sottile accent
        pen = QPen(QColor("#00FF88"))
        pen.setWidth(1)
        p.setPen(pen)
        p.drawRect(0, 0, self.width() - 1, self.height() - 1)

        # Disegno della X centrale (geometrica)
        cx = self.width() // 2
        cy = 90
        half = 40
        bar = 8
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#FFFFFF"))
        # X composta da due rettangoli ruotati
        p.save()
        p.translate(cx, cy)
        p.rotate(45)
        p.drawRect(-bar // 2, -half, bar, half * 2)
        p.rotate(-90)
        p.drawRect(-bar // 2, -half, bar, half * 2)
        p.restore()

        # Scritta "XEVO" sotto la X
        p.setPen(QColor("#FFFFFF"))
        f = QFont("Inter", 14)
        f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, 6)
        f.setWeight(QFont.Weight.Light)
        p.setFont(f)
        p.drawText(QRect(0, 150, self.width(), 24),
                   Qt.AlignmentFlag.AlignCenter, "XEVO")

        # Testo "Loading Xevo..."
        p.setPen(QColor("#666666"))
        f2 = QFont("Inter", 9)
        p.setFont(f2)
        p.drawText(QRect(0, 188, self.width(), 16),
                   Qt.AlignmentFlag.AlignCenter, "Loading Xevo...")

        # Progress bar quadrata
        bar_x = 60
        bar_y = 215
        bar_w = self.width() - 120
        bar_h = 6
        p.setPen(QColor("#1E1E1E"))
        p.setBrush(QColor("#0F0F0F"))
        p.drawRect(bar_x, bar_y, bar_w, bar_h)
        fill = int(bar_w * (self._progress / 100.0))
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor("#00FF88"))
        p.drawRect(bar_x, bar_y, fill, bar_h)

    # ------------------------------------------------------------------
    def start(self, on_finish=None, duration_ms: int = 1500):
        """Avvia animazione fade-in + tick progress bar, poi richiama on_finish."""
        self._on_finish = on_finish

        # Animazione fade-in
        self._fade = QPropertyAnimation(self._opacity, b"opacity")
        self._fade.setDuration(450)
        self._fade.setStartValue(0.0)
        self._fade.setEndValue(1.0)
        self._fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._fade.start()

        # Tick progress bar
        self._tick = QTimer(self)
        steps = max(20, duration_ms // 50)
        self._step_delta = 100 / steps
        self._tick.timeout.connect(self._on_tick)
        self._tick.start(duration_ms // steps)

    def _on_tick(self):
        self._progress += self._step_delta
        if self._progress >= 100:
            self._progress = 100
            self._tick.stop()
            self.repaint()
            QTimer.singleShot(120, self._finish)
        else:
            self.repaint()

    def _finish(self):
        if self._on_finish:
            self._on_finish()
        else:
            self.close()

    def finish(self, window):
        """Chiude lo splash mostrando la finestra principale."""
        self.close()
