"""
MDFRecover Pro - Ana Pencere
Layout: Drop %10 | SQL %10 | Tablolar %50 | Export %12 | Log %13 (collapsible)
"""

import os
import threading
from typing import Optional, List

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QTextEdit, QProgressBar,
    QGroupBox, QCheckBox, QTableWidget, QTableWidgetItem,
    QFileDialog, QMessageBox, QHeaderView,
    QAbstractItemView, QFrame, QApplication, QShortcut,
    QSizePolicy, QScrollArea
)
from PyQt5.QtCore import Qt, pyqtSignal, QObject, QPropertyAnimation, QEasingCurve
from PyQt5.QtGui import QDragEnterEvent, QDropEvent, QKeySequence, QColor

from ui.styles import get_log_html
from core.sql_manager import SQLServerManager
from core.exporter import DataExporter


# ================================================================== #
#  Signals
# ================================================================== #
class WorkerSignals(QObject):
    log_message = pyqtSignal(str)
    progress_update = pyqtSignal(int)
    tables_loaded = pyqtSignal(list)
    export_finished = pyqtSignal(str)
    error = pyqtSignal(str)
    sql_server_detected = pyqtSignal(str)
    attach_success = pyqtSignal()
    operation_finished = pyqtSignal()


# ================================================================== #
#  Compact MDF Drop Zone (max 110px, min 90px)
# ================================================================== #
class MDFDropZone(QFrame):
    file_dropped = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("mdfDropFrame")
        self.setAcceptDrops(True)
        self.setFixedHeight(52)
        self.setCursor(Qt.PointingHandCursor)

        row = QHBoxLayout(self)
        row.setContentsMargins(14, 6, 14, 6)
        row.setSpacing(12)

        # Left: small drop icon area
        self.drop_zone_icon = QLabel("\U0001F4C2")
        self.drop_zone_icon.setObjectName("mdfDropIcon")
        self.drop_zone_icon.setFixedSize(36, 36)
        self.drop_zone_icon.setAlignment(Qt.AlignCenter)
        row.addWidget(self.drop_zone_icon)

        # Vertical separator
        sep = QFrame()
        sep.setFrameShape(QFrame.VLine)
        sep.setStyleSheet("color: #334155;")
        sep.setFixedHeight(30)
        row.addWidget(sep)

        # Center: single-line file info
        self.text_label = QLabel("MDF dosyasini surukleyin veya tiklayin")
        self.text_label.setObjectName("mdfDropLabel")
        row.addWidget(self.text_label, 1)

        # File details (hidden initially, replaces text_label)
        self.file_info = QLabel("")
        self.file_info.setObjectName("mdfFileSelected")
        self.file_info.hide()
        row.addWidget(self.file_info, 1)

        self.file_size = QLabel("")
        self.file_size.setObjectName("mdfDropSub")
        self.file_size.hide()
        row.addWidget(self.file_size)

        self.file_status = QLabel("")
        self.file_status.setObjectName("mdfFileStatus")
        self.file_status.hide()
        row.addWidget(self.file_status)

        # Right: browse button
        self.btn_browse = QPushButton("Gozat")
        self.btn_browse.setObjectName("btnBrowseMdf")
        self.btn_browse.setFixedSize(72, 30)
        row.addWidget(self.btn_browse)

    def set_file_display(self, filename: str, filepath: str = ""):
        if filename:
            self.text_label.hide()
            self.drop_zone_icon.setText("\u2705")
            self.file_info.setText(f"Secilen: {filename}")
            self.file_info.show()
            if filepath and os.path.exists(filepath):
                size_mb = os.path.getsize(filepath) / (1024 * 1024)
                self.file_size.setText(f"Boyut: {size_mb:.0f} MB")
            else:
                self.file_size.setText("")
            self.file_size.show()
            self.file_status.setText("\u2022 Hazir")
            self.file_status.show()
        else:
            self.text_label.show()
            self.drop_zone_icon.setText("\U0001F4C2")
            self.file_info.hide()
            self.file_size.hide()
            self.file_status.hide()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            w = self.parent()
            while w and not isinstance(w, QMainWindow):
                w = w.parent()
            if hasattr(w, '_browse_mdf'):
                w._browse_mdf()

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            for url in event.mimeData().urls():
                if url.toLocalFile().lower().endswith(".mdf"):
                    event.acceptProposedAction()
                    self.setStyleSheet(
                        "QFrame#mdfDropFrame { border-color: #3b82f6; "
                        "background-color: rgba(59,130,246,0.08); }")
                    return
        event.ignore()

    def dragLeaveEvent(self, event):
        self.setStyleSheet("")

    def dropEvent(self, event: QDropEvent):
        self.setStyleSheet("")
        for url in event.mimeData().urls():
            fp = url.toLocalFile()
            if fp.lower().endswith(".mdf"):
                self.file_dropped.emit(fp)
                return


# ================================================================== #
#  Main Window
# ================================================================== #
class MainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.sql_manager = SQLServerManager()
        self.sql_manager.set_log_callback(self._on_log)
        self.signals = WorkerSignals()
        self._connect_signals()
        self.tables_data: List[dict] = []
        self.output_dir: Optional[str] = None
        self._mdf_path: str = ""
        self._log_expanded = True

        self._init_ui()
        self._setup_shortcuts()
        self._update_button_states()

    def _connect_signals(self):
        self.signals.log_message.connect(self._append_log)
        self.signals.progress_update.connect(self._update_progress)
        self.signals.tables_loaded.connect(self._on_tables_loaded)
        self.signals.export_finished.connect(self._on_export_finished)
        self.signals.error.connect(self._on_error)
        self.signals.sql_server_detected.connect(self._on_sql_detected)
        self.signals.attach_success.connect(self._on_attach_success)
        self.signals.operation_finished.connect(self._on_operation_finished)

    def _setup_shortcuts(self):
        QShortcut(QKeySequence("Ctrl+S"), self, self._start_export)
        QShortcut(QKeySequence("F5"), self, self._detect_sql_server)
        QShortcut(QKeySequence("Ctrl+O"), self, self._browse_mdf)

    # ================================================================ #
    #  UI Build (no QSplitter - pure stretch factors)
    # ================================================================ #
    def _init_ui(self):
        self.setWindowTitle("MDFRecover Pro")
        self.setMinimumSize(1000, 720)
        self.resize(1160, 860)

        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setSpacing(10)
        root.setContentsMargins(20, 16, 20, 12)

        # Header (fixed)
        self._build_header(root)

        # Scroll area for main content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setObjectName("mainScroll")

        content = QWidget()
        self.content_layout = QVBoxLayout(content)
        self.content_layout.setSpacing(10)
        self.content_layout.setContentsMargins(0, 0, 4, 0)

        # 1) MDF Drop (~10%)
        self._build_drop_zone(self.content_layout)
        # 2) SQL (~10%)
        self._build_sql_section(self.content_layout)
        # 3) Tablolar (~50%) - gets stretch
        self._build_table_section(self.content_layout)
        # 4) Export (~12%)
        self._build_export_section(self.content_layout)
        # 5) Log (~13%) - collapsible
        self._build_log_section(self.content_layout)

        scroll.setWidget(content)
        root.addWidget(scroll, 1)

        # Footer (fixed)
        self._build_footer(root)

    # ---- Header ----
    def _build_header(self, layout):
        row = QHBoxLayout()
        col = QVBoxLayout()
        col.setSpacing(2)
        title = QLabel("MDFRecover Pro")
        title.setObjectName("titleLabel")
        col.addWidget(title)
        sub = QLabel("SQL Server MDF \u2022 Excel, CSV, PDF Export")
        sub.setObjectName("subtitleLabel")
        col.addWidget(sub)
        row.addLayout(col)
        row.addStretch()
        ver = QLabel("v1.0.0")
        ver.setStyleSheet("color: #64748b; font-size: 11px;")
        row.addWidget(ver, alignment=Qt.AlignBottom)
        layout.addLayout(row)
        sep = QFrame()
        sep.setObjectName("separatorLine")
        sep.setFrameShape(QFrame.HLine)
        layout.addWidget(sep)

    # ---- Drop Zone (compact) ----
    def _build_drop_zone(self, layout):
        self.mdf_drop = MDFDropZone()
        self.mdf_drop.file_dropped.connect(self._on_mdf_dropped)
        self.mdf_drop.btn_browse.clicked.connect(self._browse_mdf)
        layout.addWidget(self.mdf_drop)

    # ---- SQL (compact) ----
    def _build_sql_section(self, layout):
        group = QGroupBox("SQL Baglantisi")
        group.setMaximumHeight(110)
        h = QHBoxLayout(group)
        h.setSpacing(16)
        h.setContentsMargins(16, 16, 16, 12)

        status_col = QVBoxLayout()
        status_col.setSpacing(3)
        ind_row = QHBoxLayout()
        ind_row.setSpacing(6)
        self.conn_dot = QLabel("\u25CF")
        self.conn_dot.setObjectName("connIndicator")
        self.conn_dot.setStyleSheet("color: #ef4444; font-size: 14px;")
        self.conn_dot.setFixedWidth(18)
        ind_row.addWidget(self.conn_dot)
        self.sql_status_label = QLabel("SQL Server: Tespit edilmedi")
        self.sql_status_label.setStyleSheet("color: #f8fafc; font-size: 13px; font-weight: 600;")
        ind_row.addWidget(self.sql_status_label)
        ind_row.addStretch()
        status_col.addLayout(ind_row)
        self.driver_label = QLabel("ODBC Surucu: -")
        self.driver_label.setStyleSheet("color: #cbd5e1; font-size: 11px;")
        status_col.addWidget(self.driver_label)
        h.addLayout(status_col, 1)

        btn_col = QHBoxLayout()
        btn_col.setSpacing(6)
        self.btn_detect = QPushButton("Tara")
        self.btn_detect.setObjectName("btnDetect")
        self.btn_detect.setFixedSize(82, 34)
        self.btn_detect.setToolTip("SQL Server tespit et (F5)")
        self.btn_detect.clicked.connect(self._detect_sql_server)
        btn_col.addWidget(self.btn_detect)
        self.btn_attach = QPushButton("Bagla")
        self.btn_attach.setObjectName("btnAttach")
        self.btn_attach.setFixedSize(82, 34)
        self.btn_attach.setToolTip("MDF dosyasini bagla")
        self.btn_attach.clicked.connect(self._attach_database)
        btn_col.addWidget(self.btn_attach)
        self.btn_detach = QPushButton("Ayir")
        self.btn_detach.setObjectName("btnDetach")
        self.btn_detach.setFixedSize(82, 34)
        self.btn_detach.setToolTip("Veritabanini ayir")
        self.btn_detach.clicked.connect(self._detach_database)
        btn_col.addWidget(self.btn_detach)
        h.addLayout(btn_col)
        layout.addWidget(group)

    # ---- Table Section (BIGGEST AREA) ----
    def _build_table_section(self, layout):
        group = QGroupBox("Tablolar")
        group.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        group.setMinimumHeight(280)
        v = QVBoxLayout(group)
        v.setSpacing(8)
        v.setContentsMargins(16, 20, 16, 12)

        # Toolbar row
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        # Search
        self.table_search = QLineEdit()
        self.table_search.setPlaceholderText("\U0001F50D Tablo ara...")
        self.table_search.setObjectName("tableSearch")
        self.table_search.setFixedHeight(30)
        self.table_search.setMaximumWidth(220)
        self.table_search.textChanged.connect(self._filter_tables)
        toolbar.addWidget(self.table_search)

        toolbar.addSpacing(8)

        self.btn_select_all = QPushButton("Tumunu Sec")
        self.btn_select_all.setFixedSize(100, 30)
        self.btn_select_all.clicked.connect(self._select_all_tables)
        toolbar.addWidget(self.btn_select_all)
        self.btn_deselect_all = QPushButton("Secimi Kaldir")
        self.btn_deselect_all.setFixedSize(100, 30)
        self.btn_deselect_all.clicked.connect(self._deselect_all_tables)
        toolbar.addWidget(self.btn_deselect_all)

        toolbar.addSpacing(8)

        self.chk_nonempty = QCheckBox("Sadece Dolu")
        self.chk_nonempty.setToolTip("Sadece satir sayisi > 0 olan tablolari goster")
        self.chk_nonempty.stateChanged.connect(self._filter_tables)
        toolbar.addWidget(self.chk_nonempty)

        toolbar.addStretch()

        # Badge
        self.table_count_label = QLabel("0 tablo")
        self.table_count_label.setObjectName("tableBadge")
        toolbar.addWidget(self.table_count_label)
        v.addLayout(toolbar)

        # Data Grid
        self.table_widget = QTableWidget()
        self.table_widget.setColumnCount(4)
        self.table_widget.setHorizontalHeaderLabels(["Sec", "Sema", "Tablo Adi", "Satir Sayisi"])
        hdr = self.table_widget.horizontalHeader()
        hdr.setStretchLastSection(True)
        hdr.setSectionResizeMode(0, QHeaderView.Fixed)
        hdr.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        hdr.setSectionResizeMode(2, QHeaderView.Stretch)
        hdr.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        hdr.setDefaultSectionSize(30)
        self.table_widget.setColumnWidth(0, 50)
        self.table_widget.setAlternatingRowColors(True)
        self.table_widget.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table_widget.verticalHeader().setVisible(False)
        self.table_widget.verticalHeader().setDefaultSectionSize(30)
        self.table_widget.setMinimumHeight(220)
        self.table_widget.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        v.addWidget(self.table_widget, 1)
        layout.addWidget(group, 1)  # stretch = 1 -> takes all remaining space

    # ---- Export ----
    def _build_export_section(self, layout):
        group = QGroupBox("Export")
        group.setMaximumHeight(100)
        row = QHBoxLayout(group)
        row.setSpacing(14)
        row.setContentsMargins(16, 16, 16, 12)

        lbl = QLabel("Format:")
        lbl.setObjectName("sectionLabel")
        row.addWidget(lbl)
        self.chk_csv = QCheckBox("CSV")
        self.chk_csv.setChecked(True)
        row.addWidget(self.chk_csv)
        self.chk_excel = QCheckBox("Excel")
        self.chk_excel.setChecked(True)
        row.addWidget(self.chk_excel)
        self.chk_pdf = QCheckBox("PDF")
        row.addWidget(self.chk_pdf)
        self.chk_zip = QCheckBox("ZIP")
        self.chk_zip.setChecked(True)
        row.addWidget(self.chk_zip)

        row.addSpacing(12)

        lbl2 = QLabel("Cikti:")
        lbl2.setObjectName("sectionLabel")
        row.addWidget(lbl2)
        self.output_input = QLineEdit()
        self.output_input.setPlaceholderText("Klasor secin...")
        self.output_input.setReadOnly(True)
        self.output_input.setMinimumWidth(160)
        row.addWidget(self.output_input, 1)
        btn_out = QPushButton("Sec...")
        btn_out.setFixedSize(70, 32)
        btn_out.clicked.connect(self._browse_output_dir)
        row.addWidget(btn_out)

        row.addSpacing(8)

        self.btn_export = QPushButton("Export Et")
        self.btn_export.setObjectName("btnExport")
        self.btn_export.setFixedSize(110, 34)
        self.btn_export.setToolTip("Ctrl+S")
        self.btn_export.clicked.connect(self._start_export)
        row.addWidget(self.btn_export)
        self.btn_open_folder = QPushButton("Klasoru Ac")
        self.btn_open_folder.setObjectName("btnOpenFolder")
        self.btn_open_folder.setFixedSize(90, 34)
        self.btn_open_folder.setEnabled(False)
        self.btn_open_folder.clicked.connect(self._open_output_folder)
        row.addWidget(self.btn_open_folder)
        layout.addWidget(group)

    # ---- Log (collapsible) ----
    def _build_log_section(self, layout):
        self.log_group = QGroupBox()
        self.log_group.setObjectName("logGroup")
        v = QVBoxLayout(self.log_group)
        v.setSpacing(6)
        v.setContentsMargins(16, 12, 16, 10)

        hdr = QHBoxLayout()
        self.btn_toggle_log = QPushButton("\u25BC Islem Gunlugu")
        self.btn_toggle_log.setObjectName("btnToggleLog")
        self.btn_toggle_log.setFlat(True)
        self.btn_toggle_log.setCursor(Qt.PointingHandCursor)
        self.btn_toggle_log.clicked.connect(self._toggle_log)
        hdr.addWidget(self.btn_toggle_log)
        hdr.addStretch()
        self.btn_clear_log = QPushButton("Temizle")
        self.btn_clear_log.setObjectName("btnClearLog")
        self.btn_clear_log.setFixedSize(70, 24)
        hdr.addWidget(self.btn_clear_log)
        v.addLayout(hdr)

        self.log_area = QTextEdit()
        self.log_area.setObjectName("logArea")
        self.log_area.setReadOnly(True)
        self.log_area.setMaximumHeight(160)
        self.log_area.setMinimumHeight(80)
        self.btn_clear_log.clicked.connect(self.log_area.clear)
        v.addWidget(self.log_area)
        layout.addWidget(self.log_group)

    def _toggle_log(self):
        self._log_expanded = not self._log_expanded
        if self._log_expanded:
            self.log_area.show()
            self.btn_toggle_log.setText("\u25BC Islem Gunlugu")
            self.btn_clear_log.show()
        else:
            self.log_area.hide()
            self.btn_toggle_log.setText("\u25B6 Islem Gunlugu")
            self.btn_clear_log.hide()

    # ---- Footer ----
    def _build_footer(self, layout):
        row = QHBoxLayout()
        row.setSpacing(10)
        self.progress_bar = QProgressBar()
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%p%")
        self.progress_bar.setFixedHeight(20)
        row.addWidget(self.progress_bar, 1)
        self.status_label = QLabel("Hazir")
        self.status_label.setFixedWidth(180)
        self.status_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        self.status_label.setStyleSheet("color: #cbd5e1; font-size: 11px;")
        row.addWidget(self.status_label)
        layout.addLayout(row)

    # ================================================================ #
    #  File Selection
    # ================================================================ #
    def _browse_mdf(self):
        fp, _ = QFileDialog.getOpenFileName(
            self, "MDF Dosyasi Secin", "", "MDF (*.mdf);;Tum (*.*)")
        if fp:
            self._set_mdf_path(fp)

    def _set_mdf_path(self, filepath: str):
        filepath = os.path.normpath(filepath)
        self._mdf_path = filepath
        self.mdf_drop.set_file_display(os.path.basename(filepath), filepath)
        self._on_log(f"[INFO] MDF secildi: {filepath}")
        if not self.output_input.text():
            out = os.path.join(os.path.dirname(filepath), "MDFRecover_Export")
            self.output_input.setText(out)
            self.output_dir = out
        self._update_button_states()

    def _on_mdf_dropped(self, fp: str):
        self._set_mdf_path(fp)

    def _browse_output_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Cikti Klasoru")
        if d:
            self.output_input.setText(d)
            self.output_dir = d

    # ================================================================ #
    #  SQL Server
    # ================================================================ #
    def _detect_sql_server(self):
        self._set_busy(True, "SQL Server araniyor...")
        self._on_log("[INFO] SQL Server tespit ediliyor...")

        def worker():
            try:
                drv = self.sql_manager.detect_odbc_driver()
                if not drv:
                    self.signals.error.emit("ODBC surucusu bulunamadi!")
                    self.signals.operation_finished.emit()
                    return
                inst = self.sql_manager.detect_sql_server()
                if inst:
                    self.signals.sql_server_detected.emit(inst)
                else:
                    self.signals.error.emit("SQL Server instance bulunamadi!")
            except Exception as e:
                self.signals.error.emit(str(e))
            finally:
                self.signals.operation_finished.emit()

        threading.Thread(target=worker, daemon=True).start()

    def _on_sql_detected(self, inst: str):
        self.conn_dot.setStyleSheet("color: #10b981; font-size: 14px;")
        self.sql_status_label.setText(f"SQL Server: {inst}")
        self.sql_status_label.setStyleSheet("color: #10b981; font-size: 13px; font-weight: 600;")
        self.driver_label.setText(f"ODBC: {self.sql_manager.driver}")
        self._on_log(f"[SUCCESS] Baglanti hazir: {inst}")
        self._update_button_states()

    # ================================================================ #
    #  Attach / Detach
    # ================================================================ #
    def _attach_database(self):
        mdf = self._mdf_path.strip()
        if not mdf:
            QMessageBox.warning(self, "Uyari", "Once MDF dosyasi secin!")
            return
        if not os.path.exists(mdf):
            QMessageBox.critical(self, "Hata", f"Dosya bulunamadi:\n{mdf}")
            return
        if not self.sql_manager.server_instance:
            QMessageBox.warning(self, "Uyari", "Once 'Tara' butonuna tiklayin.")
            return
        self._set_busy(True, "Baglaniyor...")

        def worker():
            try:
                ok = self.sql_manager.attach_database(mdf, None)
                if ok:
                    self.signals.attach_success.emit()
                    self.signals.tables_loaded.emit(self.sql_manager.get_tables())
                else:
                    self.signals.log_message.emit("[ERROR] Baglanamadi. Log'u kontrol edin.")
            except Exception as e:
                self.signals.error.emit(str(e))
            finally:
                self.signals.operation_finished.emit()

        threading.Thread(target=worker, daemon=True).start()

    def _on_attach_success(self):
        self._on_log("[SUCCESS] Veritabani baglandi!")
        self._update_button_states()

    def _detach_database(self):
        if not self.sql_manager.attached_db_name:
            return
        if QMessageBox.question(self, "Onay", "Ayrilsin mi?",
                                QMessageBox.Yes | QMessageBox.No) != QMessageBox.Yes:
            return
        self._set_busy(True, "Ayriliyor...")

        def worker():
            try:
                self.sql_manager.detach_database()
                self.signals.tables_loaded.emit([])
            except Exception as e:
                self.signals.error.emit(str(e))
            finally:
                self.signals.operation_finished.emit()

        threading.Thread(target=worker, daemon=True).start()

    # ================================================================ #
    #  Table Management
    # ================================================================ #
    def _on_tables_loaded(self, tables: list):
        self.tables_data = tables
        self._populate_table(tables)

    def _populate_table(self, tables: list):
        self.table_widget.setRowCount(len(tables))
        for i, tbl in enumerate(tables):
            chk = QCheckBox()
            chk.setChecked(True)
            w = QWidget()
            lay = QHBoxLayout(w)
            lay.addWidget(chk)
            lay.setAlignment(Qt.AlignCenter)
            lay.setContentsMargins(0, 0, 0, 0)
            self.table_widget.setCellWidget(i, 0, w)

            for col, val in [(1, tbl["schema"]), (2, tbl["name"])]:
                item = QTableWidgetItem(val)
                item.setForeground(QColor("#f8fafc"))
                self.table_widget.setItem(i, col, item)

            cnt = QTableWidgetItem(f"{tbl['row_count']:,}".replace(",", "."))
            cnt.setTextAlignment(Qt.AlignRight | Qt.AlignVCenter)
            cnt.setForeground(QColor("#cbd5e1"))
            self.table_widget.setItem(i, 3, cnt)

        self.table_count_label.setText(f"{len(tables)} tablo")
        self._update_button_states()

    def _filter_tables(self):
        search = self.table_search.text().lower().strip()
        nonempty = self.chk_nonempty.isChecked()
        filtered = []
        for tbl in self.tables_data:
            if search and search not in tbl["name"].lower() and search not in tbl["schema"].lower():
                continue
            if nonempty and tbl["row_count"] == 0:
                continue
            filtered.append(tbl)
        self._populate_table(filtered)

    def _select_all_tables(self):
        for i in range(self.table_widget.rowCount()):
            w = self.table_widget.cellWidget(i, 0)
            if w:
                c = w.findChild(QCheckBox)
                if c:
                    c.setChecked(True)

    def _deselect_all_tables(self):
        for i in range(self.table_widget.rowCount()):
            w = self.table_widget.cellWidget(i, 0)
            if w:
                c = w.findChild(QCheckBox)
                if c:
                    c.setChecked(False)

    def _get_selected_tables(self) -> List[dict]:
        sel = []
        for i in range(self.table_widget.rowCount()):
            w = self.table_widget.cellWidget(i, 0)
            if w:
                c = w.findChild(QCheckBox)
                if c and c.isChecked():
                    # Match by name from visible rows
                    name_item = self.table_widget.item(i, 2)
                    schema_item = self.table_widget.item(i, 1)
                    if name_item and schema_item:
                        for tbl in self.tables_data:
                            if tbl["name"] == name_item.text() and tbl["schema"] == schema_item.text():
                                sel.append(tbl)
                                break
        return sel

    # ================================================================ #
    #  Export (with full validation)
    # ================================================================ #
    def _start_export(self):
        # Validation
        if not self._mdf_path.strip():
            QMessageBox.warning(self, "Uyari", "Lutfen once MDF dosyasi secin!")
            return
        selected = self._get_selected_tables()
        if not selected:
            QMessageBox.warning(self, "Uyari", "Lutfen en az bir tablo secin!")
            return
        formats = []
        if self.chk_csv.isChecked():
            formats.append("csv")
        if self.chk_excel.isChecked():
            formats.append("excel")
        if self.chk_pdf.isChecked():
            formats.append("pdf")
        if not formats:
            QMessageBox.warning(self, "Uyari", "Lutfen en az bir format secin!")
            return
        output_dir = self.output_input.text().strip()
        if not output_dir:
            QMessageBox.warning(self, "Uyari", "Lutfen cikti klasoru secin!")
            return

        self.output_dir = output_dir
        do_zip = self.chk_zip.isChecked()
        self._set_busy(True, "Export...")
        self.progress_bar.setValue(0)

        def worker():
            try:
                exp = DataExporter(output_dir)
                exp.set_log_callback(lambda m: self.signals.log_message.emit(m))
                exp.set_progress_callback(lambda v: self.signals.progress_update.emit(v))
                csv_d, xlsx_d, pdf_d = exp.ensure_output_dir()
                total = len(selected)
                ec = 0
                for idx, tbl in enumerate(selected):
                    self.signals.log_message.emit(
                        f"[INFO] {tbl['schema']}.{tbl['name']} ({idx+1}/{total})")
                    cols, rows = self.sql_manager.get_table_data(tbl["schema"], tbl["name"])
                    if cols:
                        c = exp.export_table(tbl["name"], tbl["schema"], cols, rows,
                                             formats, csv_d, xlsx_d, pdf_d)
                        ec += c
                        self.signals.log_message.emit(
                            f"[SUCCESS] {tbl['name']}: {len(rows)} satir, {c} format")
                    else:
                        self.signals.log_message.emit(f"[WARN] {tbl['name']}: Bos")
                    self.signals.progress_update.emit(int((idx+1)/total*100))
                if do_zip and exp.exported_files:
                    self.signals.log_message.emit("[INFO] ZIP olusturuluyor...")
                    exp.create_zip()
                self.signals.log_message.emit(
                    f"[SUCCESS] Tamamlandi! {total} tablo, {ec} dosya.")
                self.signals.export_finished.emit(output_dir)
            except Exception as e:
                self.signals.error.emit(str(e))
            finally:
                self.signals.operation_finished.emit()

        threading.Thread(target=worker, daemon=True).start()

    def _on_export_finished(self, d: str):
        self.output_dir = d
        self.btn_open_folder.setEnabled(True)
        self.progress_bar.setValue(100)
        QMessageBox.information(self, "Tamam", f"Export tamamlandi!\n{d}")

    def _open_output_folder(self):
        if self.output_dir and os.path.exists(self.output_dir):
            os.startfile(self.output_dir)

    # ================================================================ #
    #  Log
    # ================================================================ #
    def _on_log(self, msg: str):
        self.signals.log_message.emit(msg)

    def _append_log(self, msg: str):
        self.log_area.append(get_log_html(msg))
        sb = self.log_area.verticalScrollBar()
        sb.setValue(sb.maximum())

    # ================================================================ #
    #  State
    # ================================================================ #
    def _update_progress(self, v: int):
        self.progress_bar.setValue(v)

    def _on_error(self, msg: str):
        self._on_log(f"[ERROR] {msg}")
        QMessageBox.critical(self, "Hata", msg)

    def _set_busy(self, busy: bool, txt: str = ""):
        for b in [self.btn_detect, self.btn_attach, self.btn_export, self.btn_detach]:
            b.setEnabled(not busy)
        if busy:
            self.status_label.setText(txt)
            self.status_label.setStyleSheet("color: #fbbf24; font-size: 11px; font-weight: 500;")
            QApplication.setOverrideCursor(Qt.WaitCursor)
        else:
            self.status_label.setText("Hazir")
            self.status_label.setStyleSheet("color: #cbd5e1; font-size: 11px;")
            QApplication.restoreOverrideCursor()

    def _on_operation_finished(self):
        self._set_busy(False)
        self._update_button_states()

    def _update_button_states(self):
        has_mdf = bool(self._mdf_path.strip())
        has_srv = bool(self.sql_manager.server_instance)
        has_db = bool(self.sql_manager.attached_db_name)
        has_tbl = self.table_widget.rowCount() > 0
        self.btn_attach.setEnabled(has_mdf and has_srv and not has_db)
        self.btn_detach.setEnabled(has_db)
        self.btn_export.setEnabled(has_tbl)
        self.btn_select_all.setEnabled(has_tbl)
        self.btn_deselect_all.setEnabled(has_tbl)

    def closeEvent(self, event):
        if self.sql_manager.attached_db_name:
            r = QMessageBox.question(self, "Cikis", "Veritabani ayrilsin mi?",
                                     QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel)
            if r == QMessageBox.Cancel:
                event.ignore()
                return
            if r == QMessageBox.Yes:
                self.sql_manager.cleanup()
        event.accept()
