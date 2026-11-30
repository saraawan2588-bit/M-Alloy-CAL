# M-Alloy-CAL

**A free educational alloy charge-calculation project** with two ways to use it: a browser-based Streamlit application and a downloadable native Windows desktop application.

M-Alloy-CAL is intended for students, educators and engineers learning or checking alloy charge calculations. It is an educational engineering tool, not a certified production-control system. Always validate source data, assumptions and results with qualified metallurgical personnel.

## Choose your version

| Version | How to use it | Access |
|---|---|---|
| **Web application** | Run M-Alloy-CAL in your browser; requires an internet connection and the hosted Streamlit service. | **[Open the M-Alloy-CAL web app](https://m-alloy-cal.streamlit.app/)** |
| **Windows desktop application** | Download and install the standalone application. Calculations and local reference data work offline. | **[Download the latest Windows installer](https://github.com/saraawan2588-bit/M-Alloy-CAL/releases/latest)** |

> **Web app:** [https://m-alloy-cal.streamlit.app/](https://m-alloy-cal.streamlit.app/) — use it in your browser. The Windows installer is published on the [GitHub Releases page](https://github.com/saraawan2588-bit/M-Alloy-CAL/releases/latest). Download the `.exe` installer from the latest release; it is the recommended option for most Windows users.

### Windows desktop requirements

- Windows 11 or Windows 10, 64-bit (x64).
- Internet access is needed to download the installer and check for releases; it is not required for local calculations or PDF export after installation.
- No separate Python installation is required for the packaged installer.
- Windows 7 is **not supported** by the current PySide6/Qt 6 desktop build.
- Windows 10/11 are the intended targets; compatibility should be confirmed on a clean machine before relying on the application for important work.

### Installation

1. Open the [latest M-Alloy-CAL release](https://github.com/saraawan2588-bit/M-Alloy-CAL/releases/latest).
2. Download the file named `M-Alloy-CAL-Setup-...-x64.exe`.
3. Run the installer and follow the on-screen instructions.
4. Launch **M-Alloy-CAL** from the Start Menu or the optional desktop shortcut.\n\nTo uninstall, use **Settings → Apps → Installed apps → M-Alloy-CAL → Uninstall**, or choose **Uninstall M-Alloy-CAL** in the Start Menu.

If Windows displays a SmartScreen warning, it does not automatically mean the application is malicious; it can appear for unsigned or newly distributed applications. Do not bypass a warning unless you have verified that the installer came from this official repository. The initial installer is not code-signed, so Windows may identify its publisher as unknown. A logo or publisher label alone cannot remove SmartScreen warnings.

### Project and contact

- **Project developer:** Sara Awan
- **Academic context:** Department of Materials and Metallurgy Engineering (DMME), Pakistan Institute of Engineering and Applied Sciences (PIEAS), Batch 2024–2028. This identifies the project author's academic context and does not imply formal institutional endorsement.
- **AI-assisted development:** ChatGPT was used as a software-development assistant; the engineering concept, requirements and project direction are the author's.
- **Bug reports:** [temporarymail09871234@gmail.com](mailto:temporarymail09871234@gmail.com)
- **Professional enquiries and feedback:** [sara.amara2588@gmail.com](mailto:sara.amara2588@gmail.com)
- **macOS interest:** If you would like a Mac version, please send feedback to the professional email above.

The project currently has no automatic crash-reporting or telemetry service. Bug reports are sent manually by email.


## Application architecture and alloy reference libraries

The repository maintains two application experiences:
- **Web:** the existing Streamlit application remains at the repository root (`app.py`) so the current Streamlit Cloud deployment path is not disrupted.
- **Desktop:** the independent PySide6 Windows application is in `desktop/`, with installer/build configuration in `packaging/`. It bundles local alloy data and supports offline calculations.

The desktop alloy database has two separate product-form libraries:
- **Cast aluminium alloys:** `data/aluminium_cast_alloys.json`, used for the foundry charge workflow.
- **Wrought aluminium alloys:** `data/aluminium_wrought_alloys.json`, a reference library for common industrial, architectural, transport, cookware and aerospace grades such as 1050, 1100, 3003, 5052, 6061, 6063, 6082, 2024 and 7075.

The alloy browser offers Economy, Standard and Premium relative cost tiers. These are qualitative guidance, not live prices or verified supplier quotations. Wrought-alloy records are reference-only and must not be used as casting charge targets.

The current cast-alloy calculator workflow includes a starter set of registered aluminium casting alloy records:
- 3xx.x: A356.0, 356.0, 319.0, G356.0
- 4xx.x: B413.0, 443.0
- 5xx.x: 527.0, 535.0

The calculator's **addition-element selector contains all 118 chemical elements**, including modifiers and microalloying elements such as Sr, Na, Sb, P, B, Ti, Zr and rare-earth elements. The operator selects the elements to balance, then enters target concentration, base-metal assay and supplier-certified master-alloy assays. This does not mean every element is suitable for aluminium foundry use or is available as a master alloy.

The cast-alloy series follow the Aluminum Association designation system. This is a selected starter catalogue, not a complete register of all alloys. Confirm exact composition, casting route, product specification and current edition before production use.

## License

This repository is released under the MIT License. You may use, modify and redistribute the code, including commercially, provided the copyright and license notice are retained. The license does not grant ownership of third-party standards, trademarks, logos or source documents. The public repository therefore permits cloning and reuse; it is not source-code protection.

## Run locally

Requires Python 3.9 or newer.

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Run the calculation-engine tests:

```powershell
python -m unittest discover -s tests -v
```

## Units and precision

- Charge masses are displayed in **g**, rounded to 0.1 g in the main charge sheet. PDF audit tables retain 0.001 g for checking.
- Composition values are entered in **wt.%**.
- Low-level elements not present in the selected grade's main chemistry table use four decimal places in input fields.
- 1 wt.% = 10,000 ppm. Convert ppm to wt.% before entry.
- The calculation engine retains full floating-point precision internally; displayed rounding does not change the calculation.
- Final weighing instructions must follow the actual scale resolution and plant-approved increments.

## Operator guidance and warnings

The application contains four tabs: Charge calculator, Frequently asked questions, Warnings, and Calculation audit. The interface uses a right-aligned text navigation bar, a foundry-themed photographic header, and a theme-aware layout. The latest calculation can be exported as a PDF report containing the selected alloy and process route, calculation mode, batch size, controlled elements, target and base assays, master-alloy assays, process yield/recoveries where applicable, charge quantities, and calculated chemistry. For manual bug reports, contact temporarymail09871234@gmail.com; for professional enquiries and feedback, contact sara.amara2588@gmail.com. The audit tab documents the mass-balance equations, defines symbols and units, gives a worked Al–50Si example, independently reconstructs the latest result from its charge masses, and provides links to standards and technical references.

The current solver requires at least as many master alloys as controlled elements and searches exact square subsets. It may reject a blend if no non-negative, compositionally independent solution is available. A mathematically feasible result is not necessarily a metallurgically suitable treatment.

## Data sources and standard links

The starter chemistry entries are transcribed from The Aluminum Association's *Designations and Chemical Composition Limits for Aluminum Alloys in the Form of Castings and Ingot* (Pink Sheets, revised August 2025):
https://www.aluminum.org/sites/default/files/2025-10/Pink%20Sheets%202025.pdf

January 2025 addendum (includes G356.0, 527.0 and 727.0): https://www.aluminum.org/sites/default/files/2025-01/Addendum_to_2018%20PINK_Sheets_JANUARY_2025.pdf

The Pink Sheets are a registration record maintained by The Aluminum Association. **They are not ASTM standards.** The UI links to ASTM's official catalogue pages for the product route selected:

- [ASTM B26/B26M-25 — Aluminum-Alloy Sand Castings](https://store.astm.org/b0026_b0026m-25.html)
- [ASTM B108/B108M-25 — Aluminum-Alloy Permanent Mold Castings](https://store.astm.org/b0108_b0108m-25.html)
- [ASTM B85/B85M-25 — Aluminum-Alloy Die Castings](https://store.astm.org/b0085_b0085m-25.html)
- [ASTM B179-26 — Aluminum Alloys in Ingot and Molten Forms](https://store.astm.org/b0179-26.html)

These links open ASTM's official catalogue pages; the full standards may require purchase or authorized access. The current database entries are **not ASTM-verified**. Confirm the exact grade, process route, edition, full table, footnotes, trace elements, mechanical properties, sampling, testing, and purchaser/producer requirements against the applicable standard.

## Calculation model and limitations

For a final batch mass `M`, base-metal composition `b_j`, target composition `t_j`, and selected master-alloy compositions `a_ij`, the engine solves:

```
sum_i m_i (a_ij - b_j) = M (t_j - b_j)
```

Compositions are wt.% and masses are g. The engine searches exact square subsets of the selected master alloys and accepts a non-negative solution that leaves non-negative base metal. If no exact feasible combination exists, it reports an error.

The current model does not account for element recovery, oxidation, fading, dross/slag losses, melt loss, evaporation, charge contamination, unentered trace elements, assay uncertainty, or economic optimization. It balances only the elements selected by the operator. It does not certify full alloy chemistry compliance or determine whether a modifier treatment is effective or compatible with the process.

**Do not use the tool as a production charge instruction until the data, calculation model, recoveries, process controls and results have been reviewed and validated by qualified metallurgical personnel.**

## Planned next steps

1. Complete the cast-alloy family catalogue across 1xx, 2xx, 3xx, 4xx, 5xx, 7xx, 8xx, and 9xx groups.
2. Verify each grade against the applicable licensed current ASTM specification and record exact edition/year, table, footnotes, and product route.
3. Add a master-alloy catalogue with supplier assay and lot traceability.
4. Add element recovery factors, melt-loss/yield corrections, and process-specific controls.
5. Expand PDF reporting and audit metadata, operator language support, and plant validation.


## Calculation audit and weight-loss equations

The **Calculation audit** tab provides the equations needed to check the software's ideal charge calculation by hand:

- Total mass: `M = m0 + sum(mi)`
- Base-metal mass: `m0 = M - sum(mi)`
- Element mass from the base: `mE,base = m0 × bE / 100`
- Element mass from additions: `mE,additions = sum[mi × ai,E / 100]`
- Final element concentration: `CE = 100 × mE,total / M`
- Solver balance: `sum[mi × (ai,E - bE)] = M × (tE - bE)`

Here, M and mi are in g; bE, ai,E, and tE are numerical wt.% values. The audit tab also stores the most recent calculation in the Streamlit session and independently reconstructs total charge mass and the mass/concentration of each selected element from the returned charge quantities.

### Weight loss and recovery are not included in the present solver

For a separately measured overall metal yield:

- `Y = recovered metal mass / charged mass`
- `metal loss (%) = 100 × (1 - Y)`
- `required charge mass = required recovered metal mass / Y`

For element-specific recovery:

- `RE = retained element mass in metal / charged element mass`
- `retained element mass = RE × charged element mass`

These equations are explanatory only. The current solver assumes ideal 100% retention and does **not** apply Y or RE. Metal yield and element-specific recovery are not interchangeable; use plant-validated data and a separately validated recovery-aware model before including them in production charge calculations.


## Production route and calculation basis

At the top of the calculator, the operator chooses two independent settings:

1. **Composition route**
   - **Registered grade target:** targets for listed grade elements are constrained to the chemistry ranges in the starter database. These records are sourced from The Aluminum Association Pink Sheets (August 2025); they are not independently certified as ASTM-compliant.
   - **Modified / custom composition:** permits user-entered targets outside the recorded ranges. This does not mean the modified chemistry complies with the alloy standard, customer specification or casting process requirements.

2. **Calculation basis**
   - **Ideal theoretical:** assumes 100% retention. The sum of base metal and master-alloy additions equals the required final batch mass.
   - **Actual process-adjusted:** treats the requested batch as recovered final metal. It calculates gross charge using a user-entered measured overall metal yield and uses a measured recovery percentage for each selected element. The operator must confirm that these values come from validated, comparable process data.

### Actual-mode equations and limitations

- Overall metal yield: `Y = final recovered metal mass / gross charged mass`
- Gross charge: `Mcharge = Mfinal / Y`
- Base-metal charge: `m0 = Mcharge - sum(master-alloy additions)`
- Element recovery: `RE = retained mass of element E / charged mass of element E`
- Final element concentration: `CE = 100 × RE × charged mass of E / Mfinal`

The measured overall yield is intended to include the combined net effect of metal losses such as oxidation, dross, slag removal/carry-over and transfer losses. Do **not** subtract those losses a second time if they are already included in the yield. Element-specific recovery is separate from overall metal yield.

This mode does not independently calculate the mass or chemistry of oxide, dross, slag or other individual loss streams, nor does it predict yield or recovery. It is a process-adjusted calculation based on user-provided measured factors. If suitable data are unavailable, use ideal mode for theoretical study only; do not guess actual-mode inputs.
