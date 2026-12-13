"""
Video Game Sales 1980-2016 - interactive dashboard (186.868 Visual Data Science)

Run from source:   python app.py
Run as EXE:        double-click VideoGameDashboard.exe (opens in your browser)
"""
import os
import socket
import sys
import threading
import webbrowser

import numpy as np
import pandas as pd
import plotly.graph_objects as go
from dash import Dash, Input, Output, State, ctx, dcc, html, no_update


# ----------------------------------------------------------------------------
# Data
# ----------------------------------------------------------------------------
def resource_path(rel: str) -> str:
    """Path to bundled files, both when run as a script and inside a PyInstaller EXE."""
    base = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


GAMES = pd.read_csv(resource_path("data/games.csv"))
CONSOLES = pd.read_csv(resource_path("data/consoles.csv"))

YEAR_MIN, YEAR_MAX = int(GAMES.Year.min()), int(GAMES.Year.max())
REGIONS = {"Global": "Global", "NA": "North America", "EU": "Europe", "JP": "Japan", "Other": "Rest of world"}
SUB_REGIONS = ["NA", "EU", "JP", "Other"]
MAKERS = ["Nintendo", "Sony", "Microsoft", "PC", "Other"]
GENRES = (GAMES.groupby("Genre").Global.sum().sort_values(ascending=False).index.tolist())

# ----------------------------------------------------------------------------
# Visual system (palette validated for colour-vision deficiency, see report)
# ----------------------------------------------------------------------------
MAKER_COLORS = {"Nintendo": "#ec4647", "Sony": "#257de0", "Microsoft": "#008a17",
                "PC": "#f2a600", "Other": "#6a4ce2"}
CONSOLE_COLORS = {"PS4": MAKER_COLORS["Sony"], "Xbox One": MAKER_COLORS["Microsoft"]}
SEQ_BLUE = ["#f3f8fe", "#cce3fd", "#9dc8f7", "#6aabf1", "#338ced", "#2370cd", "#1757ac", "#0e3d7e"]
POS, NEG = "#2370cd", "#dc3c3d"          # diverging poles (players higher / critics higher)
INK, INK2, GRID, AXIS = "#191919", "#666666", "#ececec", "#c2c2c2"
POINT, ACCENT = "#7a7a7a", "#f47230"
FONT = 'system-ui, -apple-system, "Segoe UI", Roboto, sans-serif'


def base_layout(**kw):
    layout = dict(
        font=dict(family=FONT, size=12, color=INK2),
        paper_bgcolor="#ffffff", plot_bgcolor="#ffffff",
        margin=dict(l=48, r=16, t=8, b=36),
        hoverlabel=dict(bgcolor="#ffffff", bordercolor=AXIS, font=dict(family=FONT, color=INK, size=12)),
        xaxis=dict(gridcolor=GRID, linecolor=AXIS, zeroline=False, ticks="", automargin=True),
        yaxis=dict(gridcolor=GRID, linecolor=AXIS, zeroline=False, ticks="", automargin=True),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, xanchor="left", x=0, font=dict(size=12, color=INK2),
                    bgcolor="rgba(0,0,0,0)"),
    )
    layout.update(kw)
    return layout


def empty_fig(msg="No games match the current filters"):
    fig = go.Figure()
    fig.update_layout(**base_layout(xaxis=dict(visible=False), yaxis=dict(visible=False)))
    fig.add_annotation(text=msg, showarrow=False, font=dict(size=13, color=INK2), x=0.5, y=0.5,
                       xref="paper", yref="paper")
    return fig


# ----------------------------------------------------------------------------
# Filtering
# ----------------------------------------------------------------------------
def filter_games(years, makers, genres, use_genre=True):
    d = GAMES[(GAMES.Year >= years[0]) & (GAMES.Year <= years[1]) & GAMES.Maker.isin(makers)]
    if use_genre and genres:
        d = d[d.Genre.isin(genres)]
    return d


# ----------------------------------------------------------------------------
# Figures
# ----------------------------------------------------------------------------
def fig_timeline(years, region, makers, genres):
    """A - Stacked area: units sold per release year, by platform manufacturer."""
    d = GAMES[GAMES.Maker.isin(makers)]
    if genres:
        d = d[d.Genre.isin(genres)]
    if d.empty:
        return empty_fig()
    p = (d.pivot_table(index="Year", columns="Maker", values=region, aggfunc="sum")
         .reindex(range(YEAR_MIN, YEAR_MAX + 1)).fillna(0))
    fig = go.Figure()
    for m in [m for m in MAKERS if m in p.columns]:
        fig.add_trace(go.Scatter(
            x=p.index, y=p[m], name=m, mode="lines", stackgroup="one",
            line=dict(width=1.5, color=MAKER_COLORS[m]), fillcolor=MAKER_COLORS[m] + "cc",
            hovertemplate=f"<b>{m}</b> %{{y:,.1f}}M<extra></extra>"))
    total = p.sum(axis=1)
    peak = int(total.idxmax())
    if list(years) != [YEAR_MIN, YEAR_MAX]:   # shade the selected period
        fig.add_vrect(x0=years[0] - 0.5, x1=years[1] + 0.5, fillcolor=ACCENT, opacity=0.10, line_width=0,
                      layer="below")
    fig.add_annotation(x=peak, y=total[peak], text=f"Peak {peak}: {total[peak]:,.0f}M units",
                       showarrow=True, arrowhead=0, arrowcolor=AXIS, ax=-70, ay=-6,
                       font=dict(color=INK, size=12), bgcolor="rgba(255,255,255,0.85)")
    fig.add_annotation(xref="paper", yref="paper", x=1, y=1.0, yanchor="bottom", xanchor="right",
                       text="*2016 is a partial year", showarrow=False, font=dict(size=11, color=INK2))
    fig.update_layout(**base_layout(
        hovermode="x unified", dragmode="zoom",
        yaxis=dict(title=dict(text="Units sold (millions)", font=dict(size=12)), gridcolor=GRID,
                   fixedrange=True, rangemode="tozero"),
        xaxis=dict(range=[YEAR_MIN - 0.5, YEAR_MAX + 0.5], gridcolor=GRID, linecolor=AXIS, dtick=4),
        margin=dict(l=56, r=16, t=28, b=30),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0, traceorder="normal"),
    ))
    return fig


def fig_heatmap(years, makers, genres, region):
    """B - Heatmap: share of each region's sales that goes to each genre."""
    d = filter_games(years, makers, genres, use_genre=False)
    if d.empty:
        return empty_fig()
    g = d.groupby("Genre")[SUB_REGIONS].sum().reindex(GENRES).fillna(0)
    share = g / g.sum().replace(0, np.nan) * 100
    z = share.values
    labels = [REGIONS[r] for r in SUB_REGIONS]
    fig = go.Figure(go.Heatmap(
        z=z, x=labels, y=GENRES, colorscale=[[i / (len(SEQ_BLUE) - 1), c] for i, c in enumerate(SEQ_BLUE)],
        zmin=0, zmax=max(30, np.nanmax(z)), xgap=2, ygap=2,
        texttemplate="%{z:.0f}%", textfont=dict(size=11),
        colorbar=dict(thickness=10, len=0.9,
                      ticksuffix="%", outlinewidth=0, tickfont=dict(size=10)),
        hovertemplate="<b>%{y}</b> in %{x}<br>%{z:.1f}% of the region's units<br>"
                      "<i>click to filter by this genre</i><extra></extra>"))
    # outline selected genres + selected region
    for gname in genres or []:
        i = GENRES.index(gname)
        fig.add_shape(type="rect", x0=-0.5, x1=3.5, y0=i - 0.5, y1=i + 0.5, line=dict(color=ACCENT, width=2.5))
    if region in SUB_REGIONS:
        j = SUB_REGIONS.index(region)
        fig.add_shape(type="rect", x0=j - 0.5, x1=j + 0.5, y0=-0.5, y1=len(GENRES) - 0.5,
                      line=dict(color=INK, width=1.5, dash="dot"))
    fig.update_layout(**base_layout(
        margin=dict(l=8, r=8, t=4, b=8),
        xaxis=dict(side="top", showgrid=False, ticks="", fixedrange=True, tickfont=dict(color=INK, size=12)),
        yaxis=dict(autorange="reversed", showgrid=False, ticks="", fixedrange=True, automargin=True,
                   tickfont=dict(color=INK, size=12)),
    ))
    return fig


def fig_scatter(years, makers, genres, region, xmetric):
    """C - Scatter: review score vs. units sold (log), with the median per score bin."""
    d = filter_games(years, makers, genres)
    col = "Critic_Score" if xmetric == "critic" else "User_Score"
    d = d.dropna(subset=[col])
    d = d[d[region] > 0]
    if len(d) < 5:
        return empty_fig("Not enough reviewed games for these filters"), ""
    step = 5 if xmetric == "critic" else 0.5
    d = d.assign(bin=(np.floor(d[col] / step) * step + step / 2))
    med = d.groupby("bin")[region].agg(["median", "size"])
    med = med[med["size"] >= 8]
    rho = d[[col, region]].corr(method="spearman").iloc[0, 1]
    label = "Critic score (Metacritic, 0-100)" if xmetric == "critic" else "User score (0-10)"

    fig = go.Figure()
    fig.add_trace(go.Scattergl(
        x=d[col], y=d[region], mode="markers", name="One game",
        marker=dict(size=6, color=POINT, opacity=0.22, line=dict(width=0)),
        customdata=np.stack([d.Name, d.Platform, d.Year, d.Genre], axis=1),
        hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]}, %{customdata[2]})<br>%{customdata[3]}<br>"
                      + ("Critic" if xmetric == "critic" else "User") + " score %{x}<br>%{y:.2f}M units<extra></extra>"))
    fig.add_trace(go.Scattergl(   # WebGL too, so the line draws above the dots
        x=med.index, y=med["median"], mode="lines+markers", name="Median game in score band",
        line=dict(color=ACCENT, width=2.5), marker=dict(size=8, color=ACCENT, line=dict(color="#fff", width=2)),
        hovertemplate="Score band %{x}<br>Median game: <b>%{y:.2f}M</b> units<extra></extra>"))
    fig.update_layout(**base_layout(
        dragmode="zoom",
        xaxis=dict(title=dict(text=label, font=dict(size=12)), gridcolor=GRID, linecolor=AXIS),
        yaxis=dict(title=dict(text="Units sold (M, log scale)", font=dict(size=12)), type="log",
                   gridcolor=GRID, linecolor=AXIS, tickvals=[0.01, 0.1, 1, 10, 100],
                   ticktext=["0.01", "0.1", "1", "10", "100"]),
        margin=dict(l=56, r=12, t=26, b=36),
    ))
    note = f"Rank correlation with sales: ρ = {rho:.2f}  ·  {len(d):,} reviewed games"
    return fig, note


def fig_gap(years, makers, genres):
    """D - Diverging bars: average (user score x 10) minus critic score, per release year."""
    d = filter_games(years, makers, genres).dropna(subset=["Critic_Score", "User_Score"])
    d = d.assign(gap=d.User_Score * 10 - d.Critic_Score)
    g = d.groupby("Year").gap.agg(["mean", "size"])
    g = g[g["size"] >= 10]
    if g.empty:
        return empty_fig("Not enough games with both scores")
    colors = [POS if v >= 0 else NEG for v in g["mean"]]
    fig = go.Figure(go.Bar(
        x=g.index, y=g["mean"], marker=dict(color=colors, line=dict(width=0)), name="",
        customdata=g["size"],
        hovertemplate="<b>%{x}</b><br>Players vs critics: %{y:+.1f} points<br>"
                      "%{customdata} games with both scores<extra></extra>"))
    fig.add_hline(y=0, line=dict(color=AXIS, width=1))
    span = max(abs(g["mean"]).max() * 1.25, 3)
    fig.add_annotation(xref="paper", x=0.01, y=span * 0.92, text="▲ players rated higher", showarrow=False,
                       xanchor="left", font=dict(color=POS, size=11))
    fig.add_annotation(xref="paper", x=0.99, y=-span * 0.92, text="critics rated higher ▼", showarrow=False,
                       xanchor="right", font=dict(color=NEG, size=11))
    fig.update_layout(**base_layout(
        bargap=0.25, showlegend=False,
        yaxis=dict(title=dict(text="User score×10 − critic score", font=dict(size=12)), range=[-span, span],
                   gridcolor=GRID, fixedrange=True, zeroline=False),
        xaxis=dict(gridcolor="rgba(0,0,0,0)", linecolor="rgba(0,0,0,0)", dtick=2),
        margin=dict(l=56, r=12, t=8, b=30),
    ))
    return fig


def fig_consoles(years, genres):
    """E - Grouped bars: PS4 vs Xbox One units by region (separate PS4/XOne sheets)."""
    d = CONSOLES[(CONSOLES.Year.isna()) | ((CONSOLES.Year >= years[0]) & (CONSOLES.Year <= years[1]))]
    if years[1] < 2013:
        return empty_fig("PS4 and Xbox One launched in 2013 - widen the year range"), ""
    note = ""
    if genres:
        d = d[d.Genre.isin(genres)]
    if d.empty:
        return empty_fig("No PS4 / Xbox One games in these genres"), ""
    g = d.groupby("Console")[SUB_REGIONS].sum().reindex(["PS4", "Xbox One"]).fillna(0)
    labels = [REGIONS[r] for r in SUB_REGIONS]
    fig = go.Figure()
    for c in ["Xbox One", "PS4"]:
        vals = g.loc[c].values
        fig.add_trace(go.Bar(
            y=labels, x=vals, name=c, orientation="h", marker=dict(color=CONSOLE_COLORS[c], line=dict(width=0)),
            text=[f"{v:,.0f}M" if v >= 1 else (f"{v:.1f}M" if v >= 0.05 else "<0.1M") for v in vals], textposition="outside",
            textfont=dict(color=INK, size=11), cliponaxis=False,
            hovertemplate=f"<b>{c}</b> in %{{y}}: %{{x:,.1f}}M units<extra></extra>"))
    tot = g.sum()
    ps4_share = (g.loc["PS4"] / tot.replace(0, np.nan) * 100).round(0)
    note = "PS4 share of units: " + "  ·  ".join(
        f"{REGIONS[r]} {ps4_share[r]:.0f}%" for r in SUB_REGIONS if not np.isnan(ps4_share[r]))
    fig.update_layout(**base_layout(
        barmode="group", bargap=0.3, bargroupgap=0.08,
        xaxis=dict(title=dict(text="Units sold (millions)", font=dict(size=12)), gridcolor=GRID, fixedrange=True,
                   range=[0, g.values.max() * 1.18]),
        yaxis=dict(autorange="reversed", fixedrange=True, tickfont=dict(color=INK, size=12), showgrid=False),
        legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0, traceorder="reversed"),
        margin=dict(l=8, r=12, t=26, b=36),
    ))
    return fig, note


# ----------------------------------------------------------------------------
# Layout
# ----------------------------------------------------------------------------
GRAPH_CONFIG = {"displaylogo": False, "responsive": True,
                "modeBarButtonsToRemove": ["lasso2d", "select2d", "autoScale2d", "toImage"]}


def card(cid, title, subtitle, graph_id, extra=None, note_id=None, cls=""):
    head = [html.Div([html.H3(title), html.P(subtitle, className="sub")], className="card-titles")]
    if extra is not None:
        head.append(extra)
    body = [html.Div(head, className="card-head"),
            html.Div(dcc.Graph(id=graph_id, config=GRAPH_CONFIG, className="graph",
                               style={"position": "absolute", "inset": "0"}), className="graph-wrap")]
    if note_id:
        body.append(html.Div(id=note_id, className="note"))
    return html.Div(body, id=cid, className=f"card {cls}")


def kpi(label, vid):
    return html.Div([html.Div(label, className="kpi-label"), html.Div(id=vid, className="kpi-value")],
                    className="kpi")


maker_options = [{"label": html.Span([html.Span(className="swatch", style={"background": MAKER_COLORS[m]}), m],
                                     className="chip"), "value": m} for m in MAKERS]

app = Dash(__name__, title="Video Game Sales 1980-2016", assets_folder=resource_path("assets"))
app.layout = html.Div([
    html.Header([
        html.Div([
            html.H1("Video games: who buys what, and does quality sell?"),
            html.P("16,444 games · 31 platforms · units sold by release year, 1980-2016. "
                   "Every chart responds to the filters; zoom the timeline to pick years, "
                   "click a genre in the heatmap to focus on it."),
        ], className="title"),
        html.Div([kpi("Units sold", "kpi-units"), kpi("Games", "kpi-games"),
                  kpi("Top 10% of games earn", "kpi-conc"), kpi("Best seller", "kpi-top")], className="kpis"),
    ]),
    html.Div([
        html.Div([html.Label("Release years"),
                  dcc.RangeSlider(id="years", min=YEAR_MIN, max=YEAR_MAX, step=1, value=[YEAR_MIN, YEAR_MAX],
                                  marks={y: str(y) for y in range(YEAR_MIN, YEAR_MAX + 1, 6)} | {YEAR_MAX: str(YEAR_MAX)},
                                  tooltip={"placement": "bottom", "always_visible": False}, allowCross=False)],
                 className="f f-years"),
        html.Div([html.Label("Sales region"),
                  dcc.RadioItems(id="region", options=[{"label": v, "value": k} for k, v in REGIONS.items()],
                                 value="Global", inline=True, className="seg")], className="f"),
        html.Div([html.Label("Platform maker"),
                  dcc.Checklist(id="makers", options=maker_options, value=MAKERS, inline=True, className="makers")],
                 className="f"),
        html.Div([html.Label("Genre"),
                  dcc.Dropdown(id="genres", options=GENRES, value=[], multi=True, placeholder="All genres",
                               clearable=True)], className="f f-genre"),
        html.Button("Reset", id="reset", className="reset"),
    ], className="filters"),
    html.Main([
        card("c-time", "The market peaked in 2008, then shrank by half",
             "Units sold by release year and platform maker · drag across years to filter, double-click to reset",
             "g-time", cls="wide"),
        card("c-heat", "Japan plays role-playing games; the West plays shooters",
             "Share of each region's units by genre · click a row to filter", "g-heat"),
        card("c-scatter", "Good reviews sell, and critics predict it better than players",
             "Each dot is a game; orange line = median sales per score band", "g-scatter",
             extra=dcc.RadioItems(id="xmetric", options=[{"label": "Critic score", "value": "critic"},
                                                         {"label": "User score", "value": "user"}],
                                  value="critic", inline=True, className="seg small"),
             note_id="n-scatter"),
        card("c-gap", "Since 2010, players rate games lower than critics do",
             "Average gap between user and critic score, by release year", "g-gap"),
        card("c-cons", "This console generation, Europe and Japan chose PlayStation",
             "PS4 vs Xbox One units by region (2013-2018 console sales sheets)", "g-cons", note_id="n-cons"),
    ], className="grid"),
    html.Footer("Data: Video Game Sales dataset (VGChartz/Metacritic snapshot, Dec 2016) plus PS4 and Xbox One "
                "sales sheets. *2016 is incomplete: games released late in the year had little time to sell. "
                "Units are copies sold in millions; review scores only exist for about 7,000 games."),
], className="page")


# ----------------------------------------------------------------------------
# Callbacks
# ----------------------------------------------------------------------------
@app.callback(Output("years", "value"),
              Input("g-time", "relayoutData"), Input("reset", "n_clicks"),
              State("years", "value"), prevent_initial_call=True)
def zoom_to_years(relayout, _reset, current):
    """Zooming on the timeline sets the year filter (linked interaction)."""
    if ctx.triggered_id == "reset":
        return [YEAR_MIN, YEAR_MAX]
    if not relayout:
        return no_update
    if relayout.get("xaxis.autorange"):
        return [YEAR_MIN, YEAR_MAX]
    if "xaxis.range[0]" in relayout:
        lo, hi = relayout["xaxis.range[0]"], relayout["xaxis.range[1]"]
    elif "xaxis.range" in relayout:
        lo, hi = relayout["xaxis.range"]
    else:
        return no_update
    lo = max(YEAR_MIN, int(np.ceil(float(lo))))
    hi = min(YEAR_MAX, int(np.floor(float(hi))))
    if hi < lo:
        return no_update
    return [lo, hi]


@app.callback(Output("genres", "value"), Output("g-heat", "clickData"),
              Input("g-heat", "clickData"), Input("reset", "n_clicks"),
              State("genres", "value"), prevent_initial_call=True)
def click_genre(click, _reset, current):
    """Clicking a heatmap row toggles that genre in the genre filter."""
    if ctx.triggered_id == "reset":
        return [], None
    if not click:
        return no_update, no_update
    g = click["points"][0]["y"]
    current = list(current or [])
    current = [x for x in current if x != g] if g in current else current + [g]
    return current, None


@app.callback(Output("region", "value"), Output("makers", "value"), Output("xmetric", "value"),
              Input("reset", "n_clicks"), prevent_initial_call=True)
def reset_rest(_):
    return "Global", MAKERS, "critic"


@app.callback(
    Output("g-time", "figure"), Output("g-heat", "figure"), Output("g-scatter", "figure"),
    Output("n-scatter", "children"), Output("g-gap", "figure"), Output("g-cons", "figure"),
    Output("n-cons", "children"),
    Output("kpi-units", "children"), Output("kpi-games", "children"), Output("kpi-conc", "children"),
    Output("kpi-top", "children"),
    Input("years", "value"), Input("region", "value"), Input("makers", "value"), Input("genres", "value"),
    Input("xmetric", "value"))
def update(years, region, makers, genres, xmetric):
    makers = makers or []
    genres = genres or []
    d = filter_games(years, makers, genres)

    if d.empty:
        kpis = ("–", "0", "–", "–")
    else:
        s = d[region].sort_values(ascending=False)
        top_n = max(1, int(round(len(s) * 0.10)))
        conc = s.iloc[:top_n].sum() / s.sum() * 100 if s.sum() > 0 else 0
        best = d.loc[d[region].idxmax()]
        kpis = (f"{s.sum():,.0f}M", f"{len(d):,}", f"{conc:.0f}% of units",
                html.Span([best.Name, html.Span(f" {best[region]:.1f}M", className="kpi-small")],
                          title=f"{best.Name} ({best.Platform}, {best.Year})"))

    scatter, s_note = fig_scatter(years, makers, genres, region, xmetric)
    cons, c_note = fig_consoles(years, genres)
    return (fig_timeline(years, region, makers, genres),
            fig_heatmap(years, makers, genres, region),
            scatter, s_note,
            fig_gap(years, makers, genres),
            cons, c_note, *kpis)


# ----------------------------------------------------------------------------
# Entry point (also used by the EXE)
# ----------------------------------------------------------------------------
def free_port(preferred=8050):
    for port in [preferred] + list(range(8051, 8100)):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            if s.connect_ex(("127.0.0.1", port)) != 0:
                return port
    return preferred


def main():
    port = free_port()
    url = f"http://127.0.0.1:{port}/"
    print("=" * 64)
    print("  Video Game Sales dashboard")
    print(f"  Opening {url} in your browser ...")
    print("  Keep this window open while you use the dashboard.")
    print("  Close it (or press Ctrl+C) to quit.")
    print("=" * 64)
    if not os.environ.get("NO_BROWSER"):
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=port, debug=False)


if __name__ == "__main__":
    main()
