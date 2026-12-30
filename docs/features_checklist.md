# Checklist Fitur: Tableau → Tablite (Streamlit)

Legenda: ✅ sudah dibuat · 🔜 direncanakan · 🔬 perlu investigasi REA

## Visualisasi
- [x] ✅ Bar chart (grouped, dengan color encoding)
- [x] ✅ Line chart (multi-series, markers)
- [x] ✅ Area chart
- [x] ✅ Pie / Donut
- [x] ✅ Treemap
- [x] ✅ Heatmap
- [x] ✅ Scatter plot
- [x] ✅ Box plot
- [x] ✅ Histogram
- [x] ✅ Tema visual ala Tableau (plotly_white + palet Tableau 10)
- [x] ✅ Map / choropleth (USA-states, agregasi per State — ala map Tableau)
- [x] ✅ Tooltip ala Tableau (kartu putih + header bold + measure terformat + share % — dari temuan REA Tableau Public)
- [x] ✅ Reference lines (garis rata-rata putus-putus, ala Tableau reference line)
- [x] ✅ Dual-axis chart (2 measure, sumbu kanan — ala Tableau dual axis)
- [x] ✅ Crosstab penuh (baris × kolom × measure + total + heat highlight + export CSV)

## Interaksi & Dashboard
- [x] ✅ Dashboard multi-chart + KPI cards
- [x] ✅ Filter global (tanggal + kategorikal)
- [x] ✅ Chart Builder ala "Show Me" + shelves
- [x] ✅ Cross-filtering ala Tableau (klik bar/donut → chart lain + KPI + tabel terfilter, tombol Reset — dari perilaku viz publik Tableau)
- [x] ✅ Drill-down tanggal (Year → Quarter → Month → Week → Day) di Dashboard & Chart Builder
- [x] ✅ Parameter ala Tableau (ganti Measure utama: Sales/Profit/Quantity/Discount → chart dashboard ikut berubah)
- [ ] 🔜 Story points (naratif multi-halaman)
- [ ] 🔜 Tab dashboard (multipage nav) — sudah ada st.navigation ✅

## Data
- [x] ✅ Konek database read-only (PostgreSQL/Supabase)
- [x] ✅ Cache memori ber-TTL (tidak menyimpan data)
- [x] ✅ Calculated fields (formula sederhana)
- [x] ✅ Insert opsional via Supabase REST (host + bearer token dari UI)
- [x] ✅ Data Source REST API endpoint (GET JSON read-only, flatten bersarang otomatis, deteksi angka/tanggal, Bearer token opsional, cache memori TTL)
- [ ] 🔜 Data blending (gabung 2 sumber)
- [ ] 🔜 Grouping / bins
- [ ] 🔜 Row-level security

## Utilitas
- [x] ✅ Export CSV & Excel
- [x] ✅ Pencarian teks di tabel
- [x] ✅ Export chart PNG (kaleido + Chrome sistem, resolusi 2×)
- [ ] 🔜 Theming/branding via config.toml
