"""Tablite — Tableau-tandingan, dibangun di Streamlit.

Fitur ala Tableau:
- Dashboard KPI + filter global + cross-filtering (klik chart -> chart lain ikut filter)
- Chart Builder ala 'Show Me' + shelves (Columns/Rows/Color/Marks)
- Data Explorer (tabel interaktif + export CSV/Excel)
- Calculated Fields (pandas eval dengan whitelist karakter)
- Write Data via Supabase REST (host + bearer token dari UI, session-only)
- Data Source (demo / PostgreSQL read-only, cache memori ber-TTL)

Prinsip data: TIDAK ADA data yang disimpan ke disk.
"""
from __future__ import annotations

import io
import re
from pathlib import Path

import pandas as pd
import streamlit as st
from streamlit.components.v1 import declare_component

from core import data as core_data
from core import supabase_io
from core import viz

st.set_page_config(page_title="Tablite", page_icon="📊", layout="wide")

_SHELF = declare_component(
    "shelf_builder",
    path=str(Path(__file__).parent / "components" / "shelf"),
)

# --- Ikon flat & modern: inline SVG (Material Design) - tanpa CDN -----------
_TAB_BLUE = "#4E79A7"
_TAB_BLUE2 = "#6A99C9"

_ICON = {
    "space_dashboard": "M3 13h8V3H3v10zm0 8h8v-6H3v6zm10 0h8V11h-8v10zm0-18v6h8V3h-8z",
    "insert_chart": (
        "M19 3H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2z"
        "M9 17H7v-7h2v7zm4 0h-2V7h2v10zm4 0h-2v-4h2v4z"
    ),
    "grid_on": (
        "M20 2H4c-1.1 0-2 .9-2 2v16c0 1.1.9 2 2 2h16c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2z"
        "M8 20H4v-4h4v4zm0-6H4v-4h4v4zm0-6H4V4h4v4zm6 12h-4v-4h4v4zm0-6h-4v-4h4v4z"
        "m0-6h-4V4h4v4zm6 12h-4v-4h4v4zm0-6h-4v-4h4v4zm0-6h-4V4h4v4z"
    ),
    "manage_search": (
        "M15.5 14h-.79l-.28-.27C15.41 12.59 16 11.11 16 9.5 16 5.91 13.09 3 9.5 3S3 5.91 3 9.5 "
        "5.91 16 9.5 16c1.61 0 3.09-.59 4.23-1.57l.27.28v.79l5 4.99L20.49 19l-4.99-5zm-6 0"
        "C7.01 14 5 11.99 5 9.5S7.01 5 9.5 5 14 7.01 14 9.5 11.99 14 9.5 14z"
    ),
    "calculate": "M18 4H6v2l6.5 6L6 18v2h12v-3h-7l5-5-5-5h7V4z",
    "edit_note": (
        "M3 17.25V21h3.75L17.81 9.94l-3.75-3.75L3 17.25zM20.71 7.04c.39-.39.39-1.02 0-1.41"
        "l-2.34-2.34c-.39-.39-1.02-.39-1.41 0l-1.83 1.83 3.75 3.75 1.83-1.83z"
    ),
    "database": "M2 20h20v-4H2v4zm2-3h2v2H4v-2zM2 4v4h20V4H2zm4 3H4V5h2v2zm-4 7h20v-4H2v4zm2-3h2v2H4v-2z",
    "filter_alt": "M10 18h4v-2h-4v2zM3 6v2h18V6H3zm3 7h12v-2H6v2z",
    "tune": (
        "M3 17v2h6v-2H3zM3 5v2h10V5H3zm10 16v-2h8v-2h-8v-2h-2v6h2zM7 9v2H3v2h4v2h2V9H7z"
        "m14 4v-2H11v2h10zm-6-4h2V7h4V5h-4V3h-2v6z"
    ),
    "table_rows": "M3 13h2v-2H3v2zm0 4h2v-2H3v2zm0-8h2V7H3v2zm4 4h14v-2H7v2zm0 4h14v-2H7v2zm0-10v2h14V7H7z",
    "visibility": (
        "M12 4.5C7 4.5 2.73 7.61 1 12c1.73 4.39 6 7.5 11 7.5s9.27-3.11 11-7.5c-1.73-4.39-6-7.5-11-7.5z"
        "M12 17c-2.76 0-5-2.24-5-5s2.24-5 5-5 5 2.24 5 5-2.24 5-5 5zm0-8c-1.66 0-3 1.34-3 3"
        "s1.34 3 3 3 3-1.34 3-3-1.34-3-3-3z"
    ),
    "post_add": (
        "M19 3H5c-1.1 0-2 .9-2 2v14c0 1.1.9 2 2 2h14c1.1 0 2-.9 2-2V5c0-1.1-.9-2-2-2z"
        "m-2 10h-4v4h-2v-4H7v-2h4V7h2v4h4v2z"
    ),
    "format_list_bulleted": (
        "M4 10.5c-.83 0-1.5.67-1.5 1.5s.67 1.5 1.5 1.5 1.5-.67 1.5-1.5-.67-1.5-1.5-1.5z"
        "m0-6c-.83 0-1.5.67-1.5 1.5S3.17 7.5 4 7.5 5.5 6.83 5.5 6 4.83 4.5 4 4.5zm0 12"
        "c-.83 0-1.5.68-1.5 1.5s.68 1.5 1.5 1.5 1.5-.68 1.5-1.5-.67-1.5-1.5-1.5zM7 19h14v-2H7v2z"
        "m0-6h14v-2H7v2zm0-8v2h14V5H7z"
    ),
}


def _chip(icon: str, size: int = 36) -> str:
    """Chip gradient biru + ikon SVG putih (gaya SaaS modern, render di mana saja)."""
    isz = int(size * 0.55)
    return (
        f'<span style="display:inline-flex;align-items:center;justify-content:center;'
        f'width:{size}px;height:{size}px;border-radius:{max(8, size // 3)}px;'
        f'background:linear-gradient(135deg,{_TAB_BLUE},{_TAB_BLUE2});'
        f'box-shadow:0 2px 6px rgba(46,74,105,.28);flex:0 0 auto">'
        f'<svg width="{isz}" height="{isz}" viewBox="0 0 24 24" fill="#FFFFFF">'
        f'<path d="{_ICON[icon]}"/></svg></span>'
    )


def _chip_soft(icon: str, size: int = 28) -> str:
    """Chip tint lembut untuk subheader."""
    isz = int(size * 0.6)
    return (
        f'<span style="display:inline-flex;align-items:center;justify-content:center;'
        f'width:{size}px;height:{size}px;border-radius:{max(7, size // 3)}px;'
        f'background:rgba(78,121,167,.14);flex:0 0 auto">'
        f'<svg width="{isz}" height="{isz}" viewBox="0 0 24 24" fill="{_TAB_BLUE}">'
        f'<path d="{_ICON[icon]}"/></svg></span>'
    )


def page_title(icon: str, text: str):
    """Judul halaman: chip gradient + ikon SVG + teks."""
    st.markdown(
        f'<h1 style="display:flex;align-items:center;gap:12px;'
        f'margin:0.2rem 0 0.55rem 0;">{_chip(icon, 38)}<span>{text}</span></h1>',
        unsafe_allow_html=True,
    )


def sub_title(icon: str, text: str):
    st.markdown(
        f'<h3 style="display:flex;align-items:center;gap:9px;'
        f'margin:1rem 0 0.35rem 0;">{_chip_soft(icon, 27)}<span>{text}</span></h3>',
        unsafe_allow_html=True,
    )


# ------------------------------------------------------------------ helpers
def ensure_state():
    ss = st.session_state
    if "df" not in ss:
        ss.df = core_data.make_demo_data()
        ss.source_label = "Demo data (Superstore-like, 2.000 baris)"
    ss.setdefault("calc_fields", [])
    ss.setdefault("sb_host", "")
    ss.setdefault("sb_table", "")


def get_df() -> pd.DataFrame:
    return st.session_state.df


def set_df(df: pd.DataFrame, label: str):
    st.session_state.df = df
    st.session_state.source_label = label
    st.session_state.calc_fields = []  # reset calculated fields saat ganti sumber
    st.session_state.pop("xf", None)   # reset cross-filter saat ganti sumber


def export_bytes(df: pd.DataFrame, fmt: str) -> bytes:
    if fmt.startswith("Excel"):
        buf = io.BytesIO()
        with pd.ExcelWriter(buf, engine="openpyxl") as writer:
            df.to_excel(writer, index=False)
        return buf.getvalue()
    return df.to_csv(index=False).encode("utf-8")


def _coerce(v: str):
    for cast in (int, float):
        try:
            return cast(v)
        except ValueError:
            pass
    if v.lower() in ("true", "false"):
        return v.lower() == "true"
    if v.lower() in ("null", "none", ""):
        return None
    return v


SAFE_EXPR = re.compile(r"^[A-Za-z0-9_ ()+\-*/.%]+$")


def _points_of(sel):
    """Ambil daftar titik terpilih dari hasil st.plotly_chart(on_select=...)."""
    if not sel:
        return []
    s = sel.get("selection", sel) if isinstance(sel, dict) else getattr(sel, "selection", None)
    if isinstance(s, dict):
        return s.get("points") or []
    return getattr(s, "points", None) or []


def _point_val(points):
    """Nilai kategori dari titik pertama (customdata[0] — mapping shelf Tableau)."""
    for p in points:
        if not isinstance(p, dict):
            continue
        cd = p.get("customdata")
        if isinstance(cd, (list, tuple)) and cd and cd[0] is not None:
            return cd[0]
        if p.get("x") is not None:
            return p["x"]
    return None


# ------------------------------------------------------------------- pages
def page_dashboard():
    page_title("space_dashboard", "Dashboard")
    df = get_df()

    # ---- filter global (sidebar) -----------------------------------------
    with st.sidebar:
        sub_title("filter_alt", "Filter global")
        date_col = next(
            (c for c in df.columns if pd.api.types.is_datetime64_any_dtype(df[c])), None
        )
        f_dates = None
        if date_col:
            dmin, dmax = df[date_col].min().date(), df[date_col].max().date()
            picked = st.date_input("Rentang tanggal", (dmin, dmax), min_value=dmin, max_value=dmax)
            f_dates = picked if isinstance(picked, tuple) and len(picked) == 2 else None

        cat_cols = [c for c in df.columns if df[c].dtype == object and df[c].nunique(dropna=True) <= 30]
        f_cats = {}
        for c in cat_cols[:4]:
            sel = st.multiselect(c, sorted(df[c].dropna().unique().tolist()))
            if sel:
                f_cats[c] = sel

        sub_title("tune", "Parameter")
        m_opts = [c for c in ("Sales", "Profit", "Quantity", "Discount") if c in df.columns]
        if not m_opts:
            m_opts = df.select_dtypes("number").columns.tolist()[:3]
        st.selectbox("Measure utama (dipakai chart dashboard)", m_opts, key="param_measure")

    d = df
    if date_col and f_dates:
        d = d[(d[date_col].dt.date >= f_dates[0]) & (d[date_col].dt.date <= f_dates[1])]
    for c, sel in f_cats.items():
        d = d[d[c].isin(sel)]

    if d.empty:
        st.warning("Tidak ada baris yang cocok dengan filter.")
        return

    # ---- cross-filter ala Tableau (klik chart -> chart lain ikut filter) ---
    xf = st.session_state.get("xf")

    def xf_on(frame: pd.DataFrame, skip_src: str | None = None) -> pd.DataFrame:
        """Terapkan cross-filter aktif ke frame (chart sumber tetap penuh)."""
        if xf and xf.get("src") != skip_src:
            c, v = xf["col"], xf["val"]
            if c in frame.columns:
                return frame[frame[c] == v]
        return frame

    if xf:
        st.info(
            f"Cross-filter aktif: **{xf['col']} = {xf['val']}** — klik kategori lain di chart "
            "untuk mengganti, atau tombol di bawah untuk menghapus.",
            icon=":material/filter_alt:",
        )
        if st.button(":material/restart_alt: Reset klik-chart"):
            st.session_state.xf = None
            st.rerun()

    dk = xf_on(d)  # data yang ikut SEMUA cross-filter (KPI, line, scatter, tabel)

    nums = dk.select_dtypes("number").columns.tolist()
    sales_col = "Sales" if "Sales" in dk else (nums[0] if nums else None)
    profit_col = "Profit" if "Profit" in dk else (nums[1] if len(nums) > 1 else None)

    main_measure = st.session_state.get("param_measure") or sales_col
    st.caption(f"Parameter aktif: **Measure = {main_measure}** — dipakai chart di bawah (ala parameter Tableau)")

    # ---- KPI cards ---------------------------------------------------------
    k1, k2, k3, k4 = st.columns(4)
    if sales_col:
        with k1:
            with st.container(border=True):
                st.metric(f"Total {sales_col}", f"{dk[sales_col].sum():,.0f}")
    if profit_col:
        with k2:
            with st.container(border=True):
                st.metric(f"Total {profit_col}", f"{dk[profit_col].sum():,.0f}")
    if sales_col and profit_col:
        ratio = dk[profit_col].sum() / dk[sales_col].sum() if dk[sales_col].sum() else 0
        with k3:
            with st.container(border=True):
                st.metric("Profit Ratio", f"{ratio:.1%}")
    with k4:
        with st.container(border=True):
            st.metric("Jumlah baris", f"{len(dk):,}")

    # ---- 4 chart utama -----------------------------------------------------
    cats = [c for c in d.columns if d[c].dtype == object and d[c].nunique() <= 30]
    top_cat = "Category" if "Category" in d else (cats[0] if cats else None)
    reg_cat = "Region" if "Region" in d else (cats[1] if len(cats) > 1 else None)

    c1, c2 = st.columns(2)
    with c1:
        if top_cat and sales_col:
            fig = viz.build_chart(xf_on(d, "bar"), "Bar", x=top_cat, y=main_measure, agg="Sum",
                                  ref_line=True,
                                  title=f"{main_measure} by {top_cat} (klik batang untuk cross-filter)")
            sel = st.plotly_chart(fig, use_container_width=True, on_select="rerun",
                                  selection_mode="points", key="xf_bar")
            v = _point_val(_points_of(sel))
            if v is not None:
                st.session_state.xf = {"col": top_cat, "val": v, "src": "bar"}
    with c2:
        if date_col and main_measure:
            grain = st.selectbox("Drill-down tanggal (Year → Day)",
                                 ["Year", "Quarter", "Month", "Week", "Day"], index=2,
                                 key="dash_grain")
            fig = viz.build_chart(dk, "Line", x=date_col, y=main_measure, agg="Sum", date_grain=grain,
                                  title=f"{main_measure} per {grain.lower()}")
            st.plotly_chart(fig, use_container_width=True)

    c3, c4 = st.columns(2)
    with c3:
        if reg_cat and sales_col:
            fig = viz.build_chart(xf_on(d, "donut"), "Donut", x=reg_cat, y=main_measure, agg="Sum",
                                  title=f"{main_measure} by {reg_cat} (klik irisan untuk cross-filter)")
            sel = st.plotly_chart(fig, use_container_width=True, on_select="rerun",
                                  selection_mode="points", key="xf_donut")
            v = _point_val(_points_of(sel))
            if v is not None:
                st.session_state.xf = {"col": reg_cat, "val": v, "src": "donut"}
    with c4:
        if sales_col and profit_col:
            fig = viz.build_chart(dk, "Scatter", x=sales_col, y=profit_col, title=f"{profit_col} vs {sales_col}")
            st.plotly_chart(fig, use_container_width=True)

    state_col = next((c for c in d.columns if c.lower() == "state"), None)
    if state_col and main_measure:
        fig = viz.build_chart(dk, "Map", x=state_col, y=main_measure, agg="Sum",
                              title=f"{main_measure} by {state_col}")
        st.plotly_chart(fig, use_container_width=True)

    sub_title("table_rows", "10 data terakhir")
    st.dataframe(dk.tail(10), use_container_width=True, hide_index=True)


_WS_MAX_ROWS = 1200  # baris mentah dikirim ke komponen (chart tetap pakai agregasi JS)


def _ws_payload(df: pd.DataFrame):
    """Paket ringkas untuk workspace ala Tableau: baris mentah + metadata kolom."""
    d = df
    if len(d) > _WS_MAX_ROWS:
        d = d.sample(_WS_MAX_ROWS, random_state=7).sort_index()
    kinds, distinct = {}, {}
    for c in d.columns:
        s = d[c]
        if pd.api.types.is_datetime64_any_dtype(s):
            kinds[c] = "datetime"
        elif pd.api.types.is_numeric_dtype(s):
            kinds[c] = "num"
        else:
            kinds[c] = "dim"
            try:
                vals = s.dropna().astype(str).unique().tolist()
                if len(vals) <= 14:
                    distinct[c] = sorted(vals)
            except Exception:
                pass

    def conv(v):
        try:
            if pd.isna(v):
                return None
        except Exception:
            pass
        if isinstance(v, (pd.Timestamp,)):
            return v.strftime("%Y-%m-%d")
        if hasattr(v, "item"):
            try:
                return v.item()
            except Exception:
                return str(v)
        if isinstance(v, (int, float, str, bool)) or v is None:
            return v
        return str(v)

    rows = [{c: conv(d.iloc[i][c]) for c in d.columns} for i in range(len(d))]
    return {"rows_raw": rows, "meta": {"kinds": kinds, "distinct": distinct}}


def page_chart_builder():
    page_title("insert_chart", "Chart Builder")
    st.caption("Workspace ala Tableau: panel Data (Dimensions/Measures) → Columns / Rows / Marks → kanvas chart.")
    df = get_df()
    cols = list(df.columns)
    nums = df.select_dtypes("number").columns.tolist()
    dims = [c for c in cols if c not in nums]

    sig = "|".join(cols)
    if st.session_state.get("ws_sig") != sig:
        st.session_state.ws_sig = sig
        st.session_state.ws_ver = st.session_state.get("ws_ver", 0) + 1
        st.session_state.pop("ws", None)
        init = {"columns": [], "rows": [], "type": "Bar", "agg": "Sum", "grain": "Month"}
        if dims:
            # default = dimensi paling informatif (kardinalitas 3-12), mis. Category / Region
            def _card(c):
                try:
                    n = df[c].nunique(dropna=True)
                except Exception:
                    n = 999
                return n if 3 <= n <= 12 else 999
            pick = sorted(dims, key=lambda c: (_card(c), dims.index(c)))[0]
            init["columns"] = [{"name": pick, "role": "dim"}]
        if nums:
            init["rows"] = [{"name": nums[0], "role": "mea"}]
        st.session_state.ws_state = init

    st_state = st.session_state.get("ws_state") or {"columns": [], "rows": []}
    payload = _ws_payload(df)

    sel = _SHELF(
        cols=[{"name": c, "role": ("dim" if c in dims else "mea")} for c in cols],
        initial=dict(st_state, **payload),
        ver=st.session_state.get("ws_ver", 0),
        key="ws",
    )
    if sel is not None and isinstance(sel, dict) and sel.get("x") is not None:
        role = lambda n: "dim" if n in dims else "mea"
        st.session_state.ws_state = {
            "columns": [{"name": n, "role": role(n)} for n in (sel.get("cols_shelf") or [])],
            "rows": [{"name": n, "role": role(n)} for n in (sel.get("rows_shelf") or [])],
            "color": sel.get("color"), "type": sel.get("type") or "Bar",
            "agg": sel.get("agg") or "Sum", "grain": sel.get("grain") or "Month",
        }

    with st.expander("Padanan pandas dari chart ini", icon=":material/code:"):
        st_session = st.session_state.get("ws_state") or {}
        x = (st_session.get("columns") or [{}])[0].get("name") if st_session.get("columns") else None
        y = (st_session.get("rows") or [{}])[0].get("name") if st_session.get("rows") else None
        agg = st_session.get("agg") or "Sum"
        if x and y:
            st.code(f'df.groupby("{x}")["{y}"].{viz.AGG_MAP.get(agg, "sum")}()', language="python")
        else:
            st.code("# tarik field ke Columns dan Rows", language="python")


def page_crosstab():
    page_title("grid_on", "Crosstab")
    st.caption("Ala crosstab Tableau: baris × kolom × measure, dengan total & heat highlight.")
    df = get_df()
    nums = df.select_dtypes("number").columns.tolist()
    cats = [c for c in df.columns if df[c].dtype == object and df[c].nunique(dropna=True) <= 40]
    if not nums or not cats:
        st.info("Butuh minimal 1 kolom kategori dan 1 kolom angka pada sumber data.")
        return

    c1, c2, c3, c4 = st.columns(4)
    rows_dim = c1.selectbox("Baris", cats, index=min(1, len(cats) - 1))
    cols_dim = c2.selectbox("Kolom", ["—"] + [c for c in cats if c != rows_dim], 0)
    measure = c3.selectbox("Measure", nums)
    agg = c4.selectbox("Agregasi", list(viz.AGG_MAP), 0)

    b1, b2, b3 = st.columns(3)
    totals = b1.checkbox("Total baris & kolom", value=True)
    highlight = b2.checkbox("Heat highlight (biru)", value=True)
    money = b3.checkbox("Format uang", value=viz._is_money(measure))

    try:
        pt = df.pivot_table(
            index=rows_dim, columns=(cols_dim if cols_dim != "—" else None),
            values=measure, aggfunc=viz.AGG_MAP[agg],
            margins=totals, margins_name="Total")
        sty = pt.style
        if highlight:
            sty = sty.background_gradient(cmap="Blues", axis=None)
        sty = sty.format(na_rep="—",
                         formatter=lambda v: viz._fmt_val(v, money) if pd.notna(v) else "—")
        st.dataframe(sty, use_container_width=True, height=380)
        st.download_button(":material/download: Download crosstab (CSV)", pt.to_csv().encode("utf-8"),
                           "tablite_crosstab.csv", "text/csv")
    except Exception as e:
        st.error(f"Gagal membuat crosstab: {e}")


def page_explorer():
    page_title("manage_search", "Data Explorer")
    df = get_df()
    with st.sidebar:
        sub_title("visibility", "Opsi tampilan")
        chosen = st.multiselect("Kolom ditampilkan", list(df.columns), default=list(df.columns))
        search = st.text_input("Cari teks (kolom teks)")
    d = df[chosen] if chosen else df
    if search:
        mask = False
        for c in d.select_dtypes(include=["object"]).columns:
            mask = mask | d[c].astype(str).str.contains(search, case=False, na=False)
        d = d[mask] if mask is not False else d

    st.caption(f"{len(d):,} baris × {len(d.columns)} kolom — sumber: {st.session_state.source_label}")
    st.dataframe(d, use_container_width=True, height=470, hide_index=True)

    b1, b2, _ = st.columns([1, 1, 4])
    b1.download_button(":material/download: Download CSV", export_bytes(d, "CSV"), "tablite_data.csv", "text/csv")
    b2.download_button(":material/download: Download Excel", export_bytes(d, "Excel (.xlsx)"), "tablite_data.xlsx")


def page_calc():
    page_title("calculate", "Calculated Fields")
    st.caption("Ala Tableau: buat kolom baru dari formula. Karakter diizinkan: huruf, angka, _ ( ) + - * / . %")
    df = get_df()
    st.write("Contoh: " + " · ".join(f"`{e}`" for e in ["Profit / Sales", "Sales * (1 - Discount)", "Sales / Quantity"]))

    c1, c2 = st.columns([1, 2])
    name = c1.text_input("Nama field", "New Field")
    expr = c2.text_input("Formula", "Profit / Sales")

    if st.button(":material/add_circle: Tambahkan calculated field", type="primary"):
        try:
            if not name or not SAFE_EXPR.match(expr):
                raise ValueError("Nama kosong atau formula mengandung karakter yang tidak diizinkan.")
            d = df.copy()
            d[name.strip()] = d.eval(expr)
            st.session_state.calc_fields.append((name.strip(), expr))
            st.session_state.df = d
            st.success(f"Field '{name.strip()}' ditambahkan!")
            st.rerun()
        except Exception as e:
            st.error(f"Gagal: {e}")

    if st.session_state.calc_fields:
        sub_title("format_list_bulleted", "Calculated fields aktif")
        for i, (n, e) in enumerate(list(st.session_state.calc_fields)):
            cc1, cc2, cc3 = st.columns([2, 3, 1])
            cc1.write(f"**{n}**")
            cc2.code(e, language="python")
            if cc3.button(":material/delete: Hapus", key=f"del{i}"):
                st.session_state.calc_fields.pop(i)
                st.session_state.df = get_df().drop(columns=[n], errors="ignore")
                st.rerun()


def page_write():
    page_title("edit_note", "Write Data (Supabase)")
    st.warning("Host + bearer token hanya disimpan di **memori session** — tidak pernah ditulis ke disk/log. "
               "Gunakan token dengan hak minimal (insert-only).", icon=":material/lock:")

    c1, c2, c3 = st.columns(3)
    host = c1.text_input("Supabase host", value=st.session_state.sb_host, placeholder="abcd.supabase.co")
    table = c2.text_input("Nama tabel", value=st.session_state.sb_table, placeholder="orders")
    token = c3.text_input("Bearer token", type="password", placeholder="eyJhbGciOi...")

    if st.button(":material/manage_search: Baca struktur tabel"):
        try:
            sample = supabase_io.fetch_sample(host, token, table, 5)
            st.session_state.sb_creds = (host, token, table)  # memori session saja
            st.session_state.sb_host, st.session_state.sb_table = host, table
            st.session_state.sb_columns = list(sample[0].keys()) if sample else []
            if sample:
                st.success(f"Terkoneksi — {len(sample)} baris contoh dibaca")
                st.dataframe(pd.DataFrame(sample), use_container_width=True, hide_index=True)
            else:
                st.info("Tabel kosong — gunakan insert via JSON di bawah.")
        except Exception as e:
            st.error(f"Gagal: {e}")

    cols = st.session_state.get("sb_columns", [])
    if cols:
        sub_title("post_add", "Insert 1 baris")
        form_cols = st.columns(min(3, len(cols)))
        vals = {}
        for i, cname in enumerate(cols):
            v = form_cols[i % len(form_cols)].text_input(cname, key=f"sb_{cname}")
            if v:
                vals[cname] = _coerce(v)
        if st.button(":material/upload: Insert baris", type="primary"):
            try:
                res = supabase_io.insert_rows(*st.session_state.sb_creds, [vals])
                st.success("Tersimpan")
                st.json(res)
            except Exception as e:
                st.error(f"Gagal: {e}")

    with st.expander("Insert via JSON (batch / tabel kosong)"):
        raw = st.text_area("JSON array of rows", '[{"nama_kolom": "nilai"}]', height=140)
        if st.button(":material/data_object: Insert JSON"):
            import json as _json
            try:
                rows = _json.loads(raw)
                res = supabase_io.insert_rows(*st.session_state.sb_creds, rows)
                st.success(f"Tersimpan {len(res)} baris")
            except Exception as e:
                st.error(f"Gagal: {e}")


def page_connection():
    page_title("database", "Data Source")
    st.caption("Prinsip: data hanya dibaca & di-cache di memori (TTL) — tidak ada yang disimpan ke disk.")
    mode = st.radio("Sumber data", ["Demo", "Upload file (CSV/Excel)", "PostgreSQL (read-only)", "REST API (endpoint JSON)"], horizontal=True)

    if mode == "Demo":
        n = st.slider("Jumlah baris demo", 500, 10_000, 2_000, 500)
        if st.button(":material/refresh: Muat ulang demo data"):
            set_df(core_data.make_demo_data(n), f"Demo data ({n:,} baris)")
            st.success("Demo data dimuat!")
    elif mode == "Upload file (CSV/Excel)":
        st.caption("Tarik & lepas file ke kotak di bawah (drag & drop) - file hanya dibaca ke memori, tidak pernah disimpan ke disk.")
        up = st.file_uploader("File data", type=["csv", "xlsx", "xls"], label_visibility="collapsed")
        if up is not None:
            try:
                if up.name.lower().endswith((".xlsx", ".xls")):
                    dd = pd.read_excel(up)
                else:
                    dd = pd.read_csv(up, sep=None, engine="python")
                set_df(dd, f"Upload: {up.name} ({len(dd):,} baris)")
                st.success(f"Berhasil! {len(dd):,} baris x {len(dd.columns)} kolom dimuat ke memori.")
                st.dataframe(dd.head(5), use_container_width=True, hide_index=True)
            except Exception as e:
                st.error(f"Gagal membaca file: {e}")
    elif mode == "PostgreSQL (read-only)":
        url = st.text_input("SQLAlchemy URL (Postgres/Supabase)", type="password",
                            placeholder="postgresql+psycopg2://user:pass@host:5432/dbname")
        if st.button(":material/cable: Tes koneksi & daftar tabel"):
            try:
                tables = core_data.list_tables(url)
                st.session_state.pg_tables = tables
                st.session_state.pg_url = url
                st.success(f"Terhubung — {len(tables)} tabel ditemukan")
            except Exception as e:
                st.error(f"Gagal: {e}")
                return
        tables = st.session_state.get("pg_tables", [])
        if tables:
            t = st.selectbox("Pilih tabel", tables)
            limit = st.number_input("Batas baris dimuat", 1_000, 1_000_000, 100_000, step=1_000)
            if st.button(":material/table_view: Muat tabel"):
                try:
                    dd = core_data.load_table(st.session_state.pg_url, t, int(limit))
                    set_df(dd, f"PostgreSQL: {t} ({len(dd):,} baris)")
                    st.success("Tabel dimuat ke memori (cache TTL 5 menit)")
                    st.rerun()
                except Exception as e:
                    st.error(f"Gagal: {e}")
    else:
        st.caption("Baca endpoint JSON (read-only) — hasil hanya di-cache memori TTL 5 menit, tidak pernah ditulis ke disk.")
        c1, c2 = st.columns([3, 1])
        url = c1.text_input("URL endpoint", placeholder="https://api.example.com/v1/cuaca/now")
        token = c2.text_input("Bearer token (opsional)", type="password")
        rec_key = st.text_input("Jalur record (opsional, mis. data.items)",
                                help="Dipakai kalau JSON-nya bersarang, mis. {\"data\": {\"items\": [...]}} → isi data.items")
        if st.button(":material/api: Ambil data dari endpoint"):
            try:
                dd = core_data.fetch_endpoint(url.strip(), token.strip() or None, rec_key.strip() or None)
                set_df(dd, f"REST API: {url.strip()}")
                st.success(f"Berhasil! {len(dd):,} baris × {len(dd.columns)} kolom dimuat ke memori.")
                st.dataframe(dd.head(5), use_container_width=True, hide_index=True)
            except Exception as e:
                st.error(f"Gagal: {e}")


# --------------------------------------------------------------------- main
def main():
    ensure_state()
    with st.sidebar:
        st.markdown(
            f'<div style="display:flex;align-items:center;gap:10px;margin:0.2rem 0 0.6rem 0;">'
            f'{_chip("space_dashboard", 34)}<span style="font-size:20px;font-weight:800;letter-spacing:.2px;">Tablite</span></div>',
            unsafe_allow_html=True,
        )
        st.caption(st.session_state.source_label)
        st.divider()

    nav = st.navigation([
        st.Page(page_dashboard, title="Dashboard", icon=":material/space_dashboard:", url_path="dashboard"),
        st.Page(page_chart_builder, title="Chart Builder", icon=":material/insert_chart:", url_path="chart_builder"),
        st.Page(page_crosstab, title="Crosstab", icon=":material/grid_on:", url_path="crosstab"),
        st.Page(page_explorer, title="Data Explorer", icon=":material/manage_search:", url_path="explorer"),
        st.Page(page_calc, title="Calculated Fields", icon=":material/calculate:", url_path="calc"),
        st.Page(page_write, title="Write Data", icon=":material/edit_note:", url_path="write"),
        st.Page(page_connection, title="Data Source", icon=":material/database:", url_path="data_source"),
    ])
    nav.run()

    st.sidebar.divider()
    st.sidebar.caption("Tablite v0.2 — Tableau-tandingan • data tidak disimpan ke disk")


if __name__ == "__main__":
    main()
