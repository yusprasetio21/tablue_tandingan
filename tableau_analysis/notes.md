# Catatan Investigasi REA — Target: Tableau

Prinsip: REA dipakai untuk **memahami perilaku** (research/interoperability),
hasil akhir ditulis ulang dari nol di Python/Streamlit.

## Target urutan murah → berat

1. 🟢 **Observasi langsung** Tableau Public Desktop (sudah terinstall)
   - Buka app, buat dashboard contoh, catat UX per fitur.
2. 🟢 **Parse file `.twb`/`.twbx`** (XML — format internal Tableau)
   - Berisi: datasource, fields, calculated fields, marks, encodings, layout.
   - Rencana: buat parser kecil di `tableau_analysis/twb_parser.py`.
3. 🟡 **REA → website Tableau Public (JS viewer)**
   - Pertanyaan investigasi:
     - Bagaimana tooltip interaktif dibangun & ditampilkan?
     - Bagaimana filter cascade dievaluasi di client?
     - Bagaimana highlight/select tersebar antar sheet (cross-filter)?
     - Bagaimana export data/image dipicu dari UI?
4. 🔴 **REA → binary Desktop (Ghidra)** — hanya untuk misteri terakhir.
   - Kandidat: bagaimana Tableau memilih default mark type dari tipe kolom.

## Setup REA (untuk agent goose)

```bash
npx rea-agents setup --client goose --yes
npx rea-agents doctor
```
Restart goose setelah setup agar MCP server `rea` aktif.

## Temuan (diisi seiring investigasi)

### 2026-12-30 — Opsi A: REA → website Tableau Public ✅ (tooltip terjawab)

**Alur REA:** Chrome CDP (port 9222, profile `.chrome-rea-profile`) →
`list_browser_targets` → `inspect_web_page` (passive) → `export_web_scripts`
→ `analyze_javascript_application` → `trace_application_feature` ("tooltip").

**Evidence REA:**
- Page capture `/app/discover`: `ev_770db7f357fe6dc57375575916b6d605dc95a94c9d8223f5eeee34e88e59a063` (12 scripts, 53 resources)
- Static JS application graph (3 source paths, 232.092 AST nodes, 1.002 findings, 10.488 relasi data-flow): `ev_631972ee1c9b920e8e002c3c19061796dda35e9518d2c9932368085821d382cc`
- Trace fitur "tooltip" (3.3 MB, 608 hit): disalin ke `tableau_analysis/trace-tooltip.json`
- Script ekstraksi: `tableau_analysis/inspect_tooltip.ps1`; CSS hasil fetch: `tableau_analysis/Tooltip-DkG31tuu.css`
- SHA-256 modul Tooltip-XRHkw-oY.js = `346e285a9cf025a72463262b714b0363c20c3495935531fb1bf39c0ac4c9c3d6`

**Temuan:**
1. **Arsitektur web app**: Vite/Rollup; entry `main-PFHc3rlr.js` → `app-DLwDXDKS.js` (1,09 MB). Routes kosong (React Router minified tidak terdeteksi heuristic — bukan keanehan target).
2. **Tooltip = fitur first-class**: chunk terpisah `Tooltip-XRHkw-oY.js` (52.543 B, 52 export) + CSS `Tooltip-DkG31tuu.css` (1.492 B); di-import app bundle sebagai `Tooltip_module_default` (rea: `resolution_status: resolved`).
3. **Engine = react-tooltip v5**: string `--rt-arrow-size` (CSS var khas react-tooltip) di modul; pemakaian di app bundle memakai props `{id, place, clickable, noArrow, disableStyleInjection, openOnClick, opacity, isOpen, setIsOpen}` + atribut `data-tooltip-id`, `data-tooltip-variant="light"`.
4. **Styling kartu tooltip** (dari CSS):
   - background putih (dark theme: `var(--color-background)`)
   - `border-radius: 1px !important` (sudut hampir tajam — ciri visual Tableau)
   - `box-shadow: 0 0 2px #18181814, 0 2px 4px 1px #18181829` (shadow berlapis halus)
   - `font-size: .875rem` (14px), `z-index: 7`, `max-width: 150px` (varian header: none)
   - panah disembunyikan (`:before { border: 0 }`)
5. **Batas temuan (jujur)**: `/app/discover` = site shell. Tooltip **data-point** di dalam viz dirender oleh lapisan viz (frame/web component) yang tidak termuat di halaman discover. Untuk perilaku tooltip data-viz (agregasi di tooltip, "View Data", command) perlu observasi halaman viz sungguhan.
6. **Implementasi di Tablite** (`core/viz.py`): hoverlabel putih + border `#BFBFBF` + font Segoe UI; hovertemplate per tipe chart (header bold, baris measure terformat, deteksi uang otomatis Sales/Profit/dll, share % untuk Donut); `hovermode: x unified` untuk Line/Area (dulu tidak pernah aktif karena cek `type in ("line","area")` padahal px.line menghasilkan `type: scatter` — diperbaiki lewat cek `mode`). Box-shadow/radius penuh tidak bisa dari Plotly hoverlabel → paritas visual ±90%.

### 2026-12-30 — Ronde-2: halaman viz sungguhan + keputusan cross-filtering ✅

**Setup:** viz publik dicari via DuckDuckGo HTML (tanpa API key, script `search_ddg.ps1`)
→ dipilih `https://public.tableau.com/views/SuperSampleSuperstore/SuperDescriptive?:showVizHome=no`
→ dibuka di Chrome CDP (profile terpisah, script `start_chrome.ps1`).

**Evidence REA (halaman viz):**
- Target list: `ev_46644181628a831f6425d10b2928863fe382f8a107fec29739d665d8955860e2`
- Screenshot viewport (130.312 B PNG, sha `88410c87767f3a7a…`, viz terlihat termuat): `ev_09ce8de25c9d4971eafce04a246b5398c7b188b1f982736664870cb6b4b22135`
- Page capture (DOM 2.183 node, title "Workbook: Super Sample Superstore"): `ev_320c0cc362e1d2d931f79b20719d7325f7a46b6cf7b57ce67d2122ffa095e6e6` (summary `ev_a867e21353edcf8786242a8e6e984f0d200d1b0b1999220b491da463c4faacdf`)

**Temuan:**
1. **Halaman viz = document shell + renderer runtime-generated.** Dari 40 script halaman:
   18 `disallowed_origin` + 21 `unattributed_origin`, hanya 1 script retained.
   Artinya modul renderer viz Tableau di-inject/di-build saat runtime (blob/injected)
   — tidak ada sumber statis yang bisa diekspor untuk lapisan viz.
2. **Batas analisis statis tercapai dan didokumentasikan.** Lanjut ke lapisan binary
   (Ghidra) tidak sebanding untuk fitur interaksi UI. Keputusan: **pivot ke
   implementasi berbasis perilaku** (observasi perilaku Tableau → tulis ulang di
   Streamlit), yang memang prinsip project ini.
3. **Perilaku cross-filter Tableau** (dari umum + observasi halaman viz):
   klik mark → dashboard lain terfilter ke nilai mark tsb; chart sumber tetap
   menampilkan semua data (mark terpilih di-highlight) sehingga user bisa klik
   kategori lain tanpa reset; klik lagi/Reset mengembalikan.
4. **Implementasi di Tablite** (`app.py` v0.2, 418 baris):
   - `st.plotly_chart(fig, on_select='rerun', selection_mode='points', key=…)`
     → selection dict; `selection.points[].customdata[0]` = nilai kategori
     (karena semua chart dijaga punya kolom `_x` di `custom_data`).
   - State: `st.session_state.xf = {col, val, src}`; helper `xf_on(frame, skip_src)`
     — chart sumber pakai data penuh, chart lain + KPI + tabel + scatter pakai
     data terfilter; `set_df()` me-reset `xf` saat ganti sumber data.
   - Bar (Category) & Donut (Region) jadi sumber klik; tombol Reset + chip info.
   - Validasi: py_compile COMPILE_OK, smoke 9/9, boot test port 8599 → HTTP 200.

**Langkah berikutnya (roadmap):** map/choropleth, drill-down hierarki, parameter
(dynamic measure switch), reference lines, crosstab, export PNG.
