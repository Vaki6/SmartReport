from pathlib import Path
import pandas as pd

MAX_FILE_SIZE = 10 * 1024 * 1024

def load_uploaded_file(uploaded_file) -> pd.DataFrame:
    if uploaded_file is None:
        raise ValueError("Nem választottál fájlt.")
    if uploaded_file.size > MAX_FILE_SIZE:
        raise ValueError("A fájl legfeljebb 10 MB lehet.")
    suffix = Path(uploaded_file.name).suffix.lower()
    uploaded_file.seek(0)
    if suffix == ".xlsx":
        return pd.read_excel(uploaded_file, engine="openpyxl")
    if suffix == ".csv":
        return pd.read_csv(uploaded_file, encoding="utf-8-sig")
    raise ValueError("Csak .xlsx és .csv fájl támogatott.")
