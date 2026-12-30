"""Chart engine bergaya Tableau: satu fungsi `build_chart` untuk semua tipe viz.

Mengimplementasikan konsep 'shelf' Tableau (Columns / Rows / Color / Marks)
plus tooltip ala Tableau Public. Temuan REA (2026-12-30):
  - Tooltip di web Tableau Public = modul first-class (Tooltip-XRHkw-oY.js,
    engine react-tooltip v5 -- tanda: CSS var --rt-arrow-size dan API
    data-tooltip-id / variant=light / place / clickable / noArrow / isOpen).
  - Kartu tooltip (Tooltip-DkG31tuu.css): background putih, border-radius 1px,
    box-shadow berlapis (0 0 2px #18181814, 0 2px 4px 1px #18181829),
    font 0.875rem, panah disembunyikan.
  Paritas di Plotly: hoverlabel putih + hovertemplate header bold & baris
  measure terformat (box-shadow/radius penuh tidak didukung hoverlabel Plotly).
"""
from __future__ import annotations

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

TAB_BLUE = "#4E79A7"
PALETTE = [
    "#4E79A7", "#F28E2B", "#E15759", "#76B7B2", "#59A14F",
    "#EDC948", "#B07AA1", "#FF9DA7", "#9C755F", "#BAB0AC",
]

# Kartu tooltip ala Tableau Public (dari Tooltip-DkG31tuu.css via REA)
TOOLTIP_BG = "#FFFFFF"
TOOLTIP_BORDER = "#BFBFBF"

AGG_MAP = {"Sum": "sum", "Average": "mean", "Count": "count", "Min": "min", "Max": "max"}

_MONEY_HINTS = ("sales", "profit", "revenue", "price", "cost", "amount")

# Kode USPS negara bagian AS (untuk choropleth ala Tableau map)
_STATE_ABBR = {
    "Alabama": "AL", "Alaska": "AK", "Arizona": "AZ", "Arkansas": "AR",
    "California": "CA", "Colorado": "CO", "Connecticut": "CT", "Delaware": "DE",
    "Florida": "FL", "Georgia": "GA", "Hawaii": "HI", "Idaho": "ID",
    "Illinois": "IL", "Indiana": "IN", "Iowa": "IA", "Kansas": "KS",
    "Kentucky": "KY", "Louisiana": "LA", "Maine": "ME", "Maryland": "MD",
    "Massachusetts": "MA", "Michigan": "MI", "Minnesota": "MN", "Mississippi": "MS",
    "Missouri": "MO", "Montana": "MT", "Nebraska": "NE", "Nevada": "NV",
    "New Hampshire": "NH", "New Jersey": "NJ", "New Mexico": "NM", "New York": "NY",
    "North Carolina": "NC", "North Dakota": "ND", "Ohio": "OH", "Oklahoma": "OK",
    "Oregon": "OR", "Pennsylvania": "PA", "Rhode Island": "RI", "South Carolina": "SC",
    "South Dakota": "SD", "Tennessee": "TN", "Texas": "TX", "Utah": "UT",
    "Vermont": "VT", "Virginia": "VA", "Washington": "WA", "West Virginia": "WV",
    "Wisconsin": "WI", "Wyoming": "WY", "District Of Columbia": "DC",
}


def apply_tableau_theme(fig, title: str | None = None):
    t0 = fig.data[0] if len(fig.data) else None
    t0_type = getattr(t0, "type", "") if t0 is not None else ""
    t0_mode = (getattr(t0, "mode", "") or "") if t0 is not None else ""
    unified = t0_type in ("line", "area") or (t0_type == "scatter" and "lines" in t0_mode)
    fig.update_layout(
        template="plotly_white",
        font=dict(family="Segoe UI, Arial", size=13, color="#333333"),
        margin=dict(l=40, r=20, t=45, b=45),
        title=dict(text=title, x=0, xanchor="left"),
        colorway=PALETTE,
        legend=dict(orientation="h", y=-0.15, title=""),
        hovermode="x unified" if unified else "closest",
        hoverlabel=dict(
            bgcolor=TOOLTIP_BG,
            bordercolor=TOOLTIP_BORDER,
            font=dict(family="Segoe UI, Arial, sans-serif", size=13, color="#333333"),
        ),
    )
    fig.update_xaxes(showgrid=True, gridcolor="#E8E8E8", linecolor="#C0C0C0", zeroline=False)
    fig.update_yaxes(showgrid=True, gridcolor="#E8E8E8", linecolor="#C0C0C0", zeroline=False)
    return fig


def _is_money(name: str | None) -> bool:
    n = (name or "").lower()
    return any(k in n for k in _MONEY_HINTS)


def _fmt_val(v, money: bool) -> str:
    """Angka ala Tableau: pemisah ribuan, tanpa nol ekor, '$' bila ukuran uang."""
    try:
        f = float(v)
    except (TypeError, ValueError):
        return str(v)
    s = f"{f:,.2f}".rstrip("0").rstrip(".")
    return ("$" + s) if money else s


def _add_fmt(df: pd.DataFrame, value_label: str) -> pd.DataFrame:
    out = df.copy()
    out["_fmt"] = [_fmt_val(v, _is_money(value_label)) for v in out[value_label]]
    return out


def _date_dim(s: pd.Series, grain: str) -> pd.Series:
    """Ubah kolom tanggal jadi dimensi ber-grain (ala Tableau date part)."""
    if pd.api.types.is_datetime64_any_dtype(s):
        if grain == "Year":
            return s.dt.year.astype(str)
        if grain == "Quarter":
            return s.dt.to_period("Q").astype(str)
        if grain == "Week":
            return s.dt.to_period("W").astype(str)
        if grain == "Day":
            return s.dt.to_period("D").astype(str)
        return s.dt.to_period("M").astype(str)  # Month (default)
    return s


def _aggregate(df: pd.DataFrame, dims: list[str], measure: str | None, agg: str) -> pd.DataFrame:
    if measure is None:
        out = df.groupby(dims, dropna=False).size().reset_index(name="Count")
        return out
    out = df.groupby(dims, dropna=False)[measure].agg(AGG_MAP[agg]).reset_index()
    out = out.rename(columns={measure: f"{agg} of {measure}"})
    return out


def build_chart(
    df: pd.DataFrame,
    chart_type: str,
    x: str | None = None,
    y: str | None = None,
    y2: str | None = None,
    agg: str = "Sum",
    color: str | None = None,
    date_grain: str = "Month",
    sort_desc: bool = True,
    ref_line: bool = False,
    title: str | None = None,
):
    """Bangun figure Plotly dengan semantik ala Tableau.

    - Bar/Line/Area/Donut/Treemap/Map: otomatis agregasi (atau Count bila y kosong).
    - Scatter/Box/Histogram: pakai baris mentah.
    - Semua tipe mendapat tooltip ala Tableau (hoverlabel putih + header bold).
    """
    d = df.copy()
    value_label = None

    if chart_type in ("Bar", "Line", "Area", "Donut", "Treemap", "Heatmap", "Map"):
        if x is None:
            if chart_type == "Map":
                geo_names = ("state", "states", "province")
                x = next((c for c in d.columns if c.lower() in geo_names), d.columns[0])
            else:
                x = d.columns[0]
        d["_x"] = _date_dim(d[x], date_grain)
        dims = ["_x"]
        if chart_type in ("Heatmap", "Treemap") and color:
            dims = ["_x", color]
        agg_df = _aggregate(d, dims, y, agg)
        value_label = agg_df.columns[-1]
        if chart_type in ("Bar", "Line", "Area") and color:
            agg_df = _aggregate(d, ["_x", color], y, agg)
        if sort_desc and chart_type in ("Bar", "Donut", "Treemap"):
            agg_df = agg_df.sort_values(value_label, ascending=False)

    if chart_type == "Bar":
        agg_df = _add_fmt(agg_df, value_label)
        if color:
            fig = px.bar(agg_df, x="_x", y=value_label, color=color, barmode="group",
                         custom_data=["_x", color, "_fmt"])
            fig.update_traces(hovertemplate=(
                f"<b>%{{customdata[0]}}</b><br>{value_label}: %{{customdata[2]}}"
                f"<br>{color}: %{{customdata[1]}}<extra></extra>"))
        else:
            fig = px.bar(agg_df, x="_x", y=value_label, color_discrete_sequence=[TAB_BLUE],
                         custom_data=["_x", "_fmt"])
            fig.update_traces(hovertemplate=(
                f"<b>%{{customdata[0]}}</b><br>{value_label}: %{{customdata[1]}}<extra></extra>"))
    elif chart_type == "Line":
        agg_df = agg_df.sort_values("_x")
        agg_df = _add_fmt(agg_df, value_label)
        fig = px.line(agg_df, x="_x", y=value_label, color=color, markers=True,
                      custom_data=["_fmt"])
        if color:
            fig.update_traces(hovertemplate=(
                f"<b>%{{fullData.name}}</b><br>{value_label}: %{{customdata[0]}}<extra></extra>"))
        else:
            fig.update_traces(hovertemplate=(
                f"<b>%{{x}}</b><br>{value_label}: %{{customdata[0]}}<extra></extra>"))
    elif chart_type == "Area":
        agg_df = agg_df.sort_values("_x")
        agg_df = _add_fmt(agg_df, value_label)
        fig = px.area(agg_df, x="_x", y=value_label, color=color, custom_data=["_fmt"])
        if color:
            fig.update_traces(hovertemplate=(
                f"<b>%{{fullData.name}}</b><br>{value_label}: %{{customdata[0]}}<extra></extra>"))
        else:
            fig.update_traces(hovertemplate=(
                f"<b>%{{x}}</b><br>{value_label}: %{{customdata[0]}}<extra></extra>"))
    elif chart_type in ("Donut", "Pie"):
        pie_df = _aggregate(d, ["_x"], y, agg)
        pie_df = pie_df.sort_values(pie_df.columns[-1], ascending=False)
        value_label = pie_df.columns[-1]
        pie_df = _add_fmt(pie_df, value_label)
        fig = px.pie(pie_df, names="_x", values=value_label,
                     hole=0.55 if chart_type == "Donut" else 0, custom_data=["_x", "_fmt"])
        fig.update_traces(hovertemplate=(
            f"<b>%{{label}}</b><br>{value_label}: %{{customdata[1]}}"
            f"<br>Share: %{{percent}}<extra></extra>"))
    elif chart_type == "Treemap":
        path = [color, "_x"] if color else ["_x"]
        agg_df = _add_fmt(agg_df, value_label)
        fig = px.treemap(agg_df, path=path, values=value_label, custom_data=["_fmt"])
        fig.update_traces(hovertemplate=(
            f"<b>%{{label}}</b><br>{value_label}: %{{customdata[0]}}<extra></extra>"))
    elif chart_type == "Heatmap":
        hm = _aggregate(d, ["_x", color], y, agg)
        pivot = hm.pivot(index=color, columns="_x", values=hm.columns[-1])
        fig = px.imshow(pivot, aspect="auto", color_continuous_scale="Blues")
        zf = "%{z:,.2f}" if _is_money(value_label) else "%{z}"
        fig.update_traces(hovertemplate=(
            f"<b>%{{x}}</b><br>{color}: %{{y}}<br>{value_label}: {zf}<extra></extra>"))
    elif chart_type == "Map":
        def _state_code(s):
            t = str(s).strip()
            if t.upper() in _STATE_ABBR.values():
                return t.upper()
            return _STATE_ABBR.get(t.title())
        agg_df["_loc"] = agg_df["_x"].map(_state_code)
        agg_df = agg_df[agg_df["_loc"].notna()]
        agg_df = _add_fmt(agg_df, value_label)
        fig = px.choropleth(agg_df, locations="_loc", locationmode="USA-states",
                            color=value_label, scope="usa",
                            color_continuous_scale="Blues",
                            custom_data=["_x", "_fmt"])
        fig.update_traces(
            marker_line_color="#FFFFFF", marker_line_width=0.6,
            hovertemplate=(f"<b>%{{customdata[0]}}</b><br>{value_label}: %{{customdata[1]}}"
                           f"<extra></extra>"))
        fig.update_layout(geo=dict(bgcolor="rgba(0,0,0,0)", lakecolor="#FFFFFF",
                                   showlakes=True))
    elif chart_type == "Dual Axis":
        if not y2 or y2 == y:
            raise ValueError("Dual Axis butuh measure kedua (y2) yang berbeda dari measure utama")
        if x is None:
            x = d.columns[0]
        d["_x"] = _date_dim(d[x], date_grain)
        a1 = _aggregate(d, ["_x"], y, agg).sort_values("_x")
        a2 = _aggregate(d, ["_x"], y2, agg).sort_values("_x")
        value_label = a1.columns[-1]
        v2_label = a2.columns[-1]
        a1 = _add_fmt(a1, value_label)
        a2 = _add_fmt(a2, v2_label)
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=a1["_x"], y=a1[value_label], mode="lines+markers", name=value_label,
            line=dict(color=TAB_BLUE), customdata=a1[["_fmt"]],
            hovertemplate=f"<b>%{{x}}</b><br>{value_label}: %{{customdata[0]}}<extra></extra>"))
        fig.add_trace(go.Scatter(
            x=a2["_x"], y=a2[v2_label], mode="lines+markers", name=v2_label, yaxis="y2",
            line=dict(color=PALETTE[1]), customdata=a2[["_fmt"]],
            hovertemplate=f"<b>%{{x}}</b><br>{v2_label}: %{{customdata[0]}}<extra></extra>"))
        fig.update_layout(
            yaxis=dict(title=value_label),
            yaxis2=dict(overlaying="y", side="right", title=v2_label, showgrid=False),
            legend=dict(orientation="h", y=-0.15, title=""))
    elif chart_type == "Scatter":
        if x is None or y is None:
            num = d.select_dtypes("number").columns
            x, y = num[0], num[min(1, len(num) - 1)]
        fig = px.scatter(d, x=x, y=y, color=color, opacity=0.7)
        fx = "$%{x:,.2f}" if _is_money(x) else "%{x:,.2f}"
        fy = "$%{y:,.2f}" if _is_money(y) else "%{y:,.2f}"
        head = "<b>%{fullData.name}</b>" if color else f"<b>{y}</b>"
        fig.update_traces(hovertemplate=f"{head}<br>{x}: {fx}<br>{y}: {fy}<extra></extra>")
    elif chart_type == "Box":
        fig = px.box(d, x=x, y=y, color=color, points="outliers")
    elif chart_type == "Histogram":
        if x is None:
            x = d.select_dtypes("number").columns[0]
        fig = px.histogram(d, x=x, color=color, nbins=40, barmode="overlay")
    else:
        raise ValueError(f"Tipe chart tidak dikenal: {chart_type}")

    if ref_line and chart_type in ("Bar", "Line") and value_label:
        avg = pd.to_numeric(agg_df[value_label], errors="coerce").mean()
        fig.add_hline(
            y=float(avg), line_dash="dash", line_color="#7F7F7F", line_width=1.4,
            annotation_text=f"avg {_fmt_val(avg, _is_money(value_label))}",
            annotation_position="top right",
            annotation_font=dict(size=11, color="#7F7F7F"),
        )

    return apply_tableau_theme(fig, title)
