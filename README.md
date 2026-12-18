# SmartReport

Excel/CSV sales data cleaning and reporting MVP.

## Run (Windows PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python -m pytest
streamlit run app.py
```

Required columns: `order_id,date,product,category,quantity,unit_price`.

The quality report flags missing values, invalid dates/numbers, duplicates and negative values. Duplicate and negative records are not automatically deleted. Invalid/missing required records are excluded from business calculations and listed in the quality issue table.

This is an MVP; review client data and business assumptions before relying on outputs.
