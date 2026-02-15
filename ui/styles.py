"""
MDFRecover Pro - WCAG AA Dark Theme (v2 - Balanced Layout)
"""

DARK_THEME = """
/* ============================================================
   MDFRecover Pro - Dark Theme v2 (Balanced Layout)
   ============================================================ */

/* ---- Global ---- */
QWidget {
    background-color: #0f172a;
    color: #f8fafc;
    font-family: "Segoe UI", "Inter", "Arial", sans-serif;
    font-size: 13px;
}

QMainWindow {
    background-color: #0f172a;
}

/* ---- Scroll Area (transparent) ---- */
QScrollArea#mainScroll {
    background-color: transparent;
    border: none;
}

QScrollArea#mainScroll > QWidget > QWidget {
    background-color: transparent;
}

/* ---- Cards / Panels ---- */
QGroupBox {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 8px;
    margin-top: 18px;
    padding: 18px 16px 14px 16px;
    font-weight: 600;
    font-size: 13px;
    color: #f8fafc;
}

QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    padding: 3px 12px;
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 5px;
    color: #60a5fa;
    left: 14px;
    font-size: 13px;
    font-weight: 700;
}

/* Log group has no title - uses custom toggle */
QGroupBox#logGroup {
    margin-top: 4px;
}

QGroupBox#logGroup::title {
    height: 0px;
    padding: 0;
    margin: 0;
    border: none;
    background: none;
}

/* ---- Drop Zone (single-row bar) ---- */
QFrame#mdfDropFrame {
    background-color: rgba(30, 41, 59, 0.6);
    border: 1.5px dashed #475569;
    border-radius: 8px;
    max-height: 52px;
    min-height: 52px;
}

QFrame#mdfDropFrame:hover {
    border-color: #3b82f6;
    background-color: rgba(59, 130, 246, 0.06);
}

QLabel#mdfDropIcon {
    background-color: rgba(59, 130, 246, 0.08);
    color: #60a5fa;
    font-size: 20px;
    border-radius: 6px;
}

QLabel#mdfDropLabel {
    background-color: transparent;
    color: #94a3b8;
    font-size: 13px;
    font-weight: 500;
}

QLabel#mdfDropSub {
    background-color: transparent;
    color: #64748b;
    font-size: 11px;
}

QLabel#mdfFileSelected {
    background-color: transparent;
    color: #10b981;
    font-size: 13px;
    font-weight: 600;
}

QLabel#mdfFileStatus {
    background-color: transparent;
    color: #34d399;
    font-size: 11px;
    font-weight: 500;
}

QPushButton#btnBrowseMdf {
    background-color: #334155;
    color: #e2e8f0;
    border: 1px solid #475569;
    border-radius: 5px;
    font-size: 12px;
    font-weight: 500;
}

QPushButton#btnBrowseMdf:hover {
    background-color: #475569;
    border-color: #60a5fa;
    color: #ffffff;
}

/* ---- Buttons (base) ---- */
QPushButton {
    background-color: #334155;
    color: #f8fafc;
    border: 1px solid #475569;
    border-radius: 6px;
    padding: 6px 14px;
    font-size: 12px;
    font-weight: 500;
    min-height: 18px;
}

QPushButton:hover {
    background-color: #475569;
    border-color: #60a5fa;
}

QPushButton:pressed {
    background-color: #3b82f6;
    border-color: #3b82f6;
}

QPushButton:disabled {
    background-color: #1e293b;
    color: #475569;
    border-color: #334155;
}

/* Primary: Tara, Export */
QPushButton#btnDetect, QPushButton#btnExport {
    background-color: #3b82f6;
    color: #ffffff;
    border: none;
    font-weight: 600;
}

QPushButton#btnDetect:hover, QPushButton#btnExport:hover {
    background-color: #2563eb;
}

QPushButton#btnDetect:pressed, QPushButton#btnExport:pressed {
    background-color: #1d4ed8;
}

QPushButton#btnDetect:disabled, QPushButton#btnExport:disabled {
    background-color: #334155;
    color: #64748b;
}

/* Secondary: Bagla */
QPushButton#btnAttach {
    background-color: #334155;
    color: #f8fafc;
    border: 1px solid #475569;
}

QPushButton#btnAttach:hover {
    background-color: #475569;
    border-color: #60a5fa;
}

/* Danger: Ayir */
QPushButton#btnDetach {
    background-color: transparent;
    color: #f87171;
    border: 1px solid #ef4444;
}

QPushButton#btnDetach:hover {
    background-color: #ef4444;
    color: #ffffff;
}

QPushButton#btnDetach:pressed {
    background-color: #dc2626;
}

/* Secondary: Klasoru Ac */
QPushButton#btnOpenFolder {
    background-color: #334155;
    color: #cbd5e1;
    border: 1px solid #475569;
}

QPushButton#btnOpenFolder:hover {
    background-color: #475569;
    color: #ffffff;
}

/* Toggle log button */
QPushButton#btnToggleLog {
    background-color: transparent;
    color: #94a3b8;
    border: none;
    font-size: 12px;
    font-weight: 600;
    padding: 2px 8px;
    text-align: left;
}

QPushButton#btnToggleLog:hover {
    color: #e2e8f0;
}

/* Clear log */
QPushButton#btnClearLog {
    background-color: transparent;
    color: #94a3b8;
    border: 1px solid #475569;
    font-size: 10px;
    padding: 3px 8px;
    border-radius: 4px;
}

QPushButton#btnClearLog:hover {
    color: #f8fafc;
    background-color: #334155;
}

/* ---- LineEdit ---- */
QLineEdit {
    background-color: #1e293b;
    color: #f8fafc;
    border: 1px solid #334155;
    border-radius: 6px;
    padding: 6px 10px;
    font-size: 12px;
    selection-background-color: #3b82f6;
}

QLineEdit:focus {
    border: 1.5px solid #3b82f6;
}

QLineEdit:read-only {
    background-color: #0f172a;
    color: #cbd5e1;
    border-color: #1e293b;
}

QLineEdit::placeholder {
    color: #64748b;
}

/* Table search */
QLineEdit#tableSearch {
    background-color: #0f172a;
    border: 1px solid #334155;
    border-radius: 5px;
    padding: 4px 10px;
    font-size: 12px;
}

QLineEdit#tableSearch:focus {
    border-color: #3b82f6;
}

/* ---- Table (dominant area) ---- */
QTableWidget {
    background-color: #1e293b;
    alternate-background-color: #253347;
    border: 1px solid #334155;
    border-radius: 6px;
    gridline-color: #334155;
    color: #f8fafc;
    selection-background-color: rgba(59, 130, 246, 0.18);
    selection-color: #f8fafc;
    font-size: 12px;
}

QTableWidget::item {
    padding: 4px 10px;
    border-bottom: 1px solid #2d3b50;
    color: #f8fafc;
}

QTableWidget::item:hover {
    background-color: rgba(255, 255, 255, 0.03);
}

QTableWidget::item:selected {
    background-color: rgba(59, 130, 246, 0.14);
}

QHeaderView::section {
    background-color: #0f172a;
    color: #e2e8f0;
    border: none;
    border-right: 1px solid #334155;
    border-bottom: 2px solid #3b82f6;
    padding: 6px 10px;
    font-weight: 700;
    font-size: 11px;
    text-transform: uppercase;
}

/* ---- Badge (table count) ---- */
QLabel#tableBadge {
    background-color: #334155;
    color: #60a5fa;
    font-size: 11px;
    font-weight: 700;
    padding: 3px 10px;
    border-radius: 10px;
    min-width: 50px;
}

/* ---- Checkbox ---- */
QCheckBox {
    color: #f8fafc;
    spacing: 8px;
    font-size: 12px;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border: 2px solid #94a3b8;
    border-radius: 3px;
    background-color: transparent;
}

QCheckBox::indicator:checked {
    background-color: #3b82f6;
    border-color: #3b82f6;
}

QCheckBox::indicator:hover {
    border-color: #60a5fa;
}

QCheckBox:disabled {
    color: #475569;
}

/* ---- Progress Bar ---- */
QProgressBar {
    background-color: #1e293b;
    border: 1px solid #334155;
    border-radius: 6px;
    text-align: center;
    color: #f8fafc;
    font-weight: 600;
    font-size: 11px;
    min-height: 18px;
    max-height: 20px;
}

QProgressBar::chunk {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 #3b82f6, stop:1 #06b6d4);
    border-radius: 5px;
}

/* ---- Log ---- */
QTextEdit#logArea {
    background-color: #020617;
    color: #cbd5e1;
    border: 1px solid #1e293b;
    border-radius: 5px;
    font-family: "Cascadia Code", "Consolas", monospace;
    font-size: 11px;
    padding: 8px;
    selection-background-color: #3b82f6;
}

/* ---- ScrollBar ---- */
QScrollBar:vertical {
    background: transparent;
    width: 7px;
    border-radius: 3px;
    margin: 2px;
}

QScrollBar::handle:vertical {
    background: rgba(148, 163, 184, 0.25);
    border-radius: 3px;
    min-height: 28px;
}

QScrollBar::handle:vertical:hover {
    background: rgba(148, 163, 184, 0.5);
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }

QScrollBar:horizontal {
    background: transparent;
    height: 7px;
    border-radius: 3px;
    margin: 2px;
}

QScrollBar::handle:horizontal {
    background: rgba(148, 163, 184, 0.25);
    border-radius: 3px;
    min-width: 28px;
}

QScrollBar::handle:horizontal:hover {
    background: rgba(148, 163, 184, 0.5);
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal { width: 0; }
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal { background: transparent; }

/* ---- Labels ---- */
QLabel {
    color: #f8fafc;
    font-size: 12px;
    background-color: transparent;
}

QLabel#titleLabel {
    font-size: 20px;
    font-weight: 700;
    color: #ffffff;
}

QLabel#subtitleLabel {
    font-size: 12px;
    color: #94a3b8;
}

QLabel#sectionLabel {
    font-size: 12px;
    color: #cbd5e1;
    font-weight: 500;
}

QLabel#connIndicator {
    font-size: 14px;
}

/* ---- Separator ---- */
QFrame#separatorLine {
    background-color: #334155;
    max-height: 1px;
    min-height: 1px;
}

/* ---- ToolTip ---- */
QToolTip {
    background-color: #1e293b;
    color: #f8fafc;
    border: 1px solid #475569;
    border-radius: 5px;
    padding: 6px 10px;
    font-size: 11px;
}

/* ---- MessageBox ---- */
QMessageBox {
    background-color: #1e293b;
    color: #f8fafc;
}

QMessageBox QLabel {
    color: #f8fafc;
    font-size: 13px;
}
"""

LOG_COLORS = {
    "INFO": "#60a5fa",
    "SUCCESS": "#34d399",
    "WARN": "#fbbf24",
    "ERROR": "#f87171",
    "DEBUG": "#94a3b8",
}


def get_log_html(message: str) -> str:
    level = "INFO"
    for lvl in LOG_COLORS:
        if f"[{lvl}]" in message:
            level = lvl
            break
    color = LOG_COLORS.get(level, "#cbd5e1")
    badge = f'<span style="color:{color};font-weight:bold;">[{level}]</span>'
    body = message.replace(f"[{level}]", "").strip()
    ts = _timestamp()
    return (
        f'<span style="color:#64748b;font-size:10px;">{ts}</span> '
        f'{badge} '
        f'<span style="color:#e2e8f0;">{body}</span>'
    )


def _timestamp() -> str:
    from datetime import datetime
    return datetime.now().strftime("%H:%M:%S")
