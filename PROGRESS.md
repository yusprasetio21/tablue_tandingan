# PROGRESS — Project Tablite (Tableau-tandingan)

> File ini yang dicek untuk tahu "sudah sampai mana". Update tiap kali ada progres.

Terakhir diperbarui: 2026-12-30 14:20 WIB

## ✅ Selesai

| # | Task | Detail | Waktu |
|---|---|---|---|
| 1 | Struktur folder | `C:\Users\Admin\tablue_tandingan\` (streamlit_app, tableau_analysis, docs) | 07:35 |
| 2 | Cek environment | Python 3.12.7, Node.js ✅ | 07:36 |
| 3 | **Install Tableau Public 25.1** | via winget — `Successfully installed` | 07:40 |
| 4 | Streamlit app (kode lengkap) | `app.py` (6 halaman) + `core/` (data, viz, supabase_io) — compile OK | 08:55 |
| 5 | venv + dependencies | streamlit 1.69, pandas 3.1, plotly 7.3, sqlalchemy, psycopg2, openpyxl | 09:50 |
| 6 | Upgrade Node.js 25.9 → **26.12.1** (syarat REA) | via winget | 09:51 |
| 7 | Install REA global v7.2.0 | `npm install -g rea-agents@7.2.0` | 09:50 |
| 8 | **Registrasi REA → goose** | `rea setup --client goose --yes` → status `ready`, MCP registered (backup config otomatis), skill REA ter-install (288 tools), doctor healthy | 09:52 |
| 9 | Smoke test chart engine | Demo data + Bar/Line/Donut/Scatter → SMOKE_OK | 09:52 |
| 10 | **Boot test app** | `streamlit run` headless port 8599 → **HTTP 200** ✅ | 09:54 |
| 11 | **Investigasi REA Opsi A — website Tableau Public** | Chrome CDP + REA (passive capture, export 10 file JS, static app graph 232k AST, trace 'tooltip'). Temuan: tooltip = modul first-class (**react-tooltip v5**) + kartu putih CSS (radius 1px, shadow berlapis, font 14px, tanpa panah) → **diterapkan di Tablite** (hovertemplate + hoverlabel) → SMOKE_OK | 10:12 |
| 12 | **Investigasi REA Ronde-2 — viz sungguhan + Cross-filtering** | Halaman viz publik dibuka via Chrome CDP (Super Sample Superstore, DOM 2.183 node, screenshot terverifikasi). Temuan: script renderer viz Tableau di-generate runtime (19/40 script `unattributed_origin`/`disallowed_origin`) → **batas analisis statis**, diputuskan implementasi berbasis perilaku. Cross-filtering ala Tableau jadi di Dashboard: klik Bar (Category) / irisan Donut (Region) → semua chart lain + KPI + tabel ikut terfilter, tombol Reset. Compile OK + SMOKE_OK 9/9 + boot test HTTP 200 | 10:32 |
| 13 | **Fitur ronde-3 (roadmap)** | Map/choropleth USA-states (kolom `State` ditambah ke demo data) · Drill-down tanggal Year→Quarter→Month→Week→Day di Dashboard · Parameter ala Tableau (ganti Measure utama → semua chart dashboard ikut) · Reference line rata-rata (putus-putus, di Dashboard & Chart Builder) · Export chart PNG (kaleido v1 + Chrome sistem terdeteksi otomatis). SMOKE_OK **10/10** + boot test HTTP 200 | 10:42 |
| 14 | **Ronde-4 + push ke GitHub** | Dual-axis chart (2 measure, sumbu kanan) · Crosstab penuh (halaman baru: baris × kolom × measure, total, heat highlight biru, export CSV) · requirements.txt + kaleido. Repo di-init, .gitignore rapi (venv & artefak REA berat di-exclude), push ke https://github.com/yusprasetio21/tablue_tandingan. SMOKE_OK **11/11** + boot test HTTP 200 | 10:56 |
| 15 | **App live di Streamlit Cloud + Data Source Endpoint** | App online via Streamlit Community Cloud (README ada panduan deploy). Fitur baru: sumber data **REST API (endpoint JSON)** — GET read-only, flatten JSON bersarang otomatis (`data.items` dll), deteksi angka/tanggal otomatis (pandas 3 dtype `str` ditangani), Bearer token opsional session-only, cache memori TTL 5 menit. Smoke + endpoint flatten/coerce OK, boot test HTTP 200 | 11:52 |
| 16 | **Konversi ikon flat Material Symbols** | Semua emoji di UI diganti ikon flat Material Symbols (nav, judul, subheader, tombol, KPI metric, expander, info/warning, label sumber data) · bonus: pulihkan halaman **Data Explorer** yang hilang dari navigasi · hint kaleido diperbarui · auto-redeploy Streamlit Cloud | 12:32 |
| 17 | **Drag & drop shelf ala Tableau + ikon flat modern + upload CSV/Excel + uji restapi** | Komponen `components/shelf` (self-contained postMessage, tanpa import ESM -> tidak kena MIME text/html) menampilkan panel **KOLOM (14)** + zona **X / Y / WARNA**; tarik kolom / klik tombol X·Y·● berhasil (diuji: Order ID -> WARNA). ikon SVG inline Material Design flat (`_ICON` 13 ikon + `_chip` gradient #4E79A7->#6A99C9) · input file CSV/XLSX di Data Source · `url_path` eksplisit 7 halaman · fix label set_df + bug Marks Dual Axis · **REST API endpoint DIUJI LIVE**: isi URL -> Enter -> tombol "Ambil data dari endpoint" -> "Berhasil! 10 baris x 15 kolom dimuat ke memori" (jsonplaceholder /users) · auto-redeploy | 14:20 |

## 🖥️ Cara menjalankan aplikasi

```bat
C:\Users\Admin\tablue_tandingan\.venv\Scripts\streamlit.exe run C:\Users\Admin\tablue_tandingan\streamlit_app\app.py
```
Lalu buka http://localhost:8501 — langsung jalan dengan demo data.

## ✅ Tidak perlu restart — REA sudah LIVE

REA di-enable via extension manager langsung di sesi goose CLI (2026-12-30 09:57):
`rea-agents 7.2.0` + `goose-cli 1.64.0`, 288 MCP tools, doctor healthy.
Catatan: provider Ghidra/IDA/JADX belum dipasang — hanya perlu kalau mau
membongkar binary `.exe` native; jalur .twb XML + website JS tidak butuh itu.

## 📌 Status fitur Tablite vs Tableau

Lihat `docs/features_checklist.md`:
- ✅ Dashboard KPI + filter global, Chart Builder ala Show Me (9 tipe chart),
  Data Explorer + export CSV/Excel, Calculated Fields, Data Source (demo/
  PostgreSQL read-only cache memori), Write Data via Supabase REST
  (host + bearer token, session-only)
- 🔜 Berikutnya: dual-axis, crosstab penuh, story points, data blending, grouping/bins

## 🔬 Investigasi REA (berjalan — catatan lengkap: `tableau_analysis/notes.md`)

1. ✅ **Opsi A: website Tableau Public** (2026-12-30) — pertanyaan tooltip TERJAWAB:
   react-tooltip v5 + kartu putih (radius 1px, shadow berlapis, font 14px,
   tanpa panah) → sudah diimplementasikan di `core/viz.py` (hovertemplate +
   hoverlabel). Bukti: ev_770db7f… (page capture), ev_631972… (app graph),
   `tableau_analysis/trace-tooltip.json`, `Tooltip-DkG31tuu.css`.
2. ✅ **Ronde-2: viz sungguhan (Super Sample Superstore)** (2026-30-12) — halaman viz publik dibuka via Chrome CDP; DOM 2.183 node + screenshot membuktikan viz termuat. **Temuan batas**: mayoritas script renderer viz di-generate runtime (18 `disallowed_origin` + 21 `unattributed_origin`, hanya 1 script retained) → analisis statis lapisan viz tidak feasible → keputusan: implementasi fitur berbasis perilaku (bukan source). Bukti: ev_466441… (target list), ev_09ce8d… (screenshot), ev_320c0c… (page capture), ev_a867e2… (summary).
3. ✅ **Cross-filtering ala Tableau** — diimplementasikan berdasarkan perilaku Tableau (klik mark → dashboard terfilter, sumber tetap penuh) via `st.plotly_chart(..., on_select='rerun', selection_mode='points')`; state di `st.session_state.xf` — SMOKE_OK 9/9, boot test HTTP 200.
4. 🔜 Opsi B: parse `.twb`/`.twbx` (XML) — hanya kalau suatu saat ada file-nya
5. (Opsional, berat) REA → binary Desktop, butuh pasang Ghidra: `rea.tools/get-started/#ghidra`

## 📝 Catatan teknis penting

- Tableau Public Edition tidak bisa konek DB SQL (by design Tableau) —
  tidak mengapa, DB diconnect dari Streamlit, Tableau hanya objek studi.
- Data TIDAK disimpan ke disk: demo data in-memory; query DB di-cache
  memori (TTL 5 menit); kredensial Supabase hanya di `st.session_state`.
- Instalasi REA: `C:\Users\Admin\AppData\Roaming\npm\node_modules\rea-agents`
  (dijalankan via `node ... rea.mjs mcp`, terdaftar di config goose).
- Log instalasi: `tableau_install.log`, `pip_install.log`, `streamlit_test.log`.


## 18. 2027-01-01 23:25 - Chart Builder jadi workspace ala Tableau

- Panel Data (Dimensions Abc / Measures 123), shelf Columns & Rows dengan pill drag & drop, panel Filters (chip toggle), Marks card (Bar/Line/Area/Donut/Treemap/Heatmap/Scatter/Box/Histogram), Aggregation (Sum/Average/Count/Min/Max), grain tanggal (Month/Year/Quarter/Week/Day), zona Color + legend klik-toggle seri.
- Agregasi dihitung di klien JS dari rows_raw + meta (maks 1200 baris sampel) sehingga chart berubah instan saat pill di-drag; judul & legend ikut update.
- Default chart: dimensi kardinalitas 3-12 di Columns + measure pertama di Rows (mis. "Sum of Sales by Segment").
- Push ke origin main (commit 69b17ef) untuk memicu redeploy Streamlit Cloud; demo publik sementara via Cloudflare quick tunnel ke http://127.0.0.1:8511.
- REA: observasi Tableau Public (5 tab dashboard, toolbar viz, QueryBox tanggal, payload bootstrapSession 4.5MB) dicatat di tableau_analysis.
