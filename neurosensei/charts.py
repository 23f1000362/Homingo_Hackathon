"""Altair charts in the app palette."""
import altair as alt
import pandas as pd
import streamlit as st

BERRY, PLUM, GREEN, AMBER, LAV = "#4966C5", "#347F9D", "#24A078", "#E0A030", "#A9BDE5"


def _show(ch):
    # padding so nothing gets clipped at the edges (pie top, points at 100%)
    st.altair_chart(ch.properties(padding={"top": 18, "bottom": 10, "left": 10, "right": 18}))


def pie(rows, height=270):
    """rows: [(label, value, color)]"""
    df = pd.DataFrame(rows, columns=["label", "value", "color"])
    _show(alt.Chart(df).mark_arc(innerRadius=56, outerRadius=100, cornerRadius=5, padAngle=0.02).encode(
        theta=alt.Theta("value:Q"),
        color=alt.Color("label:N", scale=alt.Scale(domain=list(df["label"]), range=list(df["color"])),
                        legend=alt.Legend(orient="bottom", title=None, labelFontSize=12)),
        tooltip=["label", "value"]).properties(height=height, width="container"))


def grouped(df, x, series, value, domain, colors, height=250):
    _show(alt.Chart(df).mark_bar(cornerRadiusTopLeft=5, cornerRadiusTopRight=5).encode(
        x=alt.X(f"{x}:N", axis=alt.Axis(labelAngle=0, title=None, labelLimit=110)), xOffset=f"{series}:N",
        y=alt.Y(f"{value}:Q", scale=alt.Scale(domain=[0, 100]), title="Score (%)"),
        color=alt.Color(f"{series}:N", scale=alt.Scale(domain=domain, range=colors),
                        legend=alt.Legend(orient="bottom", title=None)),
        tooltip=[x, series, value]).properties(height=height, width="container"))


def bars(df, x, y, color=BERRY, height=220, horizontal=False):
    enc = dict(x=alt.X(f"{x}:N", axis=alt.Axis(labelAngle=0, title=None), sort=None), y=alt.Y(f"{y}:Q", title=None, axis=alt.Axis(tickMinStep=1)))
    if horizontal:
        enc = dict(y=alt.Y(f"{x}:N", axis=alt.Axis(title=None, labelLimit=160), sort="-x"), x=alt.X(f"{y}:Q", title=None, axis=alt.Axis(tickMinStep=1)))
    _show(alt.Chart(df).mark_bar(color=color, cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        tooltip=[x, y], **enc).properties(height=height, width="container"))


def line(df, x, y, series, domain, colors, height=250):
    _show(alt.Chart(df).mark_line(point=True, strokeWidth=2.5).encode(
        x=alt.X(f"{x}:T", title=None), y=alt.Y(f"{y}:Q", scale=alt.Scale(domain=[0, 100]), title="Score (%)"),
        color=alt.Color(f"{series}:N", scale=alt.Scale(domain=domain, range=colors), legend=alt.Legend(orient="bottom", title=None)),
        tooltip=[x, y, series]).properties(height=height, width="container"))