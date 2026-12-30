"""Supabase (PostgREST) I/O — untuk alur INSERT opsional.

Keamanan:
- Host & bearer token HANYA disimpan di st.session_state (memori browser
  session), tidak pernah ditulis ke disk, file, atau log.
- Kredensial diinput user saat runtime, sesuai prinsip "data tidak disimpan".
"""
from __future__ import annotations

import requests


def _headers(token: str) -> dict:
    return {
        "apikey": token,
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }


def rest_url(host: str, table: str) -> str:
    host = host.strip().replace("https://", "").replace("http://", "").rstrip("/")
    table = table.strip().strip("/")
    return f"https://{host}/rest/v1/{table}"


def fetch_sample(host: str, token: str, table: str, limit: int = 5) -> list[dict]:
    """Ambil beberapa baris untuk membaca struktur kolom tabel."""
    r = requests.get(
        rest_url(host, table),
        headers=_headers(token),
        params={"select": "*", "limit": limit},
        timeout=15,
    )
    if not r.ok:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
    data = r.json()
    if isinstance(data, dict):  # PostgREST error object
        raise RuntimeError(str(data)[:300])
    return data


def insert_rows(host: str, token: str, table: str, rows: list[dict]) -> list[dict]:
    """Insert satu/lebih baris. Return representasi baris yang tersimpan."""
    r = requests.post(
        rest_url(host, table),
        headers={**_headers(token), "Prefer": "return=representation"},
        json=rows,
        timeout=15,
    )
    if not r.ok:
        raise RuntimeError(f"HTTP {r.status_code}: {r.text[:300]}")
    return r.json()
