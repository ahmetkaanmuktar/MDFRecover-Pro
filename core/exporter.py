"""
MDFRecover Pro - Data Exporter
CSV, Excel (XLSX) ve PDF formatlarına export + ZIP paketleme.
"""

import os
import csv
import re
import zipfile
from typing import List, Tuple, Optional, Callable

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter


class DataExporter:
    """Veritabanı verilerini çeşitli formatlara dışa aktaran sınıf."""

    def __init__(self, output_dir: str):
        self.output_dir = output_dir
        self._log_callback: Optional[Callable] = None
        self._progress_callback: Optional[Callable] = None
        self.exported_files: List[str] = []

    def set_log_callback(self, callback: Callable):
        self._log_callback = callback

    def set_progress_callback(self, callback: Callable):
        self._progress_callback = callback

    def _log(self, message: str, level: str = "INFO"):
        if self._log_callback:
            self._log_callback(f"[{level}] {message}")

    def _progress(self, value: int):
        if self._progress_callback:
            self._progress_callback(value)

    def ensure_output_dir(self):
        """Çıktı dizinini oluştur."""
        os.makedirs(self.output_dir, exist_ok=True)
        csv_dir = os.path.join(self.output_dir, "CSV")
        xlsx_dir = os.path.join(self.output_dir, "Excel")
        pdf_dir = os.path.join(self.output_dir, "PDF")
        os.makedirs(csv_dir, exist_ok=True)
        os.makedirs(xlsx_dir, exist_ok=True)
        os.makedirs(pdf_dir, exist_ok=True)
        return csv_dir, xlsx_dir, pdf_dir

    # ------------------------------------------------------------------ #
    #  CSV Export
    # ------------------------------------------------------------------ #
    def export_csv(self, table_name: str, columns: List[str],
                   rows: List[Tuple], output_dir: str) -> Optional[str]:
        """Tabloyu CSV dosyasına yaz (ayırıcı: noktalı virgül, UTF-8 BOM)."""
        try:
            safe_name = self._safe_filename(table_name)
            filepath = os.path.join(output_dir, f"{safe_name}.csv")

            with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f, delimiter=";", quoting=csv.QUOTE_MINIMAL)
                writer.writerow(columns)
                for row in rows:
                    writer.writerow([self._sanitize_value(v) for v in row])

            self.exported_files.append(filepath)
            self._log(f"CSV oluşturuldu: {os.path.basename(filepath)}")
            return filepath

        except Exception as e:
            self._log(f"CSV export hatası ({table_name}): {e}", "ERROR")
            return None

    # ------------------------------------------------------------------ #
    #  Excel Export
    # ------------------------------------------------------------------ #
    def export_excel(self, table_name: str, columns: List[str],
                     rows: List[Tuple], output_dir: str) -> Optional[str]:
        """Tabloyu Excel dosyasına yaz (biçimlendirilmiş)."""
        try:
            safe_name = self._safe_filename(table_name)
            filepath = os.path.join(output_dir, f"{safe_name}.xlsx")

            wb = Workbook()
            ws = wb.active
            ws.title = table_name[:31]  # Excel sheet adı max 31 karakter

            # Başlık stili
            header_font = Font(name="Segoe UI", bold=True, color="FFFFFF", size=11)
            header_fill = PatternFill(start_color="2B579A", end_color="2B579A", fill_type="solid")
            header_align = Alignment(horizontal="center", vertical="center", wrap_text=True)
            thin_border = Border(
                left=Side(style="thin", color="CCCCCC"),
                right=Side(style="thin", color="CCCCCC"),
                top=Side(style="thin", color="CCCCCC"),
                bottom=Side(style="thin", color="CCCCCC"),
            )

            # Başlık satırı yaz
            for col_idx, col_name in enumerate(columns, 1):
                cell = ws.cell(row=1, column=col_idx, value=col_name)
                cell.font = header_font
                cell.fill = header_fill
                cell.alignment = header_align
                cell.border = thin_border

            # Veri satırları
            data_font = Font(name="Segoe UI", size=10)
            alt_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")

            for row_idx, row in enumerate(rows, 2):
                for col_idx, value in enumerate(row, 1):
                    cell = ws.cell(row=row_idx, column=col_idx,
                                   value=self._sanitize_value(value))
                    cell.font = data_font
                    cell.border = thin_border
                    if row_idx % 2 == 0:
                        cell.fill = alt_fill

            # Sütun genişliklerini otomatik ayarla
            for col_idx, col_name in enumerate(columns, 1):
                max_len = len(str(col_name))
                for row in ws.iter_rows(min_row=2, max_row=min(len(rows) + 1, 100),
                                        min_col=col_idx, max_col=col_idx):
                    for cell in row:
                        if cell.value:
                            max_len = max(max_len, len(str(cell.value)))
                adjusted = min(max_len + 4, 50)
                ws.column_dimensions[get_column_letter(col_idx)].width = adjusted

            # Filtre ekle
            if columns:
                ws.auto_filter.ref = ws.dimensions

            # Başlık satırını dondur
            ws.freeze_panes = "A2"

            wb.save(filepath)
            self.exported_files.append(filepath)
            self._log(f"Excel oluşturuldu: {os.path.basename(filepath)}")
            return filepath

        except Exception as e:
            self._log(f"Excel export hatası ({table_name}): {e}", "ERROR")
            return None

    # ------------------------------------------------------------------ #
    #  PDF Export
    # ------------------------------------------------------------------ #
    def export_pdf(self, table_name: str, columns: List[str],
                   rows: List[Tuple], output_dir: str) -> Optional[str]:
        """Tabloyu PDF dosyasına yaz."""
        try:
            from reportlab.lib import colors
            from reportlab.lib.pagesizes import A4, landscape
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib.units import mm
            from reportlab.platypus import (
                SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
            )
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont

            safe_name = self._safe_filename(table_name)
            filepath = os.path.join(output_dir, f"{safe_name}.pdf")

            # Türkçe karakter desteği için font kaydet
            self._register_turkish_font()

            doc = SimpleDocTemplate(
                filepath,
                pagesize=landscape(A4),
                leftMargin=10 * mm,
                rightMargin=10 * mm,
                topMargin=15 * mm,
                bottomMargin=15 * mm,
            )

            elements = []
            styles = getSampleStyleSheet()

            # Başlık
            title_style = ParagraphStyle(
                "CustomTitle",
                parent=styles["Heading1"],
                fontSize=14,
                spaceAfter=10,
            )
            elements.append(Paragraph(f"Tablo: {table_name}", title_style))
            elements.append(Paragraph(f"Satır sayısı: {len(rows)}", styles["Normal"]))
            elements.append(Spacer(1, 5 * mm))

            # Tablo verisi - çok fazla satırda ilk 1000'i al
            display_rows = rows[:1000]
            if len(rows) > 1000:
                self._log(f"PDF: {table_name} tablosu {len(rows)} satır, ilk 1000 satır yazılıyor.", "WARN")

            # Sütun sayısına göre en fazla 15 sütun göster
            max_cols = min(len(columns), 15)
            display_columns = columns[:max_cols]

            # Veri hazırla
            table_data = [display_columns]
            for row in display_rows:
                table_data.append([
                    str(self._sanitize_value(v))[:50] if v is not None else ""
                    for v in row[:max_cols]
                ])

            if len(columns) > max_cols:
                elements.append(Paragraph(
                    f"Not: Toplam {len(columns)} sütundan ilk {max_cols} tanesi gösterilmektedir.",
                    styles["Italic"]
                ))
                elements.append(Spacer(1, 3 * mm))

            # Tablo oluştur
            col_widths = None  # Otomatik
            t = Table(table_data, colWidths=col_widths, repeatRows=1)

            t.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#2B579A")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, 0), 8),
                ("FONTSIZE", (0, 1), (-1, -1), 7),
                ("ALIGN", (0, 0), (-1, 0), "CENTER"),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F2F2F2")]),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("LEFTPADDING", (0, 0), (-1, -1), 4),
                ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ]))

            elements.append(t)

            if len(rows) > 1000:
                elements.append(Spacer(1, 5 * mm))
                elements.append(Paragraph(
                    f"... ve {len(rows) - 1000} satır daha (PDF'de gösterilmiyor).",
                    styles["Italic"]
                ))

            doc.build(elements)
            self.exported_files.append(filepath)
            self._log(f"PDF oluşturuldu: {os.path.basename(filepath)}")
            return filepath

        except ImportError:
            self._log("reportlab yüklü değil - PDF export atlanıyor.", "WARN")
            return None
        except Exception as e:
            self._log(f"PDF export hatası ({table_name}): {e}", "ERROR")
            return None

    def _register_turkish_font(self):
        """Türkçe karakter desteği için font kaydet."""
        try:
            from reportlab.pdfbase import pdfmetrics
            from reportlab.pdfbase.ttfonts import TTFont

            # Windows'ta Arial kullan
            font_path = r"C:\Windows\Fonts\arial.ttf"
            if os.path.exists(font_path):
                try:
                    pdfmetrics.getFont("Arial-Turkish")
                except KeyError:
                    pdfmetrics.registerFont(TTFont("Arial-Turkish", font_path))
        except Exception:
            pass  # Varsayılan font kullanılır

    # ------------------------------------------------------------------ #
    #  ZIP Paketleme
    # ------------------------------------------------------------------ #
    def create_zip(self, zip_name: Optional[str] = None) -> Optional[str]:
        """Tüm export edilmiş dosyaları ZIP arşivine ekle."""
        if not self.exported_files:
            self._log("ZIP oluşturmak için export edilmiş dosya yok.", "WARN")
            return None

        try:
            if not zip_name:
                zip_name = "MDFRecover_Export.zip"

            zip_path = os.path.join(self.output_dir, zip_name)

            with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
                for fpath in self.exported_files:
                    if os.path.exists(fpath):
                        # ZIP içinde alt klasör yapısını koru
                        arcname = os.path.relpath(fpath, self.output_dir)
                        zf.write(fpath, arcname)

            size_mb = os.path.getsize(zip_path) / (1024 * 1024)
            self._log(f"ZIP oluşturuldu: {zip_name} ({size_mb:.1f} MB)", "SUCCESS")
            return zip_path

        except Exception as e:
            self._log(f"ZIP oluşturma hatası: {e}", "ERROR")
            return None

    # ------------------------------------------------------------------ #
    #  Toplu Export
    # ------------------------------------------------------------------ #
    def export_table(self, table_name: str, schema: str, columns: List[str],
                     rows: List[Tuple], formats: List[str],
                     csv_dir: str, xlsx_dir: str, pdf_dir: str) -> int:
        """Tek bir tabloyu belirtilen formatlara export et. Başarılı export sayısı döndürür."""
        success = 0
        full_name = f"{schema}.{table_name}"

        if "csv" in formats:
            if self.export_csv(full_name, columns, rows, csv_dir):
                success += 1

        if "excel" in formats:
            if self.export_excel(full_name, columns, rows, xlsx_dir):
                success += 1

        if "pdf" in formats:
            if self.export_pdf(full_name, columns, rows, pdf_dir):
                success += 1

        return success

    # ------------------------------------------------------------------ #
    #  Yardımcı Metodlar
    # ------------------------------------------------------------------ #
    @staticmethod
    def _safe_filename(name: str) -> str:
        """Dosya adı için güvenli karakter dönüşümü."""
        # Geçersiz karakterleri _ ile değiştir
        safe = re.sub(r'[<>:"/\\|?*\[\]]', '_', name)
        # Birden fazla _ birleştir
        safe = re.sub(r'_+', '_', safe)
        # Baş/sondaki _ temizle
        safe = safe.strip('_. ')
        return safe if safe else "unnamed_table"

    @staticmethod
    def _sanitize_value(value) -> any:
        """Değeri export için uygun formata çevir."""
        if value is None:
            return ""
        if isinstance(value, bytes):
            try:
                return value.decode("utf-8")
            except UnicodeDecodeError:
                return f"<binary {len(value)} bytes>"
        if isinstance(value, (bytearray, memoryview)):
            return f"<binary data>"
        return value
