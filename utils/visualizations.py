"""Plotly figure builders. All figures take dataframes computed from the filtered data."""
from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from utils import config as C

FONT = "Inter, -apple-system, Segoe UI, Roboto, sans-serif"


def style(fig: go.Figure, height: int = 380, legend: bool = True, title: str | None = None) -> go.Figure:
    fig.update_layout(
        template="plotly_white", height=height, title=dict(text=title, x=0.01, font=dict(size=15, color=C.INK)) if title else None,
        font=dict(family=FONT, size=12, color=C.INK),
        margin=dict(l=10, r=10, t=50 if title else 20, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        showlegend=legend, legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, title_text=""),
        hoverlabel=dict(bgcolor="white", font_size=12, bordercolor=C.GRID),
        colorway=C.CATEGORY_COLORS,
    )
    fig.update_xaxes(showgrid=False, linecolor=C.GRID, zeroline=False)
    fig.update_yaxes(gridcolor=C.GRID, zeroline=False)
    return fig


def _money_axis(fig, cur, axis="y"):
    upd = fig.update_yaxes if axis == "y" else fig.update_xaxes
    upd(tickprefix=cur, tickformat="~s")


def bar(df: pd.DataFrame, x: str, y: str, cur: str = "", title: str | None = None, horizontal: bool = True,
        color: str | None = None, height: int = 380, text_fmt: str = "~s", color_scale: bool = False,
        hover_extra: dict | None = None) -> go.Figure:
    d = df.copy()
    hd = {y: ":,.0f"}
    if hover_extra:
        hd.update(hover_extra)
    if horizontal:
        d = d.iloc[::-1]  # biggest at the top
        fig = px.bar(d, x=y, y=x, orientation="h", color=y if color_scale else None,
                     color_continuous_scale=[C.SAPPHIRE_LIGHT, C.SAPPHIRE, C.PURPLE] if color_scale else None,
                     hover_data=hd)
        fig.update_traces(marker_color=C.SAPPHIRE if not color_scale else None, texttemplate=f"{cur}%{{x:.3~s}}",
                          textposition="outside", cliponaxis=False)
        fig.update_xaxes(tickprefix=cur, tickformat="~s", title="", range=[0, float(d[y].max()) * 1.18])
        fig.update_yaxes(title="")
    else:
        fig = px.bar(d, x=x, y=y, hover_data=hd)
        fig.update_traces(marker_color=C.SAPPHIRE, texttemplate=f"{cur}%{{y:.3~s}}", textposition="outside", cliponaxis=False)
        fig.update_yaxes(tickprefix=cur, tickformat="~s", title="", range=[0, float(d[y].max()) * 1.15])
        fig.update_xaxes(title="")
    fig.update_coloraxes(showscale=False)
    return style(fig, height, legend=False, title=title)


def pct_bar(df: pd.DataFrame, x: str, y: str, title: str | None = None, ref: float | None = None, height: int = 380) -> go.Figure:
    """Horizontal bars of a percentage metric (e.g. margin) with an optional reference line."""
    d = df.iloc[::-1]
    fig = px.bar(d, x=y, y=x, orientation="h")
    fig.update_traces(marker_color=C.PURPLE, texttemplate="%{x:.1%}", textposition="outside", cliponaxis=False)
    hi = float(d[y].max()) * 1.18  # bars always start at zero so small differences are not exaggerated
    fig.update_xaxes(tickformat=".0%", range=[0, hi], title="")
    fig.update_yaxes(title="")
    if ref is not None and not np.isnan(ref):
        fig.add_vline(x=ref, line_dash="dash", line_color=C.AMBER,
                      annotation_text=f"Overall {ref:.1%}", annotation_position="top")
    return style(fig, height, legend=False, title=title)


def line_trend(df: pd.DataFrame, x: str, ys: list[str], cur: str = "", title: str | None = None,
               height: int = 380, colors: list[str] | None = None) -> go.Figure:
    fig = go.Figure()
    colors = colors or [C.SAPPHIRE, C.PURPLE]
    for i, y in enumerate(ys):
        fig.add_trace(go.Scatter(x=df[x], y=df[y], name=y, mode="lines+markers",
                                 line=dict(color=colors[i % len(colors)], width=2.5), marker=dict(size=5),
                                 hovertemplate=f"%{{x|%b %Y}}<br>{y}: {cur}%{{y:,.0f}}<extra></extra>"))
    fig.update_yaxes(tickprefix=cur, tickformat="~s", title="")
    fig.update_xaxes(title="", tickformat="%b %Y")
    return style(fig, height, legend=len(ys) > 1, title=title)


def year_overlay(matrix: pd.DataFrame, cur: str = "", title: str | None = None, metric: str = "Sales", height: int = 380) -> go.Figure:
    names = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
    fig = go.Figure()
    years = list(matrix.columns)
    for i, yr in enumerate(years):
        col = C.YEAR_COLORS[(i + max(0, 4 - len(years))) % len(C.YEAR_COLORS)]
        fig.add_trace(go.Scatter(x=names, y=matrix[yr].values, name=str(yr), mode="lines+markers",
                                 line=dict(color=col, width=2.5), marker=dict(size=5),
                                 hovertemplate=f"%{{x}} {yr}<br>{metric}: {cur}%{{y:,.0f}}<extra></extra>"))
    fig.update_yaxes(tickprefix=cur, tickformat="~s", title="")
    return style(fig, height, title=title)


def donut(df: pd.DataFrame, names: str, values: str, title: str | None = None, cur: str = "", height: int = 380) -> go.Figure:
    fig = go.Figure(go.Pie(labels=df[names], values=df[values], hole=0.58, sort=False,
                           marker=dict(colors=C.CATEGORY_COLORS[: len(df)], line=dict(color="white", width=2)),
                           textinfo="percent", hovertemplate=f"%{{label}}<br>{cur}%{{value:,.0f}} (%{{percent}})<extra></extra>"))
    return style(fig, height, title=title)


def grouped_bar(df: pd.DataFrame, x: str, ys: list[str], cur: str = "", title: str | None = None, height: int = 380) -> go.Figure:
    fig = go.Figure()
    for i, y in enumerate(ys):
        fig.add_trace(go.Bar(x=df[x], y=df[y], name=y, marker_color=[C.SAPPHIRE, C.PURPLE][i % 2],
                             hovertemplate=f"%{{x}}<br>{y}: {cur}%{{y:,.0f}}<extra></extra>"))
    fig.update_layout(barmode="group")
    fig.update_yaxes(tickprefix=cur, tickformat="~s", title="")
    fig.update_xaxes(title="")
    return style(fig, height, title=title)


def treemap(df: pd.DataFrame, path: list[str], values: str, cur: str = "", title: str | None = None, height: int = 420) -> go.Figure:
    fig = px.treemap(df, path=path, values=values, color_discrete_sequence=C.CATEGORY_COLORS)
    fig.update_traces(hovertemplate=f"%{{label}}<br>{cur}%{{value:,.0f}}<br>%{{percentParent:.1%}} of parent<extra></extra>",
                      textinfo="label+percent parent")
    return style(fig, height, legend=False, title=title)


def histogram(df: pd.DataFrame, col: str, nbins: int = 26, title: str | None = None, height: int = 360) -> go.Figure:
    fig = px.histogram(df, x=col, nbins=nbins)
    fig.update_traces(marker_color=C.SAPPHIRE, marker_line_color="white", marker_line_width=1,
                      hovertemplate="Discount %{x:.0%}<br>Records: %{y}<extra></extra>")
    fig.update_xaxes(tickformat=".0%", title="Discount")
    fig.update_yaxes(title="Records")
    return style(fig, height, legend=False, title=title)


def scatter(df: pd.DataFrame, x: str, y: str, cur: str = "", title: str | None = None, color: str | None = None,
            x_is_pct: bool = False, trend: bool = True, height: int = 400, y_money: bool = True,
            opacity: float = 0.35, hover: list[str] | None = None) -> go.Figure:
    fig = px.scatter(df, x=x, y=y, color=color, opacity=opacity, hover_data=hover,
                     color_discrete_sequence=C.CATEGORY_COLORS, render_mode="webgl" if len(df) > 2000 else "auto")
    fig.update_traces(marker=dict(size=5))
    if trend and len(df) >= 3 and df[x].nunique() > 1:
        slope, intercept = np.polyfit(df[x].astype(float), df[y].astype(float), 1)
        xs = np.array([df[x].min(), df[x].max()], dtype=float)
        fig.add_trace(go.Scatter(x=xs, y=slope * xs + intercept, mode="lines", name="Linear trend",
                                 line=dict(color=C.NEGATIVE, width=2.5, dash="dash"), hoverinfo="skip"))
    if x_is_pct:
        fig.update_xaxes(tickformat=".0%")
    if y_money:
        fig.update_yaxes(tickprefix=cur, tickformat="~s")
    return style(fig, height, legend=bool(color) or trend, title=title)


def bubble_scatter(df: pd.DataFrame, x: str, y: str, label: str, size: str, cur: str = "", flag: str | None = None,
                   title: str | None = None, height: int = 420, x_ref: float | None = None, y_ref: float | None = None,
                   x_pct: bool = False, y_pct: bool = False) -> go.Figure:
    """Labelled scatter used for sales-vs-profit / sales-vs-margin comparisons. Flagged points are highlighted."""
    d = df.copy()
    # Label only the notable points (flagged, top 5 and bottom 3 by sales) so names do not overlap.
    notable = set(d.nlargest(5, "Sales")[label]) | set(d.nsmallest(3, "Sales")[label])
    if flag:
        notable |= set(d.loc[d[flag], label])
    d["_text"] = d[label].where(d[label].isin(notable), "")
    fig = go.Figure()
    groups = [("Other", d[~d[flag]] if flag else d, C.SAPPHIRE)]
    if flag:
        groups.append(("High sales, low profit", d[d[flag]], C.NEGATIVE))
    for name, g, col in groups:
        if g.empty:
            continue
        fig.add_trace(go.Scatter(
            x=g[x], y=g[y], mode="markers+text", name=name, text=g["_text"], textposition="top center",
            textfont=dict(size=10, color=C.MUTED),
            marker=dict(size=np.clip(g[size] / max(d[size].max(), 1) * 28 + 8, 8, 36), color=col, opacity=0.8,
                        line=dict(color="white", width=1)),
            customdata=np.stack([g[label], g["Sales"], g["Profit"], g["Profit Margin"]], axis=1),
            hovertemplate=(f"<b>%{{customdata[0]}}</b><br>Sales: {cur}%{{customdata[1]:,.0f}}"
                           f"<br>Profit: {cur}%{{customdata[2]:,.0f}}<br>Margin: %{{customdata[3]:.2%}}<extra></extra>")))
    if x_ref is not None:
        fig.add_vline(x=x_ref, line_dash="dot", line_color=C.MUTED, annotation_text="median" if x == "Sales" else None)
    if y_ref is not None:
        fig.add_hline(y=y_ref, line_dash="dot", line_color=C.AMBER, annotation_text=f"overall {y_ref:.1%}" if y_pct else None)
    fig.update_xaxes(tickformat=".1%" if x_pct else "~s", tickprefix="" if x_pct else cur, title=x)
    fig.update_yaxes(tickformat=".1%" if y_pct else "~s", tickprefix="" if y_pct else cur, title=y)
    return style(fig, height, title=title)


def band_chart(bands: pd.DataFrame, value: str, cur: str = "", title: str | None = None, height: int = 360, pct_fmt: bool = False) -> go.Figure:
    fig = go.Figure(go.Bar(x=bands["Discount Band"].astype(str), y=bands[value], marker_color=C.PURPLE,
                           text=bands[value], texttemplate="%{y:.2%}" if pct_fmt else f"{cur}%{{y:,.0f}}",
                           textposition="outside", cliponaxis=False,
                           hovertemplate=("%{x}<br>" + value + (": %{y:.2%}" if pct_fmt else f": {cur}%{{y:,.2f}}") + "<extra></extra>")))
    if pct_fmt:
        fig.update_yaxes(tickformat=".0%", rangemode="tozero")
    else:
        fig.update_yaxes(tickprefix=cur, tickformat="~s", rangemode="tozero")
    fig.update_xaxes(title="Discount band")
    fig.update_yaxes(title="")
    return style(fig, height, legend=False, title=title)


def city_map(df: pd.DataFrame, cur: str = "", metric: str = "Sales", height: int = 520) -> go.Figure | None:
    """Bubble map using approximate city-centre coordinates (reference data, not part of the CSV)."""
    d = df[df["City"].isin(C.CITY_COORDINATES)].copy()
    if d.empty:
        return None
    d["lat"] = d["City"].map(lambda c: C.CITY_COORDINATES[c][0])
    d["lon"] = d["City"].map(lambda c: C.CITY_COORDINATES[c][1])
    fig = px.scatter_map(
        d, lat="lat", lon="lon", size=metric, color="Profit Margin", hover_name="City",
        hover_data={"lat": False, "lon": False, "Sales": ":,.0f", "Profit": ":,.0f", "Profit Margin": ":.2%"},
        color_continuous_scale=[C.PURPLE_LIGHT, C.SAPPHIRE_LIGHT, C.SAPPHIRE_DARK], size_max=34, zoom=6.2,
        center={"lat": 10.8, "lon": 78.3}, map_style="carto-positron")
    fig.update_layout(coloraxis_colorbar=dict(title="Margin", tickformat=".1%"))
    return style(fig, height, legend=False)
