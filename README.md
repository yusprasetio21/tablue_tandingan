# 📊 Tablite — "Tableau-tandingan" di Streamlit

Clone fitur-fitur Tableau, dibangun ulang dari nol di Streamlit + Plotly.
Bagian dari project investigasi REA (Reverse Engineer Anything): perilaku
Tableau dipelajari, lalu **ditulis ulang** di Python — bukan menyalin kode.

## Struktur

```
tablue_tandingan/
├── streamlit_app/        ← aplikasi utama
│   ├── app.py            ← 6 halaman: Dashboard, Chart Builder, Explorer, Calc Fields, Write Data, Data Source
│   ├── core/
│   │   ├── data.py       ← demo data + konek DB read-only (cache memori TTL)
│   │   ├── viz.py        ← chart engine ala Tableau (shelves + Show Me)
│   │   └── supabase_io.py← insert via Supabase REST (host + bearer token dari UI)
│   └── requirements.txt
├── tableau_analysis/     ← catatan investigasi REA
├── docs/                 ← checklist fitur & progress
└── PROGRESS.md           ← status pengerjaan (cek di sini!)
```

## Quickstart

```bat
cd C:\Users\Admin\tablue_tandingan
python -m venv .venv
.venv\Scripts\pip install -r streamlit_app\requirements.txt
.venv\Scripts\streamlit run streamlit_app\app.py
```

Buka http://localhost:8501 — langsung jalan dengan **demo data**
(Superstore-like, 2.000 baris, tanpa perlu database).

## Arsitektur data (sesuai prinsip "data tidak disimpan")

- **Read**: konek langsung ke DB existing (PostgreSQL/Supabase pooler) via
  SQLAlchemy. Hasil query hanya di-cache **di memori** (TTL 5 menit).
- **Write (opsional)**: halaman *Write Data* meminta **host Supabase +
  bearer token** dari user saat runtime; kredensial hanya ada di
  `st.session_state` (memori), tidak pernah ditulis ke disk/log.
  Gunakan token ber-hak minimal (insert-only).

## Halaman & fitur ala Tableau

| Halaman | Padanan Tableau |
|---|---|
| 🏠 Dashboard | Dashboard + KPI cards + filter global |
| 📊 Chart Builder | Show Me + shelves (Columns/Rows/Color/Marks) + agregasi |
| 🔍 Data Explorer | View Data + export |
| 🧮 Calculated Fields | Calculated field editor |
| ✍️ Write Data | (tidak ada di Tableau) insert opsional via Supabase |
| ⚙️ Data Source | Data source / connection manager |

## Roadmap

Lihat `docs/features_checklist.md` dan `PROGRESS.md`.
Investigasi REA: `tableau_analysis/notes.md`.
