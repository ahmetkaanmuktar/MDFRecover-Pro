# MDFRecover Pro

SQL Server MDF dosyalarindan veri kurtarma ve Excel/CSV/PDF export araci.

---

## Ne Yapar?

Elinizdeki `.mdf` dosyasini SQL Server'a baglar, icindeki tablolari listeler, sectiginiz tablolari **Excel**, **CSV** veya **PDF** olarak disari aktarir.

---

## Gereksinimler

Uygulamayi calistirmadan once bilgisayarinizda su 3 sey yuklu olmali:

1. **Python 3.9+**
2. **SQL Server Express**
3. **ODBC Driver 17 veya 18**

Asagida hepsinin kurulumu anlatiliyor.

---

## Adim 1: Python Kur

1. [python.org/downloads](https://www.python.org/downloads/) adresine git
2. **Download Python** butonuna tikla
3. Kurulumda **"Add Python to PATH"** kutusunu MUTLAKA isaretle
4. Install Now tikla

Kontrol etmek icin CMD ac ve yaz:
```
python --version
```

---

## Adim 2: SQL Server Express Kur

1. Google'a yaz: **SQL Server Express download**
2. Microsoft sayfasindan **SQL Server 2022 Express** indir (`SQLEXPR_x64_ENU.exe`)
3. Dosyayi ac
4. **Basic (Temel)** sec
5. **Install** tikla
6. Kurulum bitene kadar bekle

> Kurulum bitince SQL Server Express otomatik olarak `localhost\SQLEXPRESS` adresinde calisir.

---

## Adim 3: SSMS Kur (Opsiyonel ama Onerilen)

SSMS = SQL Server Management Studio. Veritabanini goruntulemek icin gerekir.

1. Google'a yaz: **SSMS download**
2. Microsoft sayfasindan **SSMS-Setup-ENU.exe** indir
3. Kur: Next > Next > Install

### SSMS ile Baglanti:

1. SSMS ac
2. Baglanti ekrani gelir:
   - **Server type:** Database Engine
   - **Server name:** `localhost\SQLEXPRESS`
   - **Authentication:** Windows Authentication
3. **Trust server certificate** kutusunu isaretle
4. **Connect** tikla

---

## Adim 4: ODBC Driver Kur

1. [ODBC Driver indirme sayfasi](https://learn.microsoft.com/en-us/sql/connect/odbc/download-odbc-driver-for-sql-server) adresine git
2. **ODBC Driver 18 for SQL Server** Windows versiyonunu indir
3. Kur: Next > Next > Install

---

## Adim 5: Uygulamayi Indir ve Calistir

### GitHub'dan Indirme:

**ZIP ile (kolay yol):**
1. Bu sayfadaki yesil **Code** butonuna tikla
2. **Download ZIP** sec
3. ZIP dosyasini bir klasore cikar

**Git ile:**
```
git clone https://github.com/ahmetkaanmuktar/MDFRecover-Pro.git
```

### Calistirma:

Klasoru ac, **`start.bat`** dosyasina cift tikla. Bu kadar.

> Ilk seferde otomatik olarak sanal ortam olusturur ve bagimliliklari yukler.
> Sonraki acilislarda direkt uygulama acilir.

---

## Kullanim

1. **Gozat** ile `.mdf` dosyanizi secin (veya surukle birak)
2. **Tara** butonuna basin → SQL Server otomatik bulunur
3. **Bagla** basin → Tablolar listelenir
4. Tablolarinizi secin, format secin (CSV / Excel / PDF)
5. **Export Et** basin
6. Bitti. Cikti klasorunu acip dosyalarinizi gorun.

---

## EXE Olusturma

Tek basina calisan `.exe` dosyasi olusturmak icin `build.bat` calistirin.

Cikti: `dist/MDFRecover Pro.exe`

---

## Proje Yapisi

```
MDFRecover-Pro/
├── start.bat          ← Cift tikla, uygulama acilir
├── build.bat          ← EXE olusturur
├── main.py
├── requirements.txt
├── core/
│   ├── sql_manager.py
│   └── exporter.py
└── ui/
    ├── main_window.py
    └── styles.py
```

---

## Sikca Sorulan Sorular

**SQL Server bulunamiyor?**
→ `services.msc` ac, SQL Server servisinin calistigini kontrol et.

**MDF baglanmiyor?**
→ Dosyayi `C:\Temp\` klasorune kopyala ve oradan sec.

**LDF dosyasi lazim mi?**
→ Hayir. Sadece MDF yeterli, LDF otomatik olusturulur.

---

MIT License
