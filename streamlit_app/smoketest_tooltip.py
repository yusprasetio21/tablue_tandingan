"""Smoke test: chart engine + tooltip ala Tableau (temuan REA Tableau Public)."""
import sys

sys.path.insert(0, r"C:\Users\Admin\tablue_tandingan\streamlit_app")

from core.data import make_demo_data
from core import viz

df = make_demo_data(600)

params = {
    "Bar": dict(x="Category", y="Sales", color="Region"),
    "Line": dict(x="Order Date", y="Sales", date_grain="Month"),
    "Area": dict(x="Order Date", y="Sales", color="Region", date_grain="Month"),
    "Donut": dict(x="Region", y="Sales"),
    "Treemap": dict(x="Sub-Category", y="Sales", color="Category"),
    "Heatmap": dict(x="Category", y="Sales", color="Region"),
    "Map": dict(x="State", y="Sales"),
    "Dual Axis": dict(x="Order Date", y="Sales", y2="Profit", date_grain="Month"),
    "Scatter": dict(x="Sales", y="Profit", color="Region"),
    "Box": dict(x="Category", y="Sales", color="Region"),
    "Histogram": dict(x="Sales"),
}

done = []
for ctype, kw in params.items():
    fig = viz.build_chart(df, ctype, **kw)
    assert fig is not None and len(fig.data) >= 1, ctype
    hl = fig.layout.hoverlabel
    assert hl.bgcolor == "#FFFFFF", (ctype, hl.bgcolor)
    done.append(ctype)
    print(f"{ctype}: traces={len(fig.data)} hoverlabel.bgcolor={hl.bgcolor} mode={fig.layout.hovermode}")

# Assertion perilaku tooltip
bar = viz.build_chart(df, "Bar", x="Category", y="Sales")
assert "<b>" in bar.data[0].hovertemplate and "Sum of Sales" in bar.data[0].hovertemplate
assert bar.data[0].customdata[0][1].startswith("$"), bar.data[0].customdata[0]
don = viz.build_chart(df, "Donut", x="Region", y="Sales")
assert "%{percent}" in don.data[0].hovertemplate
sc = viz.build_chart(df, "Scatter", x="Sales", y="Profit", color="Region")
assert "$%{x:,.2f}" in sc.data[0].hovertemplate
ln = viz.build_chart(df, "Line", x="Order Date", y="Sales", date_grain="Month")
assert ln.layout.hovermode == "x unified", ln.layout.hovermode

# Map: choropleth + semua lokasi valid kode USPS state
mp = viz.build_chart(df, "Map", x="State", y="Sales")
assert mp.data[0].type == "choropleth", mp.data[0].type
loc = list(mp.data[0].locations)
assert loc and all(l and len(l) == 2 for l in loc), loc[:5]
assert set(loc) <= set(viz._STATE_ABBR.values()), sorted(set(loc) - set(viz._STATE_ABBR.values()))
print("Map locations:", sorted(set(loc)))

# Reference line ala Tableau (garis rata-rata)
rb = viz.build_chart(df, "Bar", x="Category", y="Sales", ref_line=True)
assert len(rb.layout.shapes) >= 1, "reference line tidak ada"
assert rb.layout.shapes[0].type == "line"
print("Ref line y =", rb.layout.shapes[0].y0)

# Dual axis: 2 trace, sumbu kedua di kanan
da = viz.build_chart(df, "Dual Axis", x="Order Date", y="Sales", y2="Profit", date_grain="Month")
assert len(da.data) == 2, "dual axis harus 2 trace"
assert getattr(da.data[1], "yaxis", "") == "y2", da.data[1].yaxis
assert da.layout.yaxis2.overlaying == "y" and da.layout.yaxis2.side == "right"
assert da.layout.hovermode == "x unified"
print("Dual axis OK:", da.data[0].name, "|", da.data[1].name)

# Drill-down tanggal: Quarter
q = viz.build_chart(df, "Line", x="Order Date", y="Sales", date_grain="Quarter")
assert "Q" in str(q.data[0].x[0]), q.data[0].x[:3]
print("Quarter sample:", list(q.data[0].x[:2]))

# Export PNG (non-fatal kalau kaleido bermasalah)
try:
    png = bar.to_image(format="png", width=900, height=500)
    print("PNG export OK:", len(png), "bytes")
except Exception as e:
    print("PNG export dilewati (kaleido):", type(e).__name__, str(e)[:150])

print("SMOKE_OK", len(done), "tipe chart + tooltip ala Tableau")
