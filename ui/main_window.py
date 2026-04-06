"""
ui/main_window.py
Main application window — layout, widgets, signal connections,
drag-and-drop support, and integration with core logic.
"""

import os
import pandas as pd
from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QPushButton, QLabel, QFileDialog, QTableWidget,
    QTableWidgetItem, QCheckBox, QComboBox, QProgressBar,
    QListWidget, QListWidgetItem, QGroupBox, QMessageBox,
    QSplitter, QFrame, QSizePolicy, QAbstractItemView,
    QStatusBar, QScrollArea, QSpacerItem
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QMimeData, QSize
from PyQt5.QtGui import QFont, QColor, QDragEnterEvent, QDropEvent, QIcon, QPalette

from core.file_handler import load_file, get_file_info, save_file
from core.cleaner import apply_cleaning


# ─────────────────────────────────────────────
# Background worker thread for cleaning
# ─────────────────────────────────────────────
class CleanWorker(QThread):
    finished = pyqtSignal(object)   # emits cleaned DataFrame
    error    = pyqtSignal(str)      # emits error message

    def __init__(self, df, options, columns):
        super().__init__()
        self.df      = df
        self.options = options
        self.columns = columns

    def run(self):
        try:
            cleaned = apply_cleaning(self.df, self.options, self.columns)
            self.finished.emit(cleaned)
        except Exception as e:
            self.error.emit(str(e))


# ─────────────────────────────────────────────
# Main Window
# ─────────────────────────────────────────────
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.df          = None   # original DataFrame
        self.cleaned_df  = None   # cleaned DataFrame
        self.filepath    = None   # path of loaded file
        self.worker      = None   # background thread

        self.setWindowTitle("CSV / Excel Cleaner")
        self.setMinimumSize(1100, 720)
        self.setAcceptDrops(True)   # enable drag & drop on window

        self._build_ui()
        self._apply_dark_palette()

    # ── UI Construction ──────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Header bar
        root.addWidget(self._make_header())

        # Body splitter (left panel | right preview)
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(2)
        splitter.addWidget(self._make_left_panel())
        splitter.addWidget(self._make_right_panel())
        splitter.setSizes([320, 780])
        root.addWidget(splitter, 1)

        # Bottom bar
        root.addWidget(self._make_bottom_bar())

        # Status bar
        self.status = QStatusBar()
        self.status.setObjectName("statusBar")
        self.setStatusBar(self.status)
        self.status.showMessage("Ready — drag a file here or click Upload File")

    def _make_header(self):
        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(64)
        hl = QHBoxLayout(header)
        hl.setContentsMargins(24, 0, 24, 0)

        icon_lbl = QLabel("🧹")
        icon_lbl.setFont(QFont("Segoe UI Emoji", 22))

        title = QLabel("CSV / Excel Cleaner")
        title.setObjectName("headerTitle")
        title.setFont(QFont("Segoe UI", 16, QFont.Bold))

        subtitle = QLabel("Clean, deduplicate & format your data files")
        subtitle.setObjectName("headerSubtitle")
        subtitle.setFont(QFont("Segoe UI", 9))

        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        title_box.addWidget(title)
        title_box.addWidget(subtitle)

        hl.addWidget(icon_lbl)
        hl.addSpacing(10)
        hl.addLayout(title_box)
        hl.addStretch()

        # Dark mode toggle
        self.dark_btn = QPushButton("☀ Light Mode")
        self.dark_btn.setObjectName("toggleBtn")
        self.dark_btn.setCheckable(True)
        self.dark_btn.setChecked(True)
        self.dark_btn.clicked.connect(self._toggle_theme)
        hl.addWidget(self.dark_btn)
        self._dark_mode = True

        return header

    def _make_left_panel(self):
        panel = QFrame()
        panel.setObjectName("leftPanel")
        panel.setMinimumWidth(280)
        panel.setMaximumWidth(360)
        vl = QVBoxLayout(panel)
        vl.setContentsMargins(16, 16, 16, 16)
        vl.setSpacing(12)

        # Upload button
        self.upload_btn = QPushButton("⬆  Upload File")
        self.upload_btn.setObjectName("primaryBtn")
        self.upload_btn.setMinimumHeight(44)
        self.upload_btn.clicked.connect(self._upload_file)
        vl.addWidget(self.upload_btn)

        # Drop zone
        drop_lbl = QLabel("— or drag & drop a file here —")
        drop_lbl.setObjectName("dropHint")
        drop_lbl.setAlignment(Qt.AlignCenter)
        drop_lbl.setFont(QFont("Segoe UI", 8))
        vl.addWidget(drop_lbl)

        # File info box
        self.info_box = QGroupBox("File Info")
        self.info_box.setObjectName("infoBox")
        il = QVBoxLayout(self.info_box)
        self.lbl_name = QLabel("No file loaded")
        self.lbl_rows = QLabel("")
        self.lbl_cols = QLabel("")
        self.lbl_size = QLabel("")
        for lbl in (self.lbl_name, self.lbl_rows, self.lbl_cols, self.lbl_size):
            lbl.setFont(QFont("Segoe UI", 9))
            lbl.setWordWrap(True)
            il.addWidget(lbl)
        vl.addWidget(self.info_box)

        # ── Cleaning Options ──────────────────────────────────
        opts_box = QGroupBox("Cleaning Options")
        opts_box.setObjectName("optsBox")
        ol = QVBoxLayout(opts_box)
        ol.setSpacing(8)

        self.chk_dupes      = QCheckBox("Remove duplicate rows")
        self.chk_trim       = QCheckBox("Trim whitespace")
        self.chk_empty_rows = QCheckBox("Remove empty rows")
        self.chk_empty_cols = QCheckBox("Remove empty columns")

        for chk in (self.chk_dupes, self.chk_trim, self.chk_empty_rows, self.chk_empty_cols):
            chk.setFont(QFont("Segoe UI", 9))
            chk.setChecked(True)
            ol.addWidget(chk)

        # Case conversion
        case_row = QHBoxLayout()
        case_lbl = QLabel("Text case:")
        case_lbl.setFont(QFont("Segoe UI", 9))
        self.combo_case = QComboBox()
        self.combo_case.addItems(["— No change —", "UPPERCASE", "lowercase", "Title Case"])
        self.combo_case.setFont(QFont("Segoe UI", 9))
        case_row.addWidget(case_lbl)
        case_row.addWidget(self.combo_case, 1)
        ol.addLayout(case_row)

        vl.addWidget(opts_box)

        # ── Column Selection ──────────────────────────────────
        col_box = QGroupBox("Column Selection (optional)")
        col_box.setObjectName("colBox")
        cl = QVBoxLayout(col_box)
        hint = QLabel("Leave empty to clean all columns")
        hint.setFont(QFont("Segoe UI", 8))
        hint.setObjectName("dropHint")
        cl.addWidget(hint)

        self.col_list = QListWidget()
        self.col_list.setSelectionMode(QAbstractItemView.MultiSelection)
        self.col_list.setFont(QFont("Segoe UI", 9))
        self.col_list.setMaximumHeight(140)
        cl.addWidget(self.col_list)

        self.btn_clear_sel = QPushButton("Clear Selection")
        self.btn_clear_sel.setObjectName("secondaryBtn")
        self.btn_clear_sel.clicked.connect(self.col_list.clearSelection)
        cl.addWidget(self.btn_clear_sel)

        vl.addWidget(col_box)
        vl.addStretch()

        return panel

    def _make_right_panel(self):
        panel = QFrame()
        panel.setObjectName("rightPanel")
        vl = QVBoxLayout(panel)
        vl.setContentsMargins(16, 16, 16, 16)
        vl.setSpacing(10)

        # Preview label + row count
        row1 = QHBoxLayout()
        preview_lbl = QLabel("Data Preview")
        preview_lbl.setObjectName("sectionLabel")
        preview_lbl.setFont(QFont("Segoe UI", 11, QFont.Bold))
        self.lbl_preview_count = QLabel("")
        self.lbl_preview_count.setFont(QFont("Segoe UI", 9))
        self.lbl_preview_count.setObjectName("dropHint")
        row1.addWidget(preview_lbl)
        row1.addStretch()
        row1.addWidget(self.lbl_preview_count)
        vl.addLayout(row1)

        # Table widget for preview
        self.table = QTableWidget()
        self.table.setObjectName("previewTable")
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setAlternatingRowColors(True)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setDefaultSectionSize(28)
        self.table.setFont(QFont("Segoe UI", 9))
        vl.addWidget(self.table, 1)

        # Progress bar (hidden by default)
        self.progress = QProgressBar()
        self.progress.setObjectName("progressBar")
        self.progress.setRange(0, 0)   # indeterminate
        self.progress.setFixedHeight(6)
        self.progress.hide()
        vl.addWidget(self.progress)

        return panel

    def _make_bottom_bar(self):
        bar = QFrame()
        bar.setObjectName("bottomBar")
        bar.setFixedHeight(60)
        hl = QHBoxLayout(bar)
        hl.setContentsMargins(24, 8, 24, 8)
        hl.setSpacing(12)

        self.clean_btn = QPushButton("✦  Clean Data")
        self.clean_btn.setObjectName("cleanBtn")
        self.clean_btn.setMinimumHeight(42)
        self.clean_btn.setMinimumWidth(180)
        self.clean_btn.setEnabled(False)
        self.clean_btn.clicked.connect(self._clean_data)

        self.export_csv_btn  = QPushButton("⬇  Export CSV")
        self.export_xlsx_btn = QPushButton("⬇  Export Excel")
        for btn in (self.export_csv_btn, self.export_xlsx_btn):
            btn.setObjectName("exportBtn")
            btn.setMinimumHeight(42)
            btn.setEnabled(False)

        self.export_csv_btn.clicked.connect(lambda: self._export("csv"))
        self.export_xlsx_btn.clicked.connect(lambda: self._export("xlsx"))

        self.lbl_stats = QLabel("")
        self.lbl_stats.setFont(QFont("Segoe UI", 9))
        self.lbl_stats.setObjectName("dropHint")

        hl.addWidget(self.clean_btn)
        hl.addStretch()
        hl.addWidget(self.lbl_stats)
        hl.addStretch()
        hl.addWidget(self.export_csv_btn)
        hl.addWidget(self.export_xlsx_btn)

        return bar

    # ── Theme ─────────────────────────────────────────────────
    def _apply_dark_palette(self):
        try:
            with open("ui/styles.css", "r") as f:
                css = f.read()
            self.setStyleSheet(css)
        except FileNotFoundError:
            pass

    def _toggle_theme(self):
        self._dark_mode = not self._dark_mode
        if self._dark_mode:
            self.dark_btn.setText("☀ Light Mode")
            self._apply_dark_palette()
        else:
            self.dark_btn.setText("🌙 Dark Mode")
            self.setStyleSheet(self._light_css())

    def _light_css(self):
        return """
        QMainWindow, QWidget { background: #f0f2f5; color: #1a1a2e; }
        #header { background: #ffffff; border-bottom: 1px solid #d0d5dd; }
        #headerTitle { color: #1a1a2e; }
        #headerSubtitle { color: #667085; }
        #leftPanel { background: #ffffff; border-right: 1px solid #d0d5dd; }
        #rightPanel { background: #f8fafc; }
        #bottomBar { background: #ffffff; border-top: 1px solid #d0d5dd; }
        QPushButton#primaryBtn { background:#2563eb; color:white; border:none; border-radius:8px; padding:6px 16px; }
        QPushButton#primaryBtn:hover { background:#1d4ed8; }
        QPushButton#cleanBtn { background:#059669; color:white; border:none; border-radius:8px; padding:8px 24px; font-weight:bold; font-size:13px; }
        QPushButton#cleanBtn:hover { background:#047857; }
        QPushButton#cleanBtn:disabled { background:#9ca3af; }
        QPushButton#exportBtn { background:#2563eb; color:white; border:none; border-radius:8px; padding:6px 14px; }
        QPushButton#exportBtn:hover { background:#1d4ed8; }
        QPushButton#exportBtn:disabled { background:#9ca3af; }
        QPushButton#secondaryBtn { background:#e5e7eb; color:#374151; border:none; border-radius:6px; padding:4px 10px; }
        QPushButton#toggleBtn { background:transparent; border:1px solid #d0d5dd; border-radius:6px; padding:4px 12px; color:#374151; }
        QGroupBox { border:1px solid #d0d5dd; border-radius:8px; margin-top:8px; padding-top:8px; background:#fff; }
        QGroupBox::title { subcontrol-origin:margin; left:10px; color:#374151; font-weight:bold; }
        QTableWidget { background:#ffffff; border:1px solid #d0d5dd; border-radius:6px; gridline-color:#e5e7eb; }
        QHeaderView::section { background:#f3f4f6; color:#374151; border:none; border-bottom:1px solid #d0d5dd; padding:4px 8px; }
        QTableWidget::item:alternate { background:#f9fafb; }
        QListWidget { background:#f9fafb; border:1px solid #d0d5dd; border-radius:6px; }
        QListWidget::item:selected { background:#2563eb; color:white; border-radius:4px; }
        QComboBox { background:#f9fafb; border:1px solid #d0d5dd; border-radius:6px; padding:4px 8px; }
        QCheckBox { color:#374151; }
        #dropHint { color:#9ca3af; }
        #sectionLabel { color:#1a1a2e; }
        QStatusBar { background:#ffffff; color:#667085; border-top:1px solid #d0d5dd; }
        """

    # ── File Loading ─────────────────────────────────────────────
    def _upload_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open CSV or Excel File", "",
            "Data Files (*.csv *.xlsx *.xls);;CSV (*.csv);;Excel (*.xlsx *.xls)"
        )
        if path:
            self._load_file(path)

    def _load_file(self, path: str):
        try:
            self.df = load_file(path)
            self.filepath = path
            self.cleaned_df = None
            info = get_file_info(self.df, path)

            # Update info labels
            self.lbl_name.setText(f"📄 {info['name']}")
            self.lbl_name.setFont(QFont("Segoe UI", 9, QFont.Bold))
            self.lbl_rows.setText(f"Rows:    {info['rows']:,}")
            self.lbl_cols.setText(f"Columns: {info['columns']}")
            self.lbl_size.setText(f"Size:    {info['size']}")

            # Populate column list
            self.col_list.clear()
            for col in info["column_names"]:
                item = QListWidgetItem(str(col))
                self.col_list.addItem(item)

            # Show preview
            self._show_preview(self.df)

            # Enable clean button
            self.clean_btn.setEnabled(True)
            self.export_csv_btn.setEnabled(False)
            self.export_xlsx_btn.setEnabled(False)
            self.lbl_stats.setText("")

            self.status.showMessage(f"Loaded: {info['name']}  —  {info['rows']:,} rows × {info['columns']} columns")

        except Exception as e:
            QMessageBox.critical(self, "File Load Error", str(e))
            self.status.showMessage("Error loading file.")

    def _show_preview(self, df: pd.DataFrame, max_rows: int = 20):
        preview = df.head(max_rows)
        self.table.clear()
        self.table.setRowCount(len(preview))
        self.table.setColumnCount(len(preview.columns))
        self.table.setHorizontalHeaderLabels([str(c) for c in preview.columns])

        for r, (_, row) in enumerate(preview.iterrows()):
            for c, val in enumerate(row):
                cell = QTableWidgetItem(str(val) if pd.notna(val) else "")
                cell.setTextAlignment(Qt.AlignVCenter | Qt.AlignLeft)
                self.table.setItem(r, c, cell)

        self.table.resizeColumnsToContents()
        total = len(df)
        shown = len(preview)
        self.lbl_preview_count.setText(
            f"Showing {shown} of {total:,} rows"
            if total > shown else f"{total:,} rows"
        )

    # ── Drag & Drop ───────────────────────────────────────────────
    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls and urls[0].toLocalFile().lower().endswith((".csv", ".xlsx", ".xls")):
                event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            self._load_file(path)

    # ── Cleaning ──────────────────────────────────────────────────
    def _get_selected_columns(self):
        selected = [item.text() for item in self.col_list.selectedItems()]
        return selected if selected else None

    def _clean_data(self):
        if self.df is None:
            return

        # Build options dict
        case_map = {
            "UPPERCASE": "upper",
            "lowercase": "lower",
            "Title Case": "title",
        }
        case_text = self.combo_case.currentText()
        options = {
            "remove_duplicates":  self.chk_dupes.isChecked(),
            "trim_whitespace":    self.chk_trim.isChecked(),
            "case_mode":          case_map.get(case_text),
            "remove_empty_rows":  self.chk_empty_rows.isChecked(),
            "remove_empty_columns": self.chk_empty_cols.isChecked(),
        }

        columns = self._get_selected_columns()

        # Start worker thread
        self.clean_btn.setEnabled(False)
        self.progress.show()
        self.status.showMessage("Cleaning data…")

        self.worker = CleanWorker(self.df, options, columns)
        self.worker.finished.connect(self._on_clean_done)
        self.worker.error.connect(self._on_clean_error)
        self.worker.start()

    def _on_clean_done(self, cleaned_df: pd.DataFrame):
        self.cleaned_df = cleaned_df
        self.progress.hide()
        self.clean_btn.setEnabled(True)

        rows_removed = len(self.df) - len(cleaned_df)
        cols_removed = len(self.df.columns) - len(cleaned_df.columns)

        stats = []
        if rows_removed:
            stats.append(f"−{rows_removed} rows")
        if cols_removed:
            stats.append(f"−{cols_removed} cols")
        if not stats:
            stats = ["No changes needed ✓"]

        self.lbl_stats.setText("  |  ".join(stats))
        self._show_preview(cleaned_df)

        self.export_csv_btn.setEnabled(True)
        self.export_xlsx_btn.setEnabled(True)
        self.status.showMessage(
            f"Done! {len(cleaned_df):,} rows × {len(cleaned_df.columns)} columns  —  {', '.join(stats)}"
        )

    def _on_clean_error(self, msg: str):
        self.progress.hide()
        self.clean_btn.setEnabled(True)
        QMessageBox.critical(self, "Cleaning Error", msg)
        self.status.showMessage("Cleaning failed.")

    # ── Export ────────────────────────────────────────────────────
    def _export(self, fmt: str):
        if self.cleaned_df is None:
            QMessageBox.warning(self, "No Data", "Please clean the data first.")
            return

        ext_label = "CSV Files (*.csv)" if fmt == "csv" else "Excel Files (*.xlsx)"
        default_ext = ".csv" if fmt == "csv" else ".xlsx"

        default_name = ""
        if self.filepath:
            base = os.path.splitext(os.path.basename(self.filepath))[0]
            default_name = f"{base}_cleaned{default_ext}"

        path, _ = QFileDialog.getSaveFileName(
            self, "Save Cleaned File", default_name, ext_label
        )
        if not path:
            return

        # Ensure correct extension
        if not path.endswith(default_ext):
            path += default_ext

        try:
            save_file(self.cleaned_df, path)
            QMessageBox.information(
                self, "Export Successful",
                f"File saved to:\n{path}"
            )
            self.status.showMessage(f"Exported → {path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Error", str(e))
            self.status.showMessage("Export failed.")

    # ── Dark Palette Fallback ──────────────────────────────────────
    def _apply_dark_palette(self):
        try:
            with open("ui/styles.css", "r") as f:
                self.setStyleSheet(f.read())
        except FileNotFoundError:
            # Inline fallback dark stylesheet
            self.setStyleSheet(self._dark_css())

    def _dark_css(self):
        return """
        QMainWindow, QWidget { background: #0f1117; color: #e2e8f0; }
        #header { background: #1a1d27; border-bottom: 1px solid #2d3148; }
        #headerTitle { color: #f1f5f9; font-size: 16px; }
        #headerSubtitle { color: #64748b; }
        #leftPanel { background: #13161f; border-right: 1px solid #1e2235; }
        #rightPanel { background: #0f1117; }
        #bottomBar { background: #13161f; border-top: 1px solid #1e2235; }
        QGroupBox { border: 1px solid #2d3148; border-radius: 8px; margin-top: 8px;
                    padding-top: 10px; background: #1a1d27; color: #94a3b8; }
        QGroupBox::title { subcontrol-origin: margin; left: 10px; color: #7c86b0; font-weight: bold; }
        QPushButton#primaryBtn { background: #3b4fd8; color: white; border: none;
                                  border-radius: 8px; padding: 6px 16px; font-size: 12px; }
        QPushButton#primaryBtn:hover { background: #4f63e8; }
        QPushButton#cleanBtn { background: #10b981; color: white; border: none;
                                border-radius: 8px; padding: 8px 28px;
                                font-weight: bold; font-size: 13px; }
        QPushButton#cleanBtn:hover { background: #059669; }
        QPushButton#cleanBtn:disabled { background: #334155; color: #64748b; }
        QPushButton#exportBtn { background: #3b4fd8; color: white; border: none;
                                  border-radius: 8px; padding: 6px 14px; font-size: 12px; }
        QPushButton#exportBtn:hover { background: #4f63e8; }
        QPushButton#exportBtn:disabled { background: #334155; color: #64748b; }
        QPushButton#secondaryBtn { background: #1e2235; color: #94a3b8; border: 1px solid #2d3148;
                                    border-radius: 6px; padding: 4px 10px; }
        QPushButton#secondaryBtn:hover { background: #252a3d; }
        QPushButton#toggleBtn { background: transparent; border: 1px solid #2d3148;
                                  border-radius: 6px; padding: 4px 12px; color: #94a3b8; }
        QPushButton#toggleBtn:hover { background: #1e2235; }
        QTableWidget { background: #13161f; border: 1px solid #1e2235; border-radius: 6px;
                        gridline-color: #1e2235; color: #e2e8f0; }
        QTableWidget::item { padding: 2px 6px; }
        QTableWidget::item:alternate { background: #1a1d27; }
        QTableWidget::item:selected { background: #3b4fd8; color: white; }
        QHeaderView::section { background: #1a1d27; color: #7c86b0; border: none;
                                border-bottom: 1px solid #2d3148; padding: 4px 8px; font-weight: bold; }
        QListWidget { background: #1a1d27; border: 1px solid #2d3148; border-radius: 6px; color: #e2e8f0; }
        QListWidget::item { padding: 4px 8px; }
        QListWidget::item:hover { background: #252a3d; }
        QListWidget::item:selected { background: #3b4fd8; color: white; border-radius: 4px; }
        QComboBox { background: #1a1d27; border: 1px solid #2d3148; border-radius: 6px;
                    padding: 4px 8px; color: #e2e8f0; }
        QComboBox::drop-down { border: none; }
        QComboBox QAbstractItemView { background: #1a1d27; border: 1px solid #2d3148; color: #e2e8f0; }
        QCheckBox { color: #cbd5e1; spacing: 8px; }
        QCheckBox::indicator { width: 16px; height: 16px; border: 2px solid #3b4fd8; border-radius: 3px; }
        QCheckBox::indicator:checked { background: #3b4fd8; }
        QScrollBar:vertical { background: #1a1d27; width: 8px; border-radius: 4px; }
        QScrollBar::handle:vertical { background: #2d3148; border-radius: 4px; }
        #dropHint { color: #4a5568; }
        #sectionLabel { color: #e2e8f0; }
        QStatusBar { background: #13161f; color: #64748b; border-top: 1px solid #1e2235; font-size: 11px; }
        QProgressBar { background: #1a1d27; border: none; border-radius: 3px; }
        QProgressBar::chunk { background: #3b4fd8; border-radius: 3px; }
        QSplitter::handle { background: #1e2235; }
        """
