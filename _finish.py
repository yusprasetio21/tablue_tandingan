# -*- coding: utf-8 -*-
"""Update PROGRESS.md (timestamp + baris 16) dan hapus file temp."""
import os
import re
import sys
from datetime import datetime

try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

ROOT = r"C:\Users\Admin\tablue_tandingan"

# 1) PROGRESS.md
P = os.path.join(ROOT, "PROGRESS.md")
lines = open(P, encoding="utf-8").read().splitlines()
now = datetime.now().strftime("%Y-%m-%d %H:%M")

ts_i = next(i for i, l in enumerate(lines) if l.startswith("Terakhir diperbarui:"))
lines[ts_i] = "Terakhir diperbarui: %s WIB" % now

r15 = next(i for i, l in enumerate(lines) if l.startswith("| 15 |"))
row16 = (
    "| 16 | **Konversi ikon flat Material Symbols** | Semua emoji di UI diganti ikon flat "
    "Material Symbols (nav, judul, subheader, tombol, KPI metric, expander, info/warning, "
    "label sumber data) · bonus: pulihkan halaman **Data Explorer** yang hilang dari navigasi "
    "· hint kaleido diperbarui · auto-redeploy Streamlit Cloud | %s |"
) % now.split(" ")[1]
lines.insert(r15 + 1, row16)

open(P, "w", encoding="utf-8", newline="").write("\n".join(lines) + "\n")
print("PROGRESS.md: timestamp=%s, row16 inserted after line %d" % (now, r15 + 1))

# 2) hapus file temp
for f in ["_iconize.py", "_iconize2.py", "_iconize3.py", "_iconize4.py", "_tmp_main.txt"]:
    fp = os.path.join(ROOT, f)
    if os.path.exists(fp):
        os.remove(fp)
        print("deleted:", f)
    else:
        print("absent :", f)
