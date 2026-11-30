# M-Alloy-CAL Desktop — Windows

The desktop edition is developed on `desktop-conversion`. The Streamlit web
entry point remains `app.py`; the desktop entry point is `desktop/main.py`.

The browser edition is live at https://m-alloy-cal.streamlit.app/; the Windows
installer is distributed through the latest GitHub Release.
Both use the same root-level `calculator.py` engine and local alloy JSON database.

## Supported platform

- Target: Windows 10 and Windows 11, 64-bit (x64).
- The packaged installer includes its Python runtime and dependencies; users do not need to install Python.
- Windows 7 is not supported by the current PySide6 / Qt 6 build.
- The target operating systems must still be tested on clean machines before claiming verified compatibility.
- No automatic telemetry or crash-report upload is included.

## Download and installation

For the current test build, download the [Windows installer artifact from this successful Actions run](https://github.com/saraawan2588-bit/M-Alloy-CAL/actions/runs/46386874054). GitHub downloads a ZIP; extract it and run `M-Alloy-CAL-Setup-0.2.0-x64.exe`. This is temporary (subject to artifact expiry), not a permanent release. Permanent installers will be attached to the [GitHub Releases page](https://github.com/saraawan2588-bit/M-Alloy-CAL/releases). The installer creates a per-user Start Menu entry, an explicit **Uninstall M-Alloy-CAL** Start Menu shortcut, a standard Windows Installed Apps / Apps & Features uninstaller entry, and an optional desktop shortcut.

The installer is currently unsigned. Windows SmartScreen may therefore show an unknown-publisher or reputation warning. The app icon and installer publisher metadata do not substitute for a trusted code-signing certificate. For this test build, use only the artifact linked above from this repository's official Actions run. Future permanent installers will be attached to the Releases page.

## Run from source (Windows 10/11, x64)

```powershell
py -3.12 -m venv .venv-desktop
.\\.venv-desktop\\Scripts\\Activate.ps1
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

Output: `dist\\M-Alloy-CAL.exe`. The one-file executable includes its Python
runtime, Qt/PySide6 dependencies, PDF report library and local alloy database.
It does not need Python installed on the target computer. First launch may take
longer while PyInstaller extracts its bundled runtime.

## Build a normal Windows installer

Install Inno Setup 6 on the build machine, build the executable as above, then
compile `packaging/windows_installer.iss` in Inno Setup. The installer creates
a per-user Start Menu entry, optional desktop shortcut and standard uninstaller.

## Desktop functionality

- Registered starter grade selection and reference limits.
- Custom / unlisted chemistry target mode.
- Multi-element target and base assay entry, including all 118 element symbols.
- Multiple user-defined master-alloy/material assays.
- Ideal theoretical and measured process-adjusted calculation modes.
- Element-specific recovery inputs for actual mode.
- Charge sheet with gram-based masses, calculated final chemistry, and PDF audit report. Main charge values are rounded to 0.1 g; internal calculations retain full floating-point precision.
- Offline local data and shared calculation engine.

## Project credit and contact

Developed as an educational engineering project by **Sara Awan**, Department of
Materials and Metallurgy Engineering (DMME), Pakistan Institute of Engineering
and Applied Sciences (PIEAS), Batch 2024–2028. This is the author's academic
context and does not imply formal institutional endorsement. ChatGPT provided
AI-assisted software-development support; the engineering concept, requirements
and project direction are the author's.

- Bug reports: [temporarymail09871234@gmail.com](mailto:temporarymail09871234@gmail.com)
- Professional enquiries and feedback: [sara.amara2588@gmail.com](mailto:sara.amara2588@gmail.com)
- macOS interest: please send a request to the professional feedback email.

## Important engineering limits

The solver requires at least as many master alloys as controlled elements and
searches exact square subsets. It does not optimize cost or solve every
underdetermined blend. The starter alloy database is incomplete and its
chemistry entries have not been independently cross-checked against every
applicable current ASTM/customer specification. Actual mode requires measured,
representative metal yield and element recoveries; it is not a melt-loss
prediction model. This tool is an educational prototype and is not a certified
production charge instruction. Have qualified metallurgical personnel validate
the chemistry, source data, assays, process factors, and results before use.

The supplied PIEAS Materials Society monochrome logo is used as the application icon. The GitHub Actions workflow prepares the icon, builds the Windows executable and runs tests on a Windows runner. A clean-machine interactive GUI test and digital code signing
remain release acceptance tasks.
