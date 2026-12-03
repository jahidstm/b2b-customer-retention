# Download UCI Online Retail II and write both sheets to one CSV (reading the xlsx is slow).
# Source: https://archive.ics.uci.edu/dataset/502/online+retail+ii (CC BY 4.0, DOI 10.24432/C5CG6D)
# The UCI server is slow (about 8 KB/s when I tried it), so the download streams and prints its progress.
import datetime
from pathlib import Path

import pandas as pd
import requests

RAW = Path(__file__).resolve().parents[1] / "data" / "raw"
URL = "https://archive.ics.uci.edu/ml/machine-learning-databases/00502/online_retail_II.xlsx"
XLSX, CSV = RAW / "online_retail_II.xlsx", RAW / "online_retail_ii.csv"

if not XLSX.exists():
    part = XLSX.with_suffix(".part")
    done, report = 0, 0
    with requests.get(URL, stream=True, timeout=120, headers={"User-Agent": "Mozilla/5.0"}) as resp:
        resp.raise_for_status()
        with part.open("wb") as f:
            for chunk in resp.iter_content(1 << 16):
                if done == 0:
                    assert chunk[:2] == b"PK", "not an xlsx file"  # an error page would be html
                f.write(chunk)
                done += len(chunk)
                if done - report >= 2_000_000:
                    report = done
                    print(f"downloaded {done / 1e6:.1f} MB", flush=True)
    part.rename(XLSX)
print(f"xlsx: {XLSX.stat().st_size / 1e6:.1f} MB, downloaded {datetime.date.today()}", flush=True)

sheets = pd.read_excel(XLSX, sheet_name=None)  # dict: sheet name -> frame
frames = []
for name, df in sheets.items():
    print(f"sheet '{name}': {len(df):,} rows, columns: {list(df.columns)}", flush=True)
    frames.append(df.assign(sheet=name))
all_rows = pd.concat(frames, ignore_index=True)
all_rows.to_csv(CSV, index=False)
print(f"saved {CSV.name}: {len(all_rows):,} rows", flush=True)
