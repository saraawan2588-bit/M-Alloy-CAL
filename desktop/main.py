"""Offline PySide6 desktop application for M-Alloy-CAL.

The desktop UI calls the same root-level calculation engine as the Streamlit
edition. All calculation inputs and reference data are local; no network
connection is needed to calculate or export a report.
"""
from __future__ import annotations

import ctypes
import json
import math
import re
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QIcon, QPalette
from PySide6.QtWidgets import (
    QApplication, QComboBox, QDoubleSpinBox, QFileDialog, QFrame,
    QHBoxLayout, QHeaderView, QLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QMessageBox, QPushButton, QScrollArea,
    QStackedWidget, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
    QInputDialog,
)

from calculator import CalculationError, calculate_blend, calculate_blend_actual

APP_NAME = "M-Alloy-CAL"
APP_VERSION = "0.2.1"
ELEMENT_SYMBOLS = (
    "H He Li Be B C N O F Ne Na Mg Al Si P S Cl Ar K Ca Sc Ti V Cr Mn Fe Co Ni Cu Zn "
    "Ga Ge As Se Br Kr Rb Sr Y Zr Nb Mo Tc Ru Rh Pd Ag Cd In Sn Sb Te I Xe Cs Ba La Ce "
    "Pr Nd Pm Sm Eu Gd Tb Dy Ho Er Tm Yb Lu Hf Ta W Re Os Ir Pt Au Hg Tl Pb Bi Po At Rn "
    "Fr Ra Ac Th Pa U Np Pu Am Cm Bk Cf Es Fm Md No Lr Rf Db Sg Bh Hs Mt Ds Rg Cn Nh Fl "
    "Mc Lv Ts Og"
).split()


def resource_path(relative: str) -> Path:
    """Resolve a resource in development and in a PyInstaller one-file bundle."""
    bundle_root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return bundle_root / relative


def load_alloy_database() -> dict[str, Any]:
    path = resource_path("data/aluminium_cast_alloys.json")
    with path.open("r", encoding="utf-8") as stream:
        data = json.load(stream)
    if not isinstance(data.get("alloys"), list):
        raise ValueError("The bundled alloy database has no valid 'alloys' list.")
    return data


def load_wrought_alloy_database() -> dict[str, Any]:
    path = resource_path("data/aluminium_wrought_alloys.json")
    with path.open("r", encoding="utf-8") as stream:
        data = json.load(stream)
    if not isinstance(data.get("alloys"), list):
        raise ValueError("The bundled wrought aluminium database has no valid 'alloys' list.")
    return data


def number_from_cell(table: QTableWidget, row: int, column: int, label: str) -> float:
    item = table.item(row, column)
    raw = item.text().strip() if item else ""
    if not raw:
        raise ValueError(f"Enter a value for {label}.")
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError(f"{label} must be a numeric value.") from exc
    if not math.isfinite(value):
        raise ValueError(f"{label} must be a finite number.")
    return value


class StatCard(QFrame):
    def __init__(self, heading: str, value: str, detail: str = "") -> None:
        super().__init__()
        self.setObjectName("statCard")
        layout = QVBoxLayout(self)
        title = QLabel(heading)
        title.setObjectName("muted")
        number = QLabel(value)
        number.setObjectName("statValue")
        note = QLabel(detail)
        note.setObjectName("muted")
        layout.addWidget(title)
        layout.addWidget(number)
        layout.addWidget(note)


class CalculatorPage(QWidget):
    """Editable multi-element charge worksheet backed by calculator.py."""

    def __init__(self, database: dict[str, Any], parent: "MainWindow") -> None:
        super().__init__(parent)
        self.database = database
        self.main_window = parent
        self.last_saved: dict[str, Any] | None = None
        self._building = False
        self._build_ui()
        self._load_grade(0)
        self._refresh_actual_controls()

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(30, 24, 30, 26)
        outer.setSpacing(12)

        heading = QLabel("Foundry charge calculator")
        heading.setObjectName("pageTitle")
        intro = QLabel(
            "Build a multi-element charge from base metal and supplier-assayed master alloys. "
            "All compositions are entered in wt.% and all masses are in g."
        )
        intro.setWordWrap(True)
        intro.setObjectName("muted")
        outer.addWidget(heading)
        outer.addWidget(intro)

        setup = QFrame()
        setup.setObjectName("panel")
        setup_layout = QVBoxLayout(setup)
        top = QHBoxLayout()
        self.grade_combo = QComboBox()
        self.grade_combo.setMinimumWidth(210)
        self.grade_combo.addItem("Custom / unlisted alloy", None)
        for alloy in self.database["alloys"]:
            self.grade_combo.addItem(
                f'{alloy.get("designation", "Unspecified")} · {alloy.get("family", "")}',
                alloy,
            )
        self.grade_combo.currentIndexChanged.connect(self._on_grade_changed)
        self.grade_combo.currentIndexChanged.connect(self._invalidate_result)
        top.addWidget(QLabel("Reference grade"))
        top.addWidget(self.grade_combo, 2)

        self.route_combo = QComboBox()
        self.route_combo.addItem("Not specified")
        self.route_combo.currentTextChanged.connect(self._invalidate_result)
        top.addWidget(QLabel("Product route"))
        top.addWidget(self.route_combo, 2)
        setup_layout.addLayout(top)

        mode_row = QHBoxLayout()
        self.composition_mode = QComboBox()
        self.composition_mode.addItems(["Registered grade target", "Custom / modified target"])
        self.composition_mode.currentIndexChanged.connect(self._refresh_grade_notice)
        self.composition_mode.currentIndexChanged.connect(self._invalidate_result)
        self.basis_combo = QComboBox()
        self.basis_combo.addItems(["Ideal theoretical", "Actual process-adjusted"])
        self.basis_combo.currentIndexChanged.connect(self._refresh_actual_controls)
        self.basis_combo.currentIndexChanged.connect(self._invalidate_result)
        mode_row.addWidget(QLabel("Composition mode"))
        mode_row.addWidget(self.composition_mode, 2)
        mode_row.addWidget(QLabel("Calculation basis"))
        mode_row.addWidget(self.basis_combo, 2)
        setup_layout.addLayout(mode_row)

        batch_row = QHBoxLayout()
        self.batch_spin = QDoubleSpinBox()
        self.batch_spin.setRange(1.0, 1_000_000_000_000)
        self.batch_spin.setDecimals(1)
        self.batch_spin.setSingleStep(1000.0)
        self.batch_spin.setValue(100000.0)
        self.batch_spin.setSuffix(" g")
        batch_row.addWidget(QLabel("Required final metal batch"))
        batch_row.addWidget(self.batch_spin)
        self.yield_spin = QDoubleSpinBox()
        self.yield_spin.setRange(0.0, 100.0)
        self.yield_spin.setDecimals(3)
        self.yield_spin.setValue(0.0)
        self.yield_spin.setSuffix(" %")
        batch_row.addSpacing(20)
        batch_row.addWidget(QLabel("Measured overall metal yield"))
        batch_row.addWidget(self.yield_spin)
        self.batch_spin.valueChanged.connect(self._invalidate_result)
        self.yield_spin.valueChanged.connect(self._invalidate_result)
        setup_layout.addLayout(batch_row)
        self.actual_note = QLabel(
            "Actual mode uses measured overall metal yield and a separate recovery value for each "
            "controlled element. Do not enter guessed values or double-count losses already included in yield."
        )
        self.actual_note.setWordWrap(True)
        self.actual_note.setObjectName("warningText")
        setup_layout.addWidget(self.actual_note)
        outer.addWidget(setup)

        self.grade_notice = QLabel()
        self.grade_notice.setWordWrap(True)
        self.grade_notice.setObjectName("warningText")
        outer.addWidget(self.grade_notice)

        target_title = QHBoxLayout()
        target_title.addWidget(QLabel("Controlled elements — target and base assays"))
        target_title.addStretch(1)
        add_element = QPushButton("＋ Add element")
        remove_element = QPushButton("Remove selected")
        add_element.clicked.connect(self._add_element)
        remove_element.clicked.connect(self._remove_element)
        target_title.addWidget(add_element)
        target_title.addWidget(remove_element)
        outer.addLayout(target_title)

        self.element_table = QTableWidget(0, 4)
        self.element_table.setHorizontalHeaderLabels(
            ["Element", "Target (wt.%)", "Base assay (wt.%)", "Element recovery (%)"]
        )
        self.element_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.element_table.setMinimumHeight(150)
        self.element_table.itemChanged.connect(self._invalidate_result)
        outer.addWidget(self.element_table)

        master_title = QHBoxLayout()
        master_title.addWidget(QLabel("Master alloys / charge materials — supplier or lab assay"))
        master_title.addStretch(1)
        add_master = QPushButton("＋ Add material")
        remove_master = QPushButton("Remove selected")
        add_master.clicked.connect(self._add_master)
        remove_master.clicked.connect(self._remove_master)
        master_title.addWidget(add_master)
        master_title.addWidget(remove_master)
        outer.addLayout(master_title)

        self.master_table = QTableWidget(0, 2)
        self.master_table.setHorizontalHeaderLabels(["Material name", "Assay (wt.%)"])
        self.master_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.master_table.setMinimumHeight(155)
        self.master_table.itemChanged.connect(self._invalidate_result)
        outer.addWidget(self.master_table)

        actions = QHBoxLayout()
        calculate_button = QPushButton("Calculate charge")
        calculate_button.setObjectName("primaryButton")
        calculate_button.clicked.connect(self.calculate)
        reset_button = QPushButton("Reset worksheet")
        reset_button.clicked.connect(self.reset_worksheet)
        self.export_button = QPushButton("Export PDF report")
        self.export_button.setEnabled(False)
        self.export_button.clicked.connect(self.export_pdf)
        actions.addWidget(calculate_button)
        actions.addWidget(reset_button)
        actions.addStretch(1)
        actions.addWidget(self.export_button)
        outer.addLayout(actions)

        result_panel = QFrame()
        result_panel.setObjectName("panel")
        result_layout = QVBoxLayout(result_panel)
        result_heading = QLabel("Calculated charge sheet")
        result_heading.setObjectName("panelTitle")
        result_layout.addWidget(result_heading)
        self.result_summary = QLabel("Enter the charge data, then select Calculate charge.")
        self.result_summary.setWordWrap(True)
        result_layout.addWidget(self.result_summary)
        self.result_table = QTableWidget(0, 3)
        self.result_table.setHorizontalHeaderLabels(["Charge material", "Mass (g)", "Share of gross charge (%)"])
        self.result_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.result_table.setMinimumHeight(115)
        result_layout.addWidget(self.result_table)
        self.chemistry_table = QTableWidget(0, 4)
        self.chemistry_table.setHorizontalHeaderLabels(["Element", "Target (wt.%)", "Calculated (wt.%)", "Difference (wt.%)"])
        self.chemistry_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        result_layout.addWidget(self.chemistry_table)
        outer.addWidget(result_panel)

        outer.addStretch(1)

    def _invalidate_result(self, *_args: Any) -> None:
        """Prevent exporting a stale result after any input has changed."""
        self.last_saved = None
        self.export_button.setEnabled(False)

    def _on_grade_changed(self, index: int) -> None:
        if self._building:
            return
        self._load_grade(index)

    def _load_grade(self, index: int) -> None:
        self._building = True
        alloy = self.grade_combo.currentData()
        self.route_combo.clear()
        self.route_combo.addItem("Not specified")
        if alloy:
            for route in alloy.get("astm_route_candidates", []):
                self.route_combo.addItem(route)
            self.element_table.setRowCount(0)
            grade_elements = alloy.get("elements", {})
            # Start with the principal alloying elements to avoid forcing users
            # to solve for trace limits they may only need to monitor.
            defaults = [symbol for symbol in ("Si", "Mg") if symbol in grade_elements]
            if not defaults:
                defaults = list(grade_elements)[:1]
            for symbol in defaults:
                limits = grade_elements[symbol]
                midpoint = (float(limits["min"]) + float(limits["max"])) / 2
                self._append_element(symbol, midpoint, None, None)
        else:
            self.element_table.setRowCount(0)
            self._append_element("Si", None, None, None)
            self._append_element("Mg", None, None, None)
        self._rebuild_master_columns()
        self._building = False
        self._refresh_grade_notice()
        self.last_saved = None
        self.export_button.setEnabled(False)

    def _append_element(self, symbol: str, target: float | None, base: float | None, recovery: float | None) -> None:
        row = self.element_table.rowCount()
        self.element_table.insertRow(row)
        values = [
            symbol,
            f"{target:.4f}" if target is not None else "",
            f"{base:.6f}" if base is not None else "",
            f"{recovery:.4f}" if recovery is not None else "",
        ]
        for column, value in enumerate(values):
            item = QTableWidgetItem(value)
            if column == 0:
                item.setFlags(item.flags() & ~Qt.ItemFlag.ItemIsEditable)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            self.element_table.setItem(row, column, item)

    def _add_element(self) -> None:
        symbol, accepted = QInputDialog.getItem(
            self, "Add controlled element", "Choose an element symbol:",
            ELEMENT_SYMBOLS, 0, False,
        )
        if not accepted:
            return
        if any(self.element_table.item(row, 0).text() == symbol for row in range(self.element_table.rowCount())):
            QMessageBox.information(self, "Already selected", f"{symbol} is already in the controlled-element list.")
            return
        self._append_element(symbol, None, None, None)
        self._rebuild_master_columns()
        self.last_saved = None
        self.export_button.setEnabled(False)

    def _remove_element(self) -> None:
        rows = sorted({index.row() for index in self.element_table.selectedIndexes()}, reverse=True)
        for row in rows:
            self.element_table.removeRow(row)
        self._rebuild_master_columns()
        self.last_saved = None
        self.export_button.setEnabled(False)

    def _rebuild_master_columns(self) -> None:
        elements = [
            self.element_table.item(row, 0).text()
            for row in range(self.element_table.rowCount())
        ]
        old_rows = []
        for row in range(self.master_table.rowCount()):
            old_rows.append({
                "name": self.master_table.item(row, 0).text() if self.master_table.item(row, 0) else f"Master alloy {row + 1}",
                **{
                    element: self.master_table.item(row, col + 1).text()
                    if self.master_table.item(row, col + 1) else ""
                    for col, element in enumerate(
                        [self.master_table.horizontalHeaderItem(c).text() for c in range(1, self.master_table.columnCount())]
                    )
                },
            })
        self.master_table.clear()
        self.master_table.setColumnCount(1 + len(elements))
        self.master_table.setHorizontalHeaderLabels(["Material name"] + elements)
        self.master_table.setRowCount(max(len(old_rows), len(elements), 1))
        for row in range(self.master_table.rowCount()):
            name = old_rows[row]["name"] if row < len(old_rows) else f"Master alloy {row + 1}"
            self.master_table.setItem(row, 0, QTableWidgetItem(name))
            for col, element in enumerate(elements, 1):
                old_value = old_rows[row].get(element, "") if row < len(old_rows) else ""
                self.master_table.setItem(row, col, QTableWidgetItem(old_value))
        self.master_table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)

    def _add_master(self) -> None:
        self._invalidate_result()
        row = self.master_table.rowCount()
        self.master_table.insertRow(row)
        self.master_table.setItem(row, 0, QTableWidgetItem(f"Master alloy {row + 1}"))
        for col in range(1, self.master_table.columnCount()):
            self.master_table.setItem(row, col, QTableWidgetItem(""))

    def _remove_master(self) -> None:
        self._invalidate_result()
        rows = sorted({index.row() for index in self.master_table.selectedIndexes()}, reverse=True)
        for row in rows:
            self.master_table.removeRow(row)

    def _refresh_grade_notice(self, *_args: Any) -> None:
        alloy = self.grade_combo.currentData()
        if not alloy:
            self.grade_notice.setText(
                "Custom / unlisted alloy: no registered chemistry envelope is being applied. "
                "Enter targets approved by your specification and metallurgist."
            )
            return
        if self.composition_mode.currentIndex() == 0:
            self.grade_notice.setText(
                f'Registered-grade mode for {alloy["designation"]}: targets for listed elements must remain '
                "within the starter database limits. Only selected elements are balanced; other grade limits are not checked. "
                "These records are transcribed from the Aluminum "
                "Association Pink Sheets and are not independently ASTM-certified."
            )
        else:
            self.grade_notice.setText(
                f'Custom mode for {alloy["designation"]}: targets may be modified, but the software will not '
                "certify standard or customer-specification compliance."
            )

    def _refresh_actual_controls(self, *_args: Any) -> None:
        actual = self.basis_combo.currentIndex() == 1
        self.yield_spin.setEnabled(actual)
        self.actual_note.setVisible(actual)
        self.element_table.setColumnHidden(3, not actual)

    def _read_inputs(self) -> dict[str, Any]:
        elements = []
        target: dict[str, float] = {}
        base: dict[str, float] = {}
        recoveries: dict[str, float] = {}
        for row in range(self.element_table.rowCount()):
            symbol_item = self.element_table.item(row, 0)
            if not symbol_item:
                continue
            symbol = symbol_item.text().strip()
            if symbol not in ELEMENT_SYMBOLS:
                raise ValueError(f"{symbol!r} is not a recognised chemical element symbol.")
            if symbol in elements:
                raise ValueError(f"Element {symbol} appears more than once.")
            elements.append(symbol)
            target[symbol] = number_from_cell(self.element_table, row, 1, f"{symbol} target")
            base[symbol] = number_from_cell(self.element_table, row, 2, f"{symbol} base assay")
            if self.basis_combo.currentIndex() == 1:
                recoveries[symbol] = number_from_cell(self.element_table, row, 3, f"{symbol} measured recovery")
            else:
                recoveries[symbol] = 0.0
            for label, value in (("target", target[symbol]), ("base assay", base[symbol])):
                if not 0 <= value <= 100:
                    raise ValueError(f"{symbol} {label} must be between 0 and 100 wt.%.")
            if self.basis_combo.currentIndex() == 1 and not 0 < recoveries[symbol] <= 100:
                raise ValueError(f"{symbol} recovery must be greater than 0 and at most 100%.")
        if not elements:
            raise ValueError("Add at least one controlled element.")

        alloy = self.grade_combo.currentData()
        if alloy and self.composition_mode.currentIndex() == 0:
            limits = alloy.get("elements", {})
            for symbol in elements:
                if symbol in limits:
                    low, high = float(limits[symbol]["min"]), float(limits[symbol]["max"])
                    if not low <= target[symbol] <= high:
                        raise ValueError(f"{symbol} target must be within the registered range {low:g}–{high:g} wt.%.")

        master_alloys = []
        for row in range(self.master_table.rowCount()):
            name_item = self.master_table.item(row, 0)
            name = name_item.text().strip() if name_item else ""
            if not name:
                continue
            composition = {}
            for col, symbol in enumerate(elements, 1):
                composition[symbol] = number_from_cell(self.master_table, row, col, f"{name} {symbol} assay")
                if not 0 <= composition[symbol] <= 100:
                    raise ValueError(f"{name} {symbol} assay must be between 0 and 100 wt.%.")
            master_alloys.append({"name": name, "composition": composition})
        if len(master_alloys) < len(elements):
            raise ValueError(
                f"Select at least {len(elements)} master-alloy rows for {len(elements)} controlled elements. "
                "Rows can contain zero assay for elements they do not supply."
            )
        names = [item["name"].casefold() for item in master_alloys]
        if len(names) != len(set(names)):
            raise ValueError("Master-alloy names must be unique.")
        return {
            "elements": elements, "target": target, "base": base,
            "recoveries": recoveries, "master_alloys": master_alloys,
        }

    def calculate(self) -> None:
        try:
            inputs = self._read_inputs()
            batch = float(self.batch_spin.value())
            if not math.isfinite(batch) or batch <= 0:
                raise ValueError("Required final batch must be greater than zero.")
            if self.basis_combo.currentIndex() == 0:
                result = calculate_blend(
                    batch, inputs["elements"], inputs["target"], inputs["base"], inputs["master_alloys"]
                )
                basis = "ideal_theoretical"
                yield_pct = None
            else:
                yield_pct = float(self.yield_spin.value())
                result = calculate_blend_actual(
                    batch, inputs["elements"], inputs["target"], inputs["base"],
                    inputs["master_alloys"], yield_pct, inputs["recoveries"],
                )
                basis = "actual_process_adjusted"
            alloy = self.grade_combo.currentData()
            self.last_saved = {
                **inputs, "result": result, "batch_g": batch,
                "calculation_basis": basis,
                "composition_route": self.composition_mode.currentText(),
                "alloy_designation": alloy.get("designation", "Custom / unlisted") if alloy else "Custom / unlisted",
                "alloy_family": alloy.get("family", "") if alloy else "",
                "casting_route": self.route_combo.currentText(),
                "metal_yield_pct": yield_pct,
                "element_recovery_pct": inputs["recoveries"] if yield_pct is not None else {},
                "timestamp": datetime.now().astimezone().isoformat(timespec="seconds"),
            }
            self._display_result(self.last_saved)
            self.export_button.setEnabled(True)
        except (ValueError, CalculationError, KeyError, TypeError) as exc:
            self.last_saved = None
            self.export_button.setEnabled(False)
            QMessageBox.warning(self, "Calculation not completed", str(exc))
        except Exception as exc:
            QMessageBox.critical(self, "Unexpected calculation error", f"{exc}\n\nNo result was exported.")

    def _display_result(self, saved: dict[str, Any]) -> None:
        result = saved["result"]
        gross = float(result.get("total_charge_g", result["batch_g"]))
        charges = [("Base metal / returns", result["base_metal_g"])] + [
            (item["name"], item["g"]) for item in result["master_alloys"]
        ]
        self.result_table.setRowCount(len(charges))
        for row, (name, mass) in enumerate(charges):
            self.result_table.setItem(row, 0, QTableWidgetItem(str(name)))
            self.result_table.setItem(row, 1, QTableWidgetItem(f"{mass:,.1f}"))
            self.result_table.setItem(row, 2, QTableWidgetItem(f"{100 * mass / gross:.3f}" if gross else "—"))
        self.chemistry_table.setRowCount(len(saved["elements"]))
        for row, element in enumerate(saved["elements"]):
            target = saved["target"][element]
            achieved = result["achieved_wt_pct"][element]
            for col, value in enumerate((element, f"{target:.4f}", f"{achieved:.4f}", f"{achieved-target:+.4f}")):
                self.chemistry_table.setItem(row, col, QTableWidgetItem(value))
        final_mass = result.get("final_metal_g", result["batch_g"])
        summary = (
            f'Final metal required: {final_mass:,.1f} g    |    Gross charge: {gross:,.1f} g    |    '
            f'Base metal: {result["base_metal_g"]:,.1f} g'
        )
        if saved.get("metal_yield_pct") is not None:
            summary += f'    |    Measured yield: {saved["metal_yield_pct"]:.3f}%'
        self.result_summary.setText(summary)

    def export_pdf(self) -> None:
        if not self.last_saved:
            QMessageBox.information(self, "No result", "Calculate a charge before exporting a report.")
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save calculation report", "M-Alloy-CAL-charge-report.pdf", "PDF files (*.pdf)"
        )
        if not path:
            return
        try:
            from reporting import build_pdf_report
            pdf_bytes = build_pdf_report(self.last_saved)
            Path(path).write_bytes(pdf_bytes)
            QMessageBox.information(self, "Report saved", f"PDF report saved to:\n{path}")
        except Exception as exc:
            QMessageBox.critical(self, "PDF export failed", str(exc))

    def reset_worksheet(self) -> None:
        self._load_grade(self.grade_combo.currentIndex())
        self.result_summary.setText("Worksheet reset. Enter charge data, then select Calculate charge.")
        self.result_table.setRowCount(0)
        self.chemistry_table.setRowCount(0)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.database = load_alloy_database()
        self.wrought_database = load_wrought_alloy_database()
        self.setWindowTitle(f"{APP_NAME} {APP_VERSION} — Alloy Foundry Edition")
        self.setWindowIcon(QIcon(str(resource_path("assets/m-alloy-cal.ico"))))
        self.resize(1320, 940)
        self.setMinimumSize(1000, 700)

        root = QWidget()
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(225)
        side_layout = QVBoxLayout(sidebar)
        side_layout.setContentsMargins(18, 22, 18, 18)
        brand = QLabel("M-ALLOY-CAL")
        brand.setObjectName("brand")
        subtitle = QLabel("FOUNDRY ENGINEERING")
        subtitle.setObjectName("brandSubtitle")
        side_layout.addWidget(brand)
        side_layout.addWidget(subtitle)
        side_layout.addSpacing(24)

        self.navigation = QListWidget()
        self.navigation.setObjectName("navigation")
        for label in ("Overview", "Charge calculator", "Alloy database", "Method & limitations", "About"):
            QListWidgetItem(label, self.navigation)
        self.navigation.setCurrentRow(0)
        side_layout.addWidget(self.navigation, 1)
        offline = QLabel("●  OFFLINE READY\nLocal engine · Local data")
        offline.setObjectName("offlineStatus")
        side_layout.addWidget(offline)

        self.pages = QStackedWidget()
        self.pages.addWidget(self._overview_page())
        self.calculator_page = CalculatorPage(self.database, self)
        calculator_scroll = QScrollArea()
        calculator_scroll.setWidgetResizable(True)
        calculator_scroll.setWidget(self.calculator_page)
        self.pages.addWidget(calculator_scroll)
        self.pages.addWidget(self._database_page())
        self.pages.addWidget(self._method_page())
        self.pages.addWidget(self._about_page())
        root_layout.addWidget(sidebar)
        root_layout.addWidget(self.pages, 1)
        self.setCentralWidget(root)
        self.navigation.currentRowChanged.connect(self.pages.setCurrentIndex)

        self.setStyleSheet("""
            QMainWindow, QWidget { background: #f4f6f9; color: #172334; }
            #sidebar { background: #142235; }
            #brand { color: white; font-size: 21px; font-weight: 800; letter-spacing: 1px; }
            #brandSubtitle { color: #91a5bc; font-size: 9px; letter-spacing: 2px; }
            #navigation { background: transparent; border: 0; color: #c6d2df; }
            #navigation::item { padding: 13px 12px; border-radius: 7px; margin: 3px 0; }
            #navigation::item:selected { background: #29435f; color: white; }
            #offlineStatus { color: #a9d9bd; font-size: 11px; padding: 12px 4px; }
            #pageTitle { font-size: 25px; font-weight: 750; }
            #muted { color: #4b5c70; }
            #aboutHero { background: #173b60; border: 1px solid #244f78; border-radius: 14px; }
            QLabel#aboutBrand { background: transparent; color: #ffffff; font-size: 25px; font-weight: 800; letter-spacing: 2px; }
            QLabel#aboutSubtitle { background: transparent; color: #d5e5f3; font-size: 10px; font-weight: 700; letter-spacing: 1.5px; }
            QLabel#aboutVersion { background: transparent; color: #ffffff; font-size: 12px; }
            QLabel#aboutKey { background: transparent; color: #40546a; font-weight: 700; }
            QLabel#aboutValue { background: transparent; color: #172334; }
            QLabel#aboutLink { background: transparent; color: #075b9a; font-weight: 700; text-decoration: underline; }
            #aboutLink:hover { color: #0b76bf; }
            QLabel { background: transparent; color: #172334; }
            QLabel#brandSubtitle { color: #c4d1df; }
            QLabel#warningText { color: #633b08; }
            QLabel#sourceLink { color: #173b60; }
            QLabel#sourceLink a { color: #075b9a; font-weight: 600; text-decoration: underline; }
            #statCard, #panel { background: white; border: 1px solid #e1e7ee; border-radius: 12px; }
            #statValue { font-size: 25px; font-weight: 750; color: #173b60; }
            #panelTitle { font-size: 15px; font-weight: 700; }
            #warningText { color: #8a5715; background: #fff5df; border: 1px solid #f0d9a6; border-radius: 7px; padding: 9px; }
            QTableWidget { background: #ffffff; color: #172334; border: 1px solid #cbd5e1; gridline-color: #dce4ec; selection-background-color: #245b88; selection-color: #ffffff; }
            QTableWidget::item { color: #172334; padding: 4px; }
            QTableWidget::item:selected { background: #245b88; color: #ffffff; }
            QHeaderView::section { background: #e5ebf2; color: #24364b; padding: 8px; border: 0; font-weight: 700; }
            QComboBox QAbstractItemView { background: #ffffff; color: #172334; selection-background-color: #245b88; selection-color: #ffffff; }
            QLineEdit, QDoubleSpinBox, QComboBox { color: #172334; background: #ffffff; selection-background-color: #1d5b8f; selection-color: #ffffff; }
            QLineEdit { padding: 7px 8px; min-height: 22px; border: 1px solid #aebdcb; }
            QLineEdit:focus, QDoubleSpinBox:focus, QComboBox:focus { border: 2px solid #1d5b8f; background: #f4f9ff; color: #10243a; }
            QTableWidget QLineEdit, QAbstractItemView QLineEdit { color: #10243a; background: #ffffff; selection-background-color: #1d5b8f; selection-color: #ffffff; border: 2px solid #1d5b8f; padding: 5px; }
            QTableWidget QLineEdit:focus { color: #10243a; background: #ffffff; }
            QComboBox QAbstractItemView { color: #172334; background: #ffffff; selection-background-color: #1d5b8f; selection-color: #ffffff; }
            QAbstractItemView::item { color: #172334; background: #ffffff; padding: 6px; }
            QAbstractItemView::item:selected { color: #ffffff; background: #1d5b8f; }
            QPushButton:disabled { color: #59697b; background: #e2e8f0; border-color: #cbd5e1; }
            QToolTip { color: #172334; background: #ffffff; border: 1px solid #94a3b8; }
            QPushButton { background: #e6edf4; color: #18334e; border: 1px solid #d0dce7; border-radius: 7px; padding: 8px 12px; font-weight: 600; }
            QPushButton:hover { background: #d8e5f0; }
            QPushButton#primaryButton { background: #1d5b8f; color: white; border: 0; padding: 10px 18px; }
            QPushButton#primaryButton:hover { background: #174a75; }
            QComboBox, QDoubleSpinBox, QLineEdit { background: white; border: 1px solid #cbd6e1; border-radius: 5px; padding: 6px; }
        """)

    def _page(self, title: str, description: str) -> tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(32, 28, 32, 28)
        layout.setSpacing(16)
        heading = QLabel(title)
        heading.setObjectName("pageTitle")
        note = QLabel(description)
        note.setWordWrap(True)
        note.setObjectName("muted")
        layout.addWidget(heading)
        layout.addWidget(note)
        return page, layout

    def _overview_page(self) -> QWidget:
        page, layout = self._page(
            "Alloy foundry engineering workspace",
            "Offline desktop tools for theoretical and measured-process charge calculations across custom alloy systems."
        )
        cards = QHBoxLayout()
        cards.addWidget(StatCard("REFERENCE GRADES", str(len(self.database["alloys"])), "Starter database"))
        cards.addWidget(StatCard("ELEMENT SELECTOR", "118", "Periodic-table symbols"))
        cards.addWidget(StatCard("CALCULATION CORE", "Shared", "Same engine as web edition"))
        layout.addLayout(cards)
        panel = QFrame()
        panel.setObjectName("panel")
        panel_layout = QVBoxLayout(panel)
        title = QLabel("Start a calculation")
        title.setObjectName("panelTitle")
        panel_layout.addWidget(title)
        for text in (
            "Select a registered casting alloy or use a custom / unlisted composition.",
            "Enter the final batch target, base-metal assays and certified master-alloy assays.",
            "Balance multiple controlled elements in one calculation; add modifiers and microalloying elements as needed.",
            "Choose ideal theory or actual process-adjusted mode using measured yield and element recovery.",
            "Review the charge sheet and export a PDF record for technical review.",
        ):
            label = QLabel("•  " + text)
            label.setWordWrap(True)
            panel_layout.addWidget(label)
        layout.addWidget(panel)
        warning = QLabel(
            "Engineering notice: this is an initial engineering calculator, not a certified production system. "
            "The starter reference catalogue currently covers selected aluminium casting grades only and is not independently ASTM-verified. "
            "Validate all assays, limits, recoveries and results before any production use."
        )
        warning.setWordWrap(True)
        warning.setObjectName("warningText")
        layout.addWidget(warning)
        layout.addStretch(1)
        return page

    def _database_page(self) -> QWidget:
        page, layout = self._page("Aluminium alloy database", "Separate reference libraries for cast and wrought aluminium alloys, with indicative relative material-cost categories.")
        controls = QHBoxLayout()
        form_filter = QComboBox()
        form_filter.addItems(["Cast aluminium alloys", "Wrought aluminium alloys"])
        cost_filter = QComboBox()
        cost_filter.addItems(["All cost tiers", "Economy", "Standard", "Premium"])
        controls.addWidget(QLabel("Alloy form"))
        controls.addWidget(form_filter, 2)
        controls.addWidget(QLabel("Relative cost"))
        controls.addWidget(cost_filter, 1)
        layout.addLayout(controls)
        summary = QLabel()
        summary.setObjectName("muted")
        layout.addWidget(summary)
        table = QTableWidget(0, 6)
        table.setHorizontalHeaderLabels(["Designation", "Family", "Series", "Form", "Relative cost", "Typical applications"])
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        table.setAlternatingRowColors(True)
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(table, 1)
        details = QLabel("Select an alloy row to view its composition range, temper examples and source status.")
        details.setObjectName("warningText")
        details.setWordWrap(True)
        layout.addWidget(details)
        source_title = QLabel("Official chemistry and reference sources")
        source_title.setObjectName("panelTitle")
        layout.addWidget(source_title)
        source_links = QVBoxLayout()
        layout.addLayout(source_links)
        current_records: list[dict[str, Any]] = []
        def refresh(*_args: Any) -> None:
            nonlocal current_records
            is_cast = form_filter.currentIndex() == 0
            database = self.database if is_cast else self.wrought_database
            current_records = database.get("alloys", [])
            selected_cost = cost_filter.currentText()
            if selected_cost != "All cost tiers":
                current_records = [a for a in current_records if a.get("cost_tier", "Standard") == selected_cost]
            table.setRowCount(len(current_records))
            for row, alloy in enumerate(current_records):
                values = [alloy.get("designation", ""), alloy.get("family", ""), alloy.get("series", ""), alloy.get("product_form", ""), alloy.get("cost_tier", "Standard"), alloy.get("typical_applications", alloy.get("notes", ""))]
                for col, value in enumerate(values):
                    table.setItem(row, col, QTableWidgetItem(str(value)))
            summary.setText(str(len(current_records)) + " listed grades · " + database.get("database_title", "") + ". Cost tiers are qualitative, not live market prices.")
            while source_links.count():
                item = source_links.takeAt(0)
                widget = item.widget()
                if widget:
                    widget.deleteLater()
            for source_record in database.get("data_sources", []):
                url = source_record.get("url", "")
                if url:
                    label = QLabel('<a href="' + url + '">' + source_record.get("publisher", "Reference") + " — " + source_record.get("document", source_record.get("source_id", "Open source")) + "</a>")
                    label.setOpenExternalLinks(True)
                    label.setTextInteractionFlags(Qt.TextInteractionFlag.TextBrowserInteraction)
                    label.setWordWrap(True)
                    label.setObjectName("sourceLink")
                    source_links.addWidget(label)
            details.setText("Select an alloy row to view its composition range, temper examples and source status.")
        def show_details() -> None:
            row = table.currentRow()
            if row < 0 or row >= len(current_records):
                return
            alloy = current_records[row]
            chemistry = ", ".join(element + ": " + str(limits.get("min", 0)) + "–" + str(limits.get("max", 0)) + "%" for element, limits in alloy.get("elements", {}).items())
            details.setText(alloy.get("designation", "") + " · " + alloy.get("family", "") + "\nComposition (wt.%): " + (chemistry or "See official source") + "\nTemper examples: " + alloy.get("temper_examples", "Not specified") + "\nApplications: " + alloy.get("typical_applications", alloy.get("notes", "Not specified")) + "\nSource status: " + alloy.get("chemistry_status", "Screening limits; verify current specification."))
        form_filter.currentIndexChanged.connect(refresh)
        cost_filter.currentIndexChanged.connect(refresh)
        table.itemSelectionChanged.connect(show_details)
        refresh()
        note = QLabel("Wrought and cast alloys are separate databases and are not interchangeable in the foundry charge calculator. Wrought-grade chemistry is reference-only in this release. Verify full chemistry, trace elements, temper, product form and current ASTM/EN/customer requirements before production. Relative cost tiers vary with form, temper, origin, quantity and local market.")
        note.setWordWrap(True)
        note.setObjectName("warningText")
        layout.addWidget(note)
        return page
    def _method_page(self) -> QWidget:
        page, layout = self._page(
            "Calculation method, audit and limitations",
            "The desktop edition uses the same tested mass-balance functions as the Streamlit edition."
        )
        panel = QFrame()
        panel.setObjectName("panel")
        p = QVBoxLayout(panel)
        for heading, body in (
            ("Ideal theoretical balance",
             "For each controlled element E: Σ[mi × (ai,E − bE)] = Mfinal × (tE − bE). "
             "The base-metal mass is Mfinal − Σmi. This assumes 100% retention and no process loss."),
            ("Actual process-adjusted balance",
             "Gross charge = required final metal / measured overall metal yield. Element recovery is applied "
             "separately to each controlled element. Recovery and yield must come from comparable, validated plant data."),
            ("Assay and data quality",
             "Use heat/lot-specific laboratory assays or supplier certificates. Zero is a real entered assay; "
             "blank cells are rejected. All values are wt.% unless otherwise stated."),
            ("Solver limitation",
             "Only selected controlled elements are balanced; unselected registered-grade elements are not checked. "
             "The current engine searches exact square subsets of the selected master alloys. It requires at "
             "least as many master alloys as controlled elements and may reject feasible underdetermined blends. "
             "It does not optimize cost or recommend metallurgical treatment practice."),
            ("Production safety",
             "This software does not certify alloy compliance, predict oxide/dross/slag, model fading or evaporation, "
             "quantify uncertainty, or replace metallurgical approval. It balances only the elements selected by the operator."),
        ):
            h = QLabel(heading)
            h.setObjectName("panelTitle")
            b = QLabel(body)
            b.setWordWrap(True)
            p.addWidget(h)
            p.addWidget(b)
        layout.addWidget(panel)
        layout.addStretch(1)
        return page

    def _about_page(self) -> QWidget:
        page, layout = self._page(
            "About M-Alloy-CAL",
            "An offline-first engineering tool for alloy charge calculations, technical learning and review."
        )
        layout.setSpacing(14)
        layout.setSizeConstraint(QLayout.SizeConstraint.SetMinimumSize)

        hero = QFrame()
        hero.setObjectName("aboutHero")
        hero_layout = QVBoxLayout(hero)
        hero_layout.setContentsMargins(22, 20, 22, 20)
        for text, object_name in (
            ("M-ALLOY-CAL", "aboutBrand"),
            ("ALLOY CHARGE CALCULATION WORKSPACE", "aboutSubtitle"),
            (f"Desktop edition  ·  Version {APP_VERSION}", "aboutVersion"),
        ):
            label = QLabel(text)
            label.setObjectName(object_name)
            hero_layout.addWidget(label)
        layout.addWidget(hero)

        def add_detail_card(title: str, rows: list[tuple[str, str]]) -> None:
            card = QFrame()
            card.setObjectName("panel")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(18, 16, 18, 16)
            heading = QLabel(title)
            heading.setObjectName("panelTitle")
            card_layout.addWidget(heading)
            for caption, value in rows:
                row = QHBoxLayout()
                key = QLabel(caption)
                key.setObjectName("aboutKey")
                key.setMinimumWidth(142)
                detail = QLabel(value)
                detail.setObjectName("aboutValue")
                detail.setWordWrap(True)
                row.addWidget(key)
                row.addWidget(detail, 1)
                card_layout.addLayout(row)
            layout.addWidget(card)

        add_detail_card("Project and development", [
            ("Developed by", "Sara Awan"),
            ("Academic context", "Department of Materials and Metallurgy Engineering (DMME), PIEAS · Batch 2024–2028"),
            ("Development support", "ChatGPT assisted with software development. The engineering concept, requirements and project direction are the author's."),
        ])
        add_detail_card("Application details", [
            ("Platform", "Windows 10 and Windows 11 · 64-bit (x64). Windows 7 is not supported."),
            ("Technology", "PySide6 / Qt desktop interface using the shared calculator.py calculation engine."),
            ("Operation", "Reference data is bundled locally. Calculations and PDF export work offline."),
            ("Scope", "Custom element-based calculations are supported. The registered-grade catalogue currently focuses on selected aluminium casting alloys."),
            ("Privacy", "No automatic crash reporting or telemetry is included."),
        ])

        contact = QFrame()
        contact.setObjectName("panel")
        contact_layout = QVBoxLayout(contact)
        contact_layout.setContentsMargins(18, 16, 18, 16)
        heading = QLabel("Connect and provide feedback")
        heading.setObjectName("panelTitle")
        contact_layout.addWidget(heading)
        for caption, href, detail in (
            ("Open web application", "https://m-alloy-cal.streamlit.app/", "Browser-based Streamlit edition"),
            ("Report a bug", "mailto:temporarymail09871234@gmail.com", "temporarymail09871234@gmail.com"),
            ("Professional enquiries and feedback", "mailto:sara.amara2588@gmail.com", "sara.amara2588@gmail.com"),
        ):
            link = QLabel(f'<a href="{href}">{caption}</a>')
            link.setObjectName("aboutLink")
            link.setOpenExternalLinks(True)
            contact_layout.addWidget(link)
            note = QLabel(detail)
            note.setObjectName("muted")
            note.setWordWrap(True)
            contact_layout.addWidget(note)
        mac_note = QLabel("Interested in a macOS edition? Please send feedback to the professional email above.")
        mac_note.setObjectName("muted")
        mac_note.setWordWrap(True)
        contact_layout.addWidget(mac_note)
        layout.addWidget(contact)

        disclaimer = QLabel(
            "M-Alloy-CAL is an educational engineering tool, not a certified production-control system. "
            "Verify specifications, assays and process assumptions before industrial use. "
            "PIEAS is stated as the author's academic context; this does not imply formal institutional endorsement."
        )
        disclaimer.setObjectName("warningText")
        disclaimer.setWordWrap(True)
        layout.addWidget(disclaimer)
        layout.addStretch(1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(page)
        return scroll

def main() -> int:
    # Stable Windows identity lets the taskbar associate the window with the
    # icon embedded in the executable and its shortcuts.
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "PIEAS.DMME.MAlloyCAL"
            )
        except (AttributeError, OSError):
            pass
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(APP_VERSION)
    # Use a consistent light palette regardless of the Windows/system dark theme.
    app.setStyle("Fusion")
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#f4f6f9"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#172334"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#edf2f7"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#172334"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#172334"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#e6edf4"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#18334e"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#1d5b8f"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    app.setPalette(palette)
    app.setWindowIcon(QIcon(str(resource_path('assets/m-alloy-cal.ico'))))
    app.setFont(QFont("Segoe UI", 9))
    try:
        window = MainWindow()
    except Exception as exc:
        QMessageBox.critical(None, "M-Alloy-CAL startup error", str(exc))
        return 1
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
