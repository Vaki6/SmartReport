# SmartReport

**Excel and CSV Data Cleaning & Business Reporting Tool**

SmartReport is a Python-based application designed to clean, validate, analyze, and generate business reports from sales data stored in Excel and CSV files.

The application is built with Python, Streamlit and Pandas.

## Features

### Data Import
- Upload Excel (`.xlsx`) and CSV (`.csv`) files.
- Maximum file size: 10 MB.
- Validate required columns before processing.

### Data Cleaning and Validation
- Detect missing values.
- Identify invalid and ambiguous dates.
- Validate numerical values.
- Detect duplicate records.
- Identify negative quantities and unit prices.
- Preserve original values for relevant fields.
- Normalize category names.

### Duplicate and Invalid Record Handling
- Records with missing or invalid required fields are excluded from processed data.
- Duplicate records remain in the processed data and Excel export.
- Only the first occurrence of an exact duplicate is included in business calculations.
- Records with negative quantities or prices remain available but are excluded from default sales KPIs and charts.
- Exclusion reasons are reported separately.
- Overlapping exclusion reasons are counted only once in the total excluded record count.

### Business Analytics
- Total revenue
- Units sold
- Number of orders
- Average order value
- Monthly revenue
- Product performance
- Category performance

### Reports and Exports
- Cleaned Excel export
- PDF business report
- CSV data quality issue export
- Data quality summary

## Required Columns

The input file must contain:

`order_id`, `date`, `product`, `category`, `quantity`, `unit_price`

## Installation

### Requirements
- Python 3.10 or newer
- Windows, macOS, or Linux

### Setup (Windows PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Run the Application

```powershell
streamlit run app.py
```

Open the local Streamlit address shown in the terminal.

## Run Tests

```powershell
python -m pytest
```

## Technology Stack

- Python
- Pandas
- Streamlit
- Plotly
- OpenPyXL
- ReportLab
- Pytest

## Important Notes

SmartReport is an MVP (Minimum Viable Product).

Data cleaning and business calculations should be reviewed before using the results for important business decisions.

Uploaded files are processed within the Streamlit session. This should not be interpreted as a guarantee of GDPR compliance or complete data security.
