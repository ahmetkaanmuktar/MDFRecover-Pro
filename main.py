"""
MDFRecover Pro - Ana Giriş Noktası
SQL Server MDF/LDF dosyalarını kurtarma ve Excel/CSV/PDF export uygulaması.

Kullanım:
    python main.py

Gereksinimler:
    pip install -r requirements.txt

Yazar: MDFRecover Pro
Sürüm: 1.0.0
"""

import sys
import os
import ctypes

# Windows DPI farkındalığı
if sys.platform == "win32":
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass

from PyQt5.QtWidgets import QApplication, QSplashScreen, QMessageBox
from PyQt5.QtGui import QPixmap, QFont, QColor, QPainter
from PyQt5.QtCore import Qt, QTimer

from ui.styles import DARK_THEME
from ui.main_window import MainWindow


def check_admin():
    """Yönetici hakları kontrolü."""
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def create_splash_pixmap() -> QPixmap:
    """Splash: #0f172a bg, white title, blue accent."""
    pixmap = QPixmap(480, 280)
    pixmap.fill(QColor("#0f172a"))

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QColor("#334155"))
    painter.drawRect(0, 0, 479, 279)

    # Title
    font_title = QFont("Segoe UI", 28, QFont.Bold)
    painter.setFont(font_title)
    painter.setPen(QColor("#ffffff"))
    painter.drawText(pixmap.rect().adjusted(0, 50, 0, -80), Qt.AlignHCenter, "MDFRecover Pro")

    # Subtitle
    font_sub = QFont("Segoe UI", 11)
    painter.setFont(font_sub)
    painter.setPen(QColor("#cbd5e1"))
    painter.drawText(
        pixmap.rect().adjusted(0, 110, 0, -60), Qt.AlignHCenter,
        "MDF Kurtarma ve Export Araci"
    )

    # Loading
    font_load = QFont("Segoe UI", 10)
    painter.setFont(font_load)
    painter.setPen(QColor("#3b82f6"))
    painter.drawText(
        pixmap.rect().adjusted(0, 0, 0, -30), Qt.AlignHCenter | Qt.AlignBottom,
        "Yukleniyor..."
    )

    # Version
    font_ver = QFont("Segoe UI", 9)
    painter.setFont(font_ver)
    painter.setPen(QColor("#64748b"))
    painter.drawText(
        pixmap.rect().adjusted(0, 0, -15, -10), Qt.AlignRight | Qt.AlignBottom,
        "v1.0.0"
    )
    painter.end()
    return pixmap


def main():
    """Uygulamayı başlat."""
    # Qt uygulaması
    app = QApplication(sys.argv)
    app.setApplicationName("MDFRecover Pro")
    app.setApplicationVersion("1.0.0")
    app.setOrganizationName("MDFRecover")

    # Varsayılan font
    default_font = QFont("Segoe UI", 10)
    app.setFont(default_font)

    # Dark tema uygula
    app.setStyleSheet(DARK_THEME)

    # Splash screen
    splash_pixmap = create_splash_pixmap()
    splash = QSplashScreen(splash_pixmap, Qt.WindowStaysOnTopHint)
    splash.show()
    app.processEvents()

    # Ana pencereyi oluştur
    window = MainWindow()

    # Yönetici kontrolü uyarısı
    if not check_admin():
        window._on_log(
            "[WARN] Program yönetici hakları olmadan çalışıyor. "
            "MDF dosyalarına erişimde sorun yaşanırsa, programı "
            "sağ tıklayıp 'Yönetici olarak çalıştır' seçeneği ile açın."
        )

    # Splash'ı kapat ve pencereyi göster
    def show_main():
        splash.finish(window)
        window.show()
        window._on_log("[INFO] MDFRecover Pro başlatıldı. Hoş geldiniz!")
        window._on_log("[INFO] Başlamak için bir MDF dosyası seçin ve 'SQL Server Tara' butonuna tıklayın.")

    QTimer.singleShot(1500, show_main)

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
