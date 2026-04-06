# 🧹 CSV / Excel Cleaner

A fast, modern desktop tool to clean CSV and Excel data files — built with Python + PyQt5.

---

## ✨ Features

| Feature | Details |
|---|---|
| File Upload | CSV (.csv) and Excel (.xlsx / .xls) |
| Drag & Drop | Drop files directly onto the window |
| Data Preview | First 20 rows shown in a table |
| Remove Duplicates | Drop exact duplicate rows |
| Trim Whitespace | Strip leading/trailing spaces |
| Case Conversion | UPPERCASE / lowercase / Title Case |
| Remove Empty Rows | Delete rows where all values are blank |
| Remove Empty Columns | Delete columns where all values are blank |
| Column Selection | Apply cleaning to specific columns only |
| Export | Save cleaned file as CSV or Excel |
| Dark / Light Mode | Toggle with the button in the header |

---

## 🖥 Requirements

- Python 3.8+
- pip

---

## 🚀 Installation

```bash
# 1. Clone or unzip the project
cd csv_excel_cleaner

# 2. Install dependencies
pip install -r requirements.txt

# 3. Run
python main.py
```

---

## 📦 Build Windows .exe with PyInstaller

```bash
# One-file executable (no console window)
pyinstaller --onefile --windowed --name "CSV_Excel_Cleaner" main.py

# The .exe will appear in the dist/ folder
```

### With icon (optional)
Place your icon at `assets/icons/app.ico`, then:
```bash
pyinstaller --onefile --windowed --icon=assets/icons/app.ico --name "CSV_Excel_Cleaner" main.py
```

---

## 📁 Project Structure

```
csv_excel_cleaner/
├── main.py                 # App entry point
├── ui/
│   ├── main_window.py      # GUI layout + logic
│   └── styles.css          # Dark theme stylesheet
├── core/
│   ├── cleaner.py          # All cleaning functions
│   └── file_handler.py     # File load/save utilities
├── assets/
│   └── icons/              # (Place app.ico here)
├── requirements.txt
└── README.md
```

---

## 🔧 Usage

1. **Upload File** — click the button or drag & drop a CSV/Excel file
2. **Choose Options** — tick the cleaning operations you want
3. **Select Columns** — (optional) pick specific columns; leave blank for all
4. **Clean Data** — click the green button; preview updates instantly
5. **Export** — save as CSV or Excel to your chosen location

---

## 🛠 Core Functions (core/cleaner.py)

| Function | Description |
|---|---|
| `remove_duplicates(df, columns)` | Drop duplicate rows |
| `trim_whitespace(df, columns)` | Strip spaces from strings |
| `convert_case(df, mode, columns)` | upper / lower / title |
| `remove_empty_rows(df)` | Delete all-blank rows |
| `remove_empty_columns(df)` | Delete all-blank columns |
| `apply_cleaning(df, options, columns)` | Run all selected operations |

---

## 📄 License

MIT — free to use and modify.
