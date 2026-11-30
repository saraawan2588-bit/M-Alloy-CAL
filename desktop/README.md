# M-Alloy-CAL Desktop — Windows

The desktop edition is developed only on `desktop-conversion`. The Streamlit web
entry point remains `app.py`; the desktop entry point is `desktop/main.py`.
Both use the same root-level `calculator.py` engine and local alloy JSON database.

## Run from source (Windows 10/11, x64)

```powershell
py -3.12 -m venv .venv-desktop
.\.venv-desktop\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-desktop.txt
python -m desktop.main
```

## Run tests

```powershell
python -m unittest discover -s tests -v
python -m compileall -q calculator.py desktop reporting.py tests
```

## Build a standalone executable

```powershell
python -m PyInstaller --clean packaging/m_alloy_cal.spec
```

Output: `dist\M-Alloy-CAL.exe`. The one-file executable includes its Python
runtime, Qt/PySide6 dependencies, PDF report library and local alloy database.
It does not need Python installed on the target computer. First launch may take
longer while PyInstaller extracts its bundled runtime.

## Build a normal Windows installer

Install Inno Setup 6 on the build machine, build the executable as above, then
compile `packaging/windows_installer.iss` in Inno Setup. The installer creates
a per-user Start Menu entry, optional desktop shortcut and standard uninstaller.
The installer is not digitally signed in this initial release.

## Desktop functionality

- Registered starter grade selection and reference limits.
- Custom / unlisted chemistry target mode.
- Multi-element target and base assay entry, including all 118 element symbols.
- Multiple user-defined master-alloy/material assays.
- Ideal theoretical and measured process-adjusted calculation modes.
- Element-specific recovery inputs for actual mode.
- Charge sheet, calculated final chemistry, and PDF audit report.
- Offline local data and shared calculation engine.

## Important engineering limits

The solver requires at least as many master alloys as controlled elements and
searches exact square subsets. It does not optimize cost or solve every
underdetermined blend. The starter alloy database is incomplete and its
chemistry entries have not been independently cross-checked against every
applicable current ASTM/customer specification. Actual mode requires measured,
representative metal yield and element recoveries; it is not a melt-loss
prediction model. This tool is an engineering prototype and is not a certified
production charge instruction. Have qualified metallurgical personnel validate
the chemistry, source data, assays, process factors, and results before use.

The GitHub Actions workflow builds the Windows executable and runs tests on a
Windows runner. A clean-machine interactive GUI test and digital code signing
remain release acceptance tasks.
