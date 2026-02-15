"""
MDFRecover Pro - SQL Server Manager
SQL Server instance tespiti, MDF/LDF attach/detach, tablo listeleme ve veri çekme.
"""

import subprocess
import os
import re
import pyodbc
from typing import Optional, List, Tuple, Dict, Any


class SQLServerManager:
    """SQL Server bağlantı ve veritabanı yönetim sınıfı."""

    # Bilinen SQL Server ODBC sürücüleri (yeniden eskiye)
    KNOWN_DRIVERS = [
        "ODBC Driver 18 for SQL Server",
        "ODBC Driver 17 for SQL Server",
        "ODBC Driver 13.1 for SQL Server",
        "ODBC Driver 13 for SQL Server",
        "ODBC Driver 11 for SQL Server",
        "SQL Server Native Client 11.0",
        "SQL Server Native Client 10.0",
        "SQL Server",
    ]

    # Bilinen SQL Server instance isimleri
    KNOWN_INSTANCES = [
        r"(LocalDB)\MSSQLLocalDB",
        r"(LocalDB)\v11.0",
        r".\SQLEXPRESS",
        r"localhost\SQLEXPRESS",
        r"localhost",
        r".",
    ]

    def __init__(self):
        self.connection: Optional[pyodbc.Connection] = None
        self.server_instance: Optional[str] = None
        self.driver: Optional[str] = None
        self.attached_db_name: Optional[str] = None
        self._log_callback = None

    def set_log_callback(self, callback):
        """Log mesajları için callback fonksiyonu ayarla."""
        self._log_callback = callback

    def _log(self, message: str, level: str = "INFO"):
        """Log mesajı gönder."""
        if self._log_callback:
            self._log_callback(f"[{level}] {message}")

    # ------------------------------------------------------------------ #
    #  ODBC Sürücü Tespiti
    # ------------------------------------------------------------------ #
    def detect_odbc_driver(self) -> Optional[str]:
        """Sistemde yüklü en uygun ODBC sürücüsünü tespit et."""
        installed = [d for d in pyodbc.drivers()]
        self._log(f"Yüklü ODBC sürücüleri: {installed}")

        for drv in self.KNOWN_DRIVERS:
            if drv in installed:
                self._log(f"Seçilen ODBC sürücüsü: {drv}")
                self.driver = drv
                return drv

        # Listede yoksa SQL Server içeren ilk sürücüyü dene
        for drv in installed:
            if "sql" in drv.lower():
                self._log(f"Alternatif ODBC sürücüsü: {drv}")
                self.driver = drv
                return drv

        self._log("Uygun ODBC sürücüsü bulunamadı!", "ERROR")
        return None

    # ------------------------------------------------------------------ #
    #  SQL Server Instance Tespiti
    # ------------------------------------------------------------------ #
    def detect_sql_server(self) -> Optional[str]:
        """Sistemde çalışan SQL Server instance'ını tespit et."""

        if not self.driver:
            self.detect_odbc_driver()
            if not self.driver:
                return None

        # Önce LocalDB kontrol et
        localdb = self._check_localdb()
        if localdb:
            self.server_instance = localdb
            return localdb

        # Sonra diğer instance'ları dene
        for instance in self.KNOWN_INSTANCES:
            if self._try_connect(instance):
                self.server_instance = instance
                self._log(f"SQL Server bulundu: {instance}")
                return instance

        self._log("Çalışan SQL Server instance bulunamadı!", "ERROR")
        return None

    def _check_localdb(self) -> Optional[str]:
        """LocalDB yüklü ve çalışıyor mu kontrol et."""
        try:
            result = subprocess.run(
                ["sqllocaldb", "info"],
                capture_output=True, text=True, timeout=10,
                creationflags=subprocess.CREATE_NO_WINDOW
            )
            if result.returncode == 0:
                instances = [line.strip() for line in result.stdout.strip().split("\n") if line.strip()]
                self._log(f"LocalDB instance'ları: {instances}")

                for inst in instances:
                    # Instance'ı başlat
                    subprocess.run(
                        ["sqllocaldb", "start", inst],
                        capture_output=True, text=True, timeout=15,
                        creationflags=subprocess.CREATE_NO_WINDOW
                    )
                    server = f"(LocalDB)\\{inst}"
                    if self._try_connect(server):
                        self._log(f"LocalDB aktif: {server}")
                        return server

        except FileNotFoundError:
            self._log("sqllocaldb komutu bulunamadı - LocalDB yüklü değil.")
        except subprocess.TimeoutExpired:
            self._log("LocalDB kontrol zaman aşımı.", "WARN")
        except Exception as e:
            self._log(f"LocalDB kontrol hatası: {e}", "WARN")

        return None

    def _try_connect(self, server: str, timeout: int = 5) -> bool:
        """Belirtilen SQL Server instance'ına bağlanmayı dene."""
        try:
            trust_cert = ""
            if "18" in (self.driver or ""):
                trust_cert = "TrustServerCertificate=yes;"

            conn_str = (
                f"DRIVER={{{self.driver}}};"
                f"SERVER={server};"
                f"Trusted_Connection=yes;"
                f"{trust_cert}"
                f"Connection Timeout={timeout};"
            )
            conn = pyodbc.connect(conn_str, timeout=timeout)
            conn.close()
            return True
        except Exception:
            return False

    # ------------------------------------------------------------------ #
    #  Veritabanı Attach / Detach
    # ------------------------------------------------------------------ #
    def attach_database(self, mdf_path: str, ldf_path: Optional[str] = None,
                        db_name: Optional[str] = None) -> bool:
        """MDF (ve opsiyonel LDF) dosyasını SQL Server'a bağla."""

        if not self.server_instance or not self.driver:
            self._log("Önce SQL Server tespit edilmeli!", "ERROR")
            return False

        # ---- Yol düzeltme (Qt forward slash → Windows backslash) ----
        mdf_path = os.path.normpath(mdf_path)
        if ldf_path:
            ldf_path = os.path.normpath(ldf_path)

        # ---- Dosya erişim kontrolü ----
        if not os.path.isfile(mdf_path):
            self._log(f"MDF dosyası bulunamadı: {mdf_path}", "ERROR")
            return False

        # Dosya okunabilir mi?
        if not os.access(mdf_path, os.R_OK):
            self._log(f"MDF dosyasına okuma izni yok: {mdf_path}", "ERROR")
            self._log("Programı yönetici olarak çalıştırmayı deneyin.", "ERROR")
            return False

        # ---- SQL Server erişim sorunu çözümü ----
        # SQL Server servisi kullanıcı Desktop'tan dosya okuyamayabilir.
        # Dosyayı SQL Server'ın varsayılan DATA dizinine kopyalayarak çöz.
        mdf_path, ldf_path = self._ensure_accessible_path(mdf_path, ldf_path)

        # Veritabanı adı oluştur
        if not db_name:
            base = os.path.splitext(os.path.basename(mdf_path))[0]
            db_name = f"MDFRecover_{base}_{os.getpid()}"
            # Geçersiz karakterleri temizle
            db_name = re.sub(r'[^a-zA-Z0-9_]', '_', db_name)

        self._log(f"Veritabanı bağlanıyor: {db_name}")
        self._log(f"  MDF: {mdf_path}")
        if ldf_path:
            self._log(f"  LDF: {ldf_path}")

        # ---- Attach denemeleri ----
        # 1. Önce LDF ile birlikte FOR ATTACH dene
        # 2. Başarısızsa LDF olmadan FOR ATTACH_REBUILD_LOG dene
        attach_methods = []
        if ldf_path and os.path.exists(ldf_path):
            attach_methods.append(("FOR ATTACH (MDF+LDF)", f"""
                CREATE DATABASE [{db_name}]
                ON (FILENAME = N'{mdf_path}'),
                   (FILENAME = N'{ldf_path}')
                FOR ATTACH;
            """))
            attach_methods.append(("FOR ATTACH_REBUILD_LOG (sadece MDF)", f"""
                CREATE DATABASE [{db_name}]
                ON (FILENAME = N'{mdf_path}')
                FOR ATTACH_REBUILD_LOG;
            """))
        else:
            attach_methods.append(("FOR ATTACH_REBUILD_LOG (sadece MDF)", f"""
                CREATE DATABASE [{db_name}]
                ON (FILENAME = N'{mdf_path}')
                FOR ATTACH_REBUILD_LOG;
            """))
            attach_methods.append(("FOR ATTACH (sadece MDF)", f"""
                CREATE DATABASE [{db_name}]
                ON (FILENAME = N'{mdf_path}')
                FOR ATTACH;
            """))

        last_error = ""
        for method_name, sql in attach_methods:
            try:
                self._log(f"Deneniyor: {method_name}...")
                conn = self._get_master_connection()
                conn.autocommit = True
                cursor = conn.cursor()
                cursor.execute(sql)
                self._log(f"Veritabanı başarıyla bağlandı: {db_name}", "SUCCESS")

                self.attached_db_name = db_name
                cursor.close()
                conn.close()

                # Şimdi veritabanına bağlan
                self.connection = self._get_db_connection(db_name)
                return True

            except pyodbc.Error as e:
                last_error = str(e)
                self._log(f"{method_name} başarısız: {last_error}", "WARN")
                try:
                    cursor.close()
                    conn.close()
                except Exception:
                    pass
                # Eğer "already exists" hatası aldıysa, mevcut db'ye bağlan
                if "already exists" in last_error.lower():
                    self._log("Bu veritabanı zaten bağlı. Mevcut bağlantıya geçiliyor...", "WARN")
                    try:
                        self.attached_db_name = db_name
                        self.connection = self._get_db_connection(db_name)
                        return True
                    except Exception as e2:
                        self._log(f"Mevcut veritabanına bağlanılamadı: {e2}", "ERROR")
                continue
            except Exception as e:
                last_error = str(e)
                self._log(f"{method_name} beklenmeyen hata: {e}", "WARN")
                continue

        # Tüm yöntemler başarısız
        self._log(f"Tüm attach yöntemleri başarısız oldu.", "ERROR")
        self._log(f"Son hata: {last_error}", "ERROR")

        if "5105" in last_error or "physical file" in last_error.lower():
            self._log(
                "ÇÖZÜM: MDF/LDF dosyasını C:\\Temp gibi bir klasöre kopyalayıp tekrar deneyin. "
                "SQL Server servisi Desktop klasörüne erişemeyebilir.",
                "ERROR"
            )
        if "operating system error 5" in last_error.lower() or "access" in last_error.lower():
            self._log(
                "ERİŞİM HATASI: Programı yönetici olarak çalıştırmayı deneyin "
                "veya MDF/LDF dosyasının erişim izinlerini kontrol edin.",
                "ERROR"
            )
        if "is not a primary database file" in last_error.lower():
            self._log(
                "Bu dosya geçerli bir MDF dosyası değil veya bozuk olabilir.",
                "ERROR"
            )

        return False

    def _ensure_accessible_path(self, mdf_path: str,
                                ldf_path: Optional[str]) -> Tuple[str, Optional[str]]:
        """
        SQL Server'ın erişebileceği bir konuma dosyaları kopyala.
        Desktop, OneDrive vb. klasörlerde SQL Server erişim sorunu yaşayabilir.
        """
        import shutil

        # Sorunlu klasörler (SQL Server servisi erişemeyebilir)
        problem_markers = ["desktop", "onedrive", "downloads", "belgeler", "documents"]
        lower_path = mdf_path.lower()
        needs_copy = any(marker in lower_path for marker in problem_markers)

        if not needs_copy:
            return mdf_path, ldf_path

        # Yazılabilir hedef dizinleri öncelik sırasıyla dene
        candidate_dirs = [
            "C:\\Temp\\MDFRecover_Data",
            os.path.join(os.environ.get("TEMP", "C:\\Temp"), "MDFRecover_Data"),
            os.path.join(os.environ.get("USERPROFILE", "C:\\"), "MDFRecover_Data"),
            "C:\\MDFRecover_Data",
        ]

        # SQL Server DATA dizinini de listeye ekle (en son, çünkü izin sorunu olabilir)
        sql_data = self._get_sql_data_dir()
        if sql_data:
            candidate_dirs.append(sql_data)

        target_dir = None
        for d in candidate_dirs:
            try:
                os.makedirs(d, exist_ok=True)
                # Yazma testi
                test_file = os.path.join(d, ".write_test")
                with open(test_file, "w") as f:
                    f.write("test")
                os.remove(test_file)
                target_dir = d
                self._log(f"Kopyalama hedefi: {d}")
                break
            except (PermissionError, OSError):
                self._log(f"Dizin yazılamaz, atlanıyor: {d}", "WARN")
                continue

        if not target_dir:
            self._log("Yazılabilir hedef dizin bulunamadı! Orijinal yol kullanılacak.", "WARN")
            return mdf_path, ldf_path

        # MDF kopyala
        new_mdf = os.path.join(target_dir, os.path.basename(mdf_path))
        if not os.path.exists(new_mdf) or \
                os.path.getsize(new_mdf) != os.path.getsize(mdf_path):
            self._log(f"MDF dosyası kopyalanıyor: {target_dir}")
            shutil.copy2(mdf_path, new_mdf)
            self._log(f"MDF kopyalandı: {new_mdf}", "SUCCESS")
        else:
            self._log(f"MDF zaten hedef konumda mevcut: {new_mdf}")

        # Dosya izinlerini herkese aç (SQL Server servisi okuyabilsin)
        try:
            import subprocess as sp
            sp.run(
                ["icacls", new_mdf, "/grant", "Everyone:(F)"],
                capture_output=True, timeout=10,
                creationflags=0x08000000  # CREATE_NO_WINDOW
            )
            self._log("MDF dosya izinleri güncellendi (Everyone:Full)")
        except Exception:
            pass

        # LDF kopyala
        new_ldf = None
        if ldf_path and os.path.exists(ldf_path):
            new_ldf = os.path.join(target_dir, os.path.basename(ldf_path))
            if not os.path.exists(new_ldf) or \
                    os.path.getsize(new_ldf) != os.path.getsize(ldf_path):
                self._log(f"LDF dosyası kopyalanıyor...")
                shutil.copy2(ldf_path, new_ldf)
                self._log(f"LDF kopyalandı: {new_ldf}", "SUCCESS")
            try:
                import subprocess as sp
                sp.run(
                    ["icacls", new_ldf, "/grant", "Everyone:(F)"],
                    capture_output=True, timeout=10,
                    creationflags=0x08000000
                )
            except Exception:
                pass

        return new_mdf, new_ldf

    def _get_sql_data_dir(self) -> Optional[str]:
        """SQL Server varsayılan DATA dizinini bulmayı dene."""
        try:
            conn = self._get_master_connection()
            cursor = conn.cursor()
            cursor.execute("""
                SELECT SERVERPROPERTY('InstanceDefaultDataPath')
            """)
            row = cursor.fetchone()
            cursor.close()
            conn.close()
            if row and row[0]:
                data_dir = str(row[0]).strip()
                if os.path.isdir(data_dir):
                    self._log(f"SQL Server DATA dizini: {data_dir}")
                    return data_dir
        except Exception:
            pass
        return None

    def detach_database(self) -> bool:
        """Bağlı veritabanını ayır (detach)."""
        if not self.attached_db_name:
            return True

        try:
            # Önce mevcut bağlantıyı kapat
            if self.connection:
                try:
                    self.connection.close()
                except Exception:
                    pass
                self.connection = None

            conn = self._get_master_connection()
            conn.autocommit = True
            cursor = conn.cursor()

            # Bağlantıları kes
            cursor.execute(f"""
                ALTER DATABASE [{self.attached_db_name}] SET SINGLE_USER WITH ROLLBACK IMMEDIATE;
            """)

            # Detach
            cursor.execute(f"""
                EXEC sp_detach_db @dbname = N'{self.attached_db_name}';
            """)

            self._log(f"Veritabanı ayrıldı: {self.attached_db_name}", "SUCCESS")
            self.attached_db_name = None
            cursor.close()
            conn.close()
            return True

        except Exception as e:
            self._log(f"Detach hatası: {e}", "ERROR")
            return False

    # ------------------------------------------------------------------ #
    #  Tablo İşlemleri
    # ------------------------------------------------------------------ #
    def get_tables(self) -> List[Dict[str, Any]]:
        """Veritabanındaki tüm tabloları listele."""
        if not self.connection:
            self._log("Veritabanı bağlantısı yok!", "ERROR")
            return []

        try:
            cursor = self.connection.cursor()
            cursor.execute("""
                SELECT
                    s.name AS schema_name,
                    t.name AS table_name,
                    p.rows AS row_count
                FROM sys.tables t
                INNER JOIN sys.schemas s ON t.schema_id = s.schema_id
                INNER JOIN sys.partitions p ON t.object_id = p.object_id AND p.index_id IN (0, 1)
                ORDER BY s.name, t.name
            """)

            tables = []
            for row in cursor.fetchall():
                tables.append({
                    "schema": row.schema_name,
                    "name": row.table_name,
                    "row_count": row.row_count,
                    "full_name": f"[{row.schema_name}].[{row.table_name}]"
                })

            self._log(f"{len(tables)} tablo bulundu.")
            cursor.close()
            return tables

        except Exception as e:
            self._log(f"Tablo listeleme hatası: {e}", "ERROR")
            return []

    def get_table_data(self, schema: str, table_name: str) -> Tuple[List[str], List[Tuple]]:
        """Belirtilen tablonun tüm verilerini çek. (kolon_isimleri, satırlar) döndürür."""
        if not self.connection:
            return [], []

        try:
            cursor = self.connection.cursor()
            cursor.execute(f"SELECT * FROM [{schema}].[{table_name}]")
            columns = [desc[0] for desc in cursor.description]
            rows = cursor.fetchall()
            cursor.close()
            return columns, rows

        except Exception as e:
            self._log(f"Veri çekme hatası ({schema}.{table_name}): {e}", "ERROR")
            return [], []

    def get_table_row_count(self, schema: str, table_name: str) -> int:
        """Belirtilen tablodaki satır sayısını döndür."""
        if not self.connection:
            return 0
        try:
            cursor = self.connection.cursor()
            cursor.execute(f"SELECT COUNT(*) FROM [{schema}].[{table_name}]")
            count = cursor.fetchone()[0]
            cursor.close()
            return count
        except Exception:
            return 0

    # ------------------------------------------------------------------ #
    #  Yardımcı Bağlantı Metodları
    # ------------------------------------------------------------------ #
    def _get_master_connection(self) -> pyodbc.Connection:
        """master veritabanına bağlan."""
        trust_cert = ""
        if "18" in (self.driver or ""):
            trust_cert = "TrustServerCertificate=yes;"

        conn_str = (
            f"DRIVER={{{self.driver}}};"
            f"SERVER={self.server_instance};"
            f"DATABASE=master;"
            f"Trusted_Connection=yes;"
            f"{trust_cert}"
        )
        return pyodbc.connect(conn_str)

    def _get_db_connection(self, db_name: str) -> pyodbc.Connection:
        """Belirtilen veritabanına bağlan."""
        trust_cert = ""
        if "18" in (self.driver or ""):
            trust_cert = "TrustServerCertificate=yes;"

        conn_str = (
            f"DRIVER={{{self.driver}}};"
            f"SERVER={self.server_instance};"
            f"DATABASE={db_name};"
            f"Trusted_Connection=yes;"
            f"{trust_cert}"
        )
        return pyodbc.connect(conn_str)

    # ------------------------------------------------------------------ #
    #  Temizlik
    # ------------------------------------------------------------------ #
    def cleanup(self):
        """Tüm bağlantıları kapat ve veritabanını ayır."""
        self.detach_database()
        if self.connection:
            try:
                self.connection.close()
            except Exception:
                pass
            self.connection = None

    def __del__(self):
        self.cleanup()
