# InsightLab — Modern CSV EDA App

A modern, interactive Exploratory Data Analysis dashboard built with Python, Streamlit, Pandas and Plotly.

## Features
- Upload any CSV file
- Dataset overview, preview and column profiling
- Missing-value and duplicate analysis
- Numeric and categorical distributions
- Interactive scatter plots and correlation heatmap
- Group comparisons
- IQR-based outlier scan
- Optional cleaning and cleaned CSV download
- Dark, modern dashboard layout

## Run in VS Code

### 1. Extract the ZIP
Extract `InsightLab_EDA_App.zip` to a folder.

### 2. Open the folder in VS Code
Open the extracted folder using **File → Open Folder**.

### 3. Create a virtual environment (recommended)

Windows PowerShell:
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt:
```cmd
.venv\Scripts\activate.bat
```

### 4. Install dependencies
Open the VS Code terminal in the project folder:
```bash
pip install -r requirements.txt
```

### 5. Start the app
```bash
streamlit run app.py
```

Streamlit will print a local URL, usually:
`http://localhost:8501`

Open that URL in your browser. Upload your CSV using the sidebar.

## Included sample data
`synthetic_student_support.csv` is included so you can test the app immediately.

## Notes
- Your CSV is read by the local Python process running on your computer.
- The app does not automatically overwrite your original CSV.
- Missing-value filling and duplicate removal are optional export operations.
- IQR outliers are flags for review, not automatic errors.
- Correlation does not imply causation.
