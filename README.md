# Drug Design IDE — Prompt → Code Parser

This repository contains a Streamlit application that converts natural-language drug-design prompts into executable RDKit / BioPython code.

Main files
- `BioParser.py` — Primary Streamlit app (simpler demo)
- `BioParserA.py` — More complete/full-featured app

Quick start
1. Create & activate a Python virtual environment

Windows (PowerShell):
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

2. Install dependencies

```bash
pip install -r requirements.txt
```

Note: RDKit on Windows can be installed via `rdkit-pypi`, but if you run into issues, see RDKit installation docs or use conda:

```bash
conda create -c conda-forge -n rdkit-env rdkit python=3.10
conda activate rdkit-env
pip install -r requirements.txt
```

3. Run the Streamlit app

```bash
streamlit run BioParser.py
```

What to expect
- Left panel: enter prompts (examples provided in the sidebar)
- Middle panel: generated Python code (editable)
- Right panel: visualizations (2D images, 3D HTML viewers)

Troubleshooting
- If the app reports missing packages, install them via `pip install <package>` or use the conda RDKit environment above.
- If you get errors related to `py3Dmol` or 3D viewers, try running in a browser that supports embedding, or skip 3D features.

Tracing
 - This project includes lightweight OpenTelemetry tracing. Traces are exported to the console by default.
 - To view traces, run the app and watch the terminal output where `streamlit run BioParser.py` is executed.
 - If you prefer a remote collector, install an OTLP exporter and configure the tracer in `trace_setup.py`.

Next steps I can do for you
- Run a local test of the app and fix runtime errors
- Add a small `run_app.py` entrypoint and CI test
- Package a `requirements-dev.txt` with pinned versions

If you want me to proceed, tell me which next step to take.