"""Data layer: demo data generator + read-only database access.

Prinsip: data TIDAK disimpan secara permanen.
- Demo data dibangkitkan in-memory (seed deterministik).
- Data dari database hanya di-cache di memori (st.cache_data dengan TTL),
  hilang saat app restart.
"""
from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import streamlit as st


# ---------------------------------------------------------------- demo data
def make_demo_data(n_rows: int = 2000, seed: int = 42) -> pd.DataFrame:
    """Dataset ala 'Sample - Superstore' milik Tableau, dibangkitkan lokal."""
    rng = np.random.default_rng(seed)
    regions = ["West", "East", "Central", "South"]
    region_w = [0.32, 0.28, 0.22, 0.18]
    categories = {
        "Furniture": ["Chairs", "Tables", "Bookcases", "Furnishings"],
        "Office Supplies": ["Paper", "Binders", "Storage", "Art", "Appliances"],
        "Technology": ["Phones", "Computers", "Accessories", "Copiers"],
    }
    start = datetime(2024, 1, 1)
    dates = [start + timedelta(days=int(d)) for d in rng.integers(0, 730, n_rows)]

    cat = rng.choice(list(categories), n_rows)
    sub = np.array([rng.choice(categories[c]) for c in cat])
    region = rng.choice(regions, n_rows, p=region_w)
    states_by_region = {
        "West": ["California", "Washington", "Oregon", "Arizona", "Colorado", "Nevada"],
        "East": ["New York", "Pennsylvania", "Massachusetts", "New Jersey", "Connecticut", "Maryland"],
        "Central": ["Texas", "Illinois", "Ohio", "Michigan", "Wisconsin", "Minnesota"],
        "South": ["Florida", "Georgia", "North Carolina", "Virginia", "Tennessee", "Alabama"],
    }
    state = np.array([rng.choice(states_by_region[r]) for r in region])
    base_price = np.select(
        [cat == "Furniture", cat == "Office Supplies", cat == "Technology"],
        [rng.uniform(80, 900), rng.uniform(5, 120), rng.uniform(50, 1800)],
    )
    quantity = rng.integers(1, 12, n_rows)
    discount = rng.choice(
        [0.0, 0.1, 0.2, 0.3, 0.4], n_rows, p=[0.55, 0.20, 0.12, 0.08, 0.05]
    )
    sales = np.round(base_price * quantity * (1 - discount), 2)
    margin = rng.uniform(-0.25, 0.45, n_rows)
    margin[sub == "Tables"] *= 0.1  # Tables sering rugi, seperti Superstore
    profit = np.round(sales * margin, 2)

    df = pd.DataFrame(
        {
            "Order ID": [f"ORD-{i:06d}" for i in range(n_rows)],
            "Order Date": pd.to_datetime(dates),
            "Ship Mode": rng.choice(
                ["Standard Class", "Second Class", "First Class", "Same Day"], n_rows
            ),
            "Customer": rng.choice([f"Customer {i:04d}" for i in range(120)], n_rows),
            "Segment": rng.choice(["Consumer", "Corporate", "Home Office"], n_rows),
            "Region": region,
            "State": state,
            "Category": cat,
            "Sub-Category": sub,
            "Product": [f"{s} #{i:04d}" for i, s in zip(rng.integers(0, 9999, n_rows), sub)],
            "Sales": sales,
            "Quantity": quantity,
            "Discount": discount,
            "Profit": profit,
        }
    )
    return df.sort_values("Order Date").reset_index(drop=True)


# ------------------------------------------------------- read-only database
@st.cache_data(ttl=300, show_spinner="Menghubungi database...")
def list_tables(url: str) -> list[str]:
    """Baca daftar tabel (read-only). URL contoh:
    postgresql+psycopg2://user:password@host:5432/dbname
    """
    from sqlalchemy import create_engine, inspect

    engine = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 10})
    try:
        return inspect(engine).get_table_names()[:200]
    finally:
        engine.dispose()


@st.cache_data(ttl=300, show_spinner="Menjalankan query...")
def run_query(url: str, sql: str) -> pd.DataFrame:
    """Jalankan SELECT (read-only) dan kembalikan DataFrame."""
    from sqlalchemy import create_engine, text

    engine = create_engine(url, pool_pre_ping=True, connect_args={"connect_timeout": 10})
    try:
        with engine.connect() as conn:
            return pd.read_sql(text(sql), conn)
    finally:
        engine.dispose()


@st.cache_data(ttl=300, show_spinner="Memuat tabel...")
def load_table(url: str, table: str, limit: int = 100_000) -> pd.DataFrame:
    return run_query(url, f'SELECT * FROM "{table}" LIMIT {int(limit)}')


# ------------------------------------------------- REST API endpoint (JSON)
def _flatten_records(obj, key: str | None = None) -> list:
    """Ambil list-of-dict dari JSON apa pun (respons API umumnya dibungkus)."""
    if key:
        node = obj
        for part in key.split("."):
            node = node[part]
        return list(node)
    if isinstance(obj, list):
        records = obj
    elif isinstance(obj, dict):
        records = None
        for k in ("data", "results", "records", "items", "rows", "value", "features"):
            v = obj.get(k)
            if isinstance(v, list):
                records = v
                break
            if isinstance(v, dict):
                try:
                    return _flatten_records(v)  # rekursi ke pembungkus umum
                except ValueError:
                    continue
        if records is None:
            for v in obj.values():
                if isinstance(v, list) and v and isinstance(v[0], dict):
                    records = v
                    break
        if records is None:
            for v in obj.values():
                if isinstance(v, list) and v:
                    records = v  # list scalar -> nanti dibungkus satu kolom
                    break
        if records is None:
            for v in obj.values():
                if isinstance(v, dict):
                    try:
                        return _flatten_records(v)  # rekursi terakhir
                    except ValueError:
                        continue
        if records is None:
            raise ValueError("JSON tidak berisi daftar record — isi 'Jalur record' (mis. data.items).")
    else:
        raise ValueError("Format JSON tidak dikenali.")
    if records and not isinstance(records[0], (dict, list)):
        return [{"value": r} for r in records]  # list of scalar -> satu kolom
    return records


def _smart_coerce(df: pd.DataFrame) -> pd.DataFrame:
    """Deteksi otomatis kolom angka & tanggal dari endpoint (string -> tipe benar)."""
    out = df.copy()
    for c in out.columns:
        if not (pd.api.types.is_object_dtype(out[c]) or pd.api.types.is_string_dtype(out[c])):
            continue
        s = out[c].dropna()
        if s.empty:
            continue
        try:
            out[c] = pd.to_numeric(out[c])
            continue
        except (ValueError, TypeError):
            pass
        try:
            parsed = pd.to_datetime(s, format="ISO8601", errors="coerce")
            if parsed.notna().mean() >= 0.8:
                out[c] = pd.to_datetime(out[c], format="ISO8601", errors="coerce")
        except (ValueError, TypeError, OverflowError):
            pass
    return out


@st.cache_data(ttl=300, show_spinner="Memanggil endpoint...")
def fetch_endpoint(url: str, token: str | None = None, rec_key: str | None = None,
                   timeout: int = 20) -> pd.DataFrame:
    """GET endpoint JSON (read-only). Hasil hanya di-cache memori TTL 5 menit —
    tidak pernah ditulis ke disk. Token hanya hidup di memori sesi."""
    import requests

    headers = {"Accept": "application/json", "User-Agent": "Tablite/0.2"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    r = requests.get(url, headers=headers, timeout=timeout)
    r.raise_for_status()
    records = _flatten_records(r.json(), rec_key)
    if not records:
        raise ValueError("Endpoint mengembalikan 0 record.")
    return _smart_coerce(pd.json_normalize(records))
