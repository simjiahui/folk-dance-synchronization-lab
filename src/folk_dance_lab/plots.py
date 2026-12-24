"""Shared Plotly chart styling."""

import plotly.graph_objects as go

TEAL = "#16b8a6"
GOLD = "#e8b967"
INK = "#95a4b8"


def style(fig, height=360):
    fig.update_layout(
        height=height,
        margin=dict(l=30, r=25, t=35, b=35),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, system-ui, sans-serif", color=INK),
        legend=dict(orientation="h", y=1.12),
        xaxis=dict(gridcolor="rgba(120,140,160,.12)", zeroline=False),
        yaxis=dict(gridcolor="rgba(120,140,160,.12)", zeroline=False),
    )
    return fig


def series(t, traces, ylabel="", cursor=None):
    fig = go.Figure()
    for name, values in traces.items():
        fig.add_trace(go.Scatter(x=t, y=values, mode="lines", name=name))
    fig.update_layout(
        xaxis_title="Time · s",
        yaxis_title=ylabel,
        colorway=[TEAL, GOLD, "#9e8bea", "#fa8787", "#6fb1f0"],
    )
    if cursor is not None:
        fig.add_vline(x=cursor, line_color=GOLD, line_dash="dot")
    return style(fig)
