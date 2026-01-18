from __future__ import annotations

import io
from datetime import datetime

import pandas as pd
import streamlit as st
from matplotlib.figure import Figure

from charting import plot_diameter
from docx_parser import COL_ADD, COL_DIAM, COL_PB, COL_PD, read_docx_tables


st.set_page_config(page_title="磨斑直径数据提取", layout="wide")

st.title("磨斑直径数据提取")
st.caption("上传 Word 文件后，选择添加剂组合查看磨斑直径、PB/PD，并导出图表或表格。")

uploaded = st.file_uploader("上传 Word 文件（.docx）", type=["docx"])

if uploaded is None:
    st.info("请先上传 Word 文件。")
    st.stop()

try:
    uploaded.seek(0)
    df = read_docx_tables(uploaded)
except Exception as exc:
    st.error(f"无法读取文件：{exc}")
    st.stop()

if df.empty:
    st.warning("未在表格中找到匹配字段，请检查 Word 表格结构。")
    st.stop()

options = sorted(df[COL_ADD].dropna().unique().tolist())

col_left, col_right = st.columns([1, 2])
with col_left:
    selection = st.selectbox("选择添加剂组合", options)

subset = df[df[COL_ADD] == selection]
diameters = subset[COL_DIAM].dropna().tolist()

with col_left:
    if diameters:
        avg_val = sum(diameters) / len(diameters)
        st.metric("磨斑直径（mm）", f"{avg_val:.3f}", help=f"样本数: {len(diameters)}")
    else:
        st.metric("磨斑直径（mm）", "-")

    def _summarize(series: pd.Series) -> str:
        values = [str(v).strip() for v in series.dropna().unique()]
        values = [v for v in values if v]
        if not values:
            return "-"
        if len(values) == 1:
            return values[0]
        return " / ".join(values)

    st.write(f"PB: {_summarize(subset.get(COL_PB))}")
    st.write(f"PD: {_summarize(subset.get(COL_PD))}")

with col_right:
    if diameters:
        fig = Figure(figsize=(7.2, 4.6), dpi=120)
        plot_diameter(fig, f"{selection} 磨斑直径", diameters)
        st.pyplot(fig, use_container_width=True)
    else:
        st.info("当前组合没有磨斑直径数据。")

st.divider()

st.subheader("导出")
export_col1, export_col2 = st.columns(2)

with export_col1:
    if diameters:
        png_buf = io.BytesIO()
        fig = Figure(figsize=(7.2, 4.6), dpi=200)
        plot_diameter(fig, f"{selection} 磨斑直径", diameters)
        fig.savefig(png_buf, format="png", dpi=300, facecolor="white", bbox_inches="tight")
        png_buf.seek(0)
        st.download_button(
            "下载 PNG",
            data=png_buf.getvalue(),
            file_name=f"{selection}_磨斑直径.png",
            mime="image/png",
        )
    else:
        st.button("下载 PNG", disabled=True)

with export_col2:
    excel_buf = io.BytesIO()
    df.to_excel(excel_buf, index=False)
    excel_buf.seek(0)
    st.download_button(
        "下载 Excel",
        data=excel_buf.getvalue(),
        file_name=f"磨斑数据_{datetime.now().strftime('%Y%m%d')}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )

with st.expander("查看当前组合原始数据"):
    st.dataframe(subset, use_container_width=True)
