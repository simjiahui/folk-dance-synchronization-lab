"""Plotly figures built only from numerical states and the numerical music object."""

import json

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from .metrics import order_parameter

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


def positions(n):
    angle = np.linspace(0, 2 * np.pi, n, endpoint=False) + np.pi / 2
    return np.column_stack([np.cos(angle), np.sin(angle)])


def floor_traces(theta, h, v):
    n = len(theta)
    base = positions(n)
    # A small radial phase-dependent displacement; this is a phase glyph, not biomechanics.
    xy = base * (1 + 0.09 * np.sin(theta))[:, None]
    traces = []
    for graph, color, dash, name in [
        (v, "rgba(151,137,227,.40)", "dot", "Visual link"),
        (h, "#d7ad6a", "solid", "Contact link"),
    ]:
        i, j = np.nonzero(np.triu(graph, 1))
        xx, yy = [], []
        for a, b in zip(i, j, strict=True):
            xx.extend([xy[a, 0], xy[b, 0], None])
            yy.extend([xy[a, 1], xy[b, 1], None])
        traces.append(
            go.Scatter(
                x=xx,
                y=yy,
                mode="lines",
                name=name,
                line=dict(color=color, width=2, dash=dash),
                hoverinfo="skip",
            )
        )
    # Clock hands encode each computed movement phase exactly.
    xx, yy = [], []
    for p, phase in zip(xy, theta, strict=True):
        xx.extend([p[0], p[0] + 0.25 * np.cos(phase), None])
        yy.extend([p[1], p[1] + 0.25 * np.sin(phase), None])
    traces.append(
        go.Scatter(
            x=xx,
            y=yy,
            mode="lines",
            line=dict(color=INK, width=3),
            name="Movement phase",
            hoverinfo="skip",
        )
    )
    traces.append(
        go.Scatter(
            x=xy[:, 0],
            y=xy[:, 1],
            mode="markers+text",
            text=[str(i + 1) for i in range(n)],
            textposition="middle center",
            textfont=dict(size=11, color="#102632"),
            name="Dancers",
            marker=dict(
                size=30,
                color=np.mod(theta, 2 * np.pi),
                cmin=0,
                cmax=2 * np.pi,
                colorscale=[
                    [0, "#23c6b1"],
                    [0.25, "#92b4f4"],
                    [0.5, "#bf90e5"],
                    [0.75, "#edb66e"],
                    [1, "#23c6b1"],
                ],
                line=dict(width=2, color=TEAL),
            ),
            customdata=theta.tolist(),
            hovertemplate="Dancer %{text}<br>θ=%{customdata:.3f} rad<extra></extra>",
        )
    )
    return traces


def floor_figure(result, index=0):
    fig = go.Figure(floor_traces(result.theta[index], result.config.h, result.config.v))
    fig.add_shape(
        type="circle",
        x0=-1.28,
        x1=1.28,
        y0=-1.28,
        y1=1.28,
        line=dict(color="rgba(120,140,160,.18)", dash="dot"),
    )
    fig.update_xaxes(range=[-1.5, 1.5], visible=False)
    fig.update_yaxes(range=[-1.5, 1.5], visible=False, scaleanchor="x")
    fig.update_layout(showlegend=False, title=f"Movement phase · t = {result.t[index]:.2f} s")
    return style(fig, 450)


def playback_figure(result):
    """One Plotly frame controls floor, R(t) cursor and forcing cursor together."""
    stride = max(1, int(np.ceil(len(result.t) / 120)))
    indices = np.unique(np.r_[np.arange(0, len(result.t), stride), len(result.t) - 1])
    t, r = result.t, order_parameter(result.theta)
    m = result.config.music
    signal = m.drive(t, result.theta[:, 0])
    if m.kind == "none":
        signal = np.zeros_like(t)
    fig = make_subplots(
        rows=1,
        cols=2,
        column_widths=[0.64, 0.36],
        subplot_titles=("Phase floor", "Computed timeline"),
    )
    for trace in floor_traces(result.theta[0], result.config.h, result.config.v):
        trace.showlegend = False
        fig.add_trace(trace, row=1, col=1)
    fig.add_trace(go.Scatter(x=t, y=r, name="Global R", line=dict(color=TEAL)), row=1, col=2)
    fig.add_trace(
        go.Scatter(x=t, y=signal, name="Dancer 1 drive D₁(t)", line=dict(color=GOLD)), row=1, col=2
    )
    low, high = min(-1.1, signal.min()), max(1.1, signal.max())
    fig.add_trace(
        go.Scatter(
            x=[0, 0],
            y=[low, high],
            mode="lines",
            name="Time cursor",
            showlegend=False,
            line=dict(color=INK, dash="dot"),
        ),
        row=1,
        col=2,
    )
    frames = []
    for k in indices:
        data = floor_traces(result.theta[k], result.config.h, result.config.v)
        data.append(go.Scatter(x=[t[k], t[k]], y=[low, high]))
        frames.append(go.Frame(name=str(k), data=data, traces=[0, 1, 2, 3, 6]))
    fig.frames = frames
    steps = [
        dict(
            method="animate",
            label=f"{t[k]:.1f}",
            args=[
                [str(k)],
                {
                    "mode": "immediate",
                    "frame": {"duration": 0, "redraw": True},
                    "transition": {"duration": 0},
                },
            ],
        )
        for k in indices
    ]
    fig.update_layout(
        updatemenus=[
            dict(
                type="buttons",
                showactive=False,
                direction="left",
                x=0,
                y=-0.04,
                buttons=[
                    dict(
                        label="Play",
                        name="play",
                        execute=False,
                        method="animate",
                        args=[
                            None,
                            {
                                "fromcurrent": True,
                                "frame": {"duration": 100, "redraw": True},
                                "transition": {"duration": 0},
                            },
                        ],
                    ),
                    dict(
                        label="Pause",
                        name="pause",
                        execute=False,
                        method="animate",
                        args=[[None], {"mode": "immediate", "frame": {"duration": 0}}],
                    ),
                ],
            )
        ],
        sliders=[dict(active=0, steps=steps, y=-0.15, currentvalue={"prefix": "Time · s  "})],
        showlegend=True,
    )
    fig.update_xaxes(visible=False, range=[-1.5, 1.5], row=1, col=1)
    fig.update_yaxes(visible=False, range=[-1.5, 1.5], scaleanchor="x", row=1, col=1)
    fig.update_xaxes(title_text="Time · s", row=1, col=2)
    fig.update_yaxes(range=[low, high], row=1, col=2)
    style(fig, 540)
    # Keep the legend in its own band, above the subplot titles.
    fig.update_layout(margin_t=80, legend=dict(x=1, xanchor="right", y=1.09, yanchor="bottom"))
    return fig


def playback_html(fig):
    """Advance precomputed frames serially, without interrupting a queued animation.

    Plotly's multi-frame queue produced undefined Promise rejections on pause in
    Chromium. Single-frame, zero-transition updates avoid that queue. Pausing stops
    the controller; it does not cancel an in-flight Plotly rendering operation.
    """
    names = json.dumps([frame.name for frame in fig.frames])
    script = """
    const plot = document.getElementById('{plot_id}');
    const frameNames = FRAME_NAMES;
    let playing = false;
    let timer = null;
    async function advance() {
        if (!playing) return;
        let index = plot.layout.sliders[0].active + 1;
        if (index >= frameNames.length) index = 0;
        try {
            await Plotly.animate(plot, [frameNames[index]], {
                mode: 'immediate', frame: {duration: 0, redraw: true},
                transition: {duration: 0}
            });
        } catch (error) {
            // A manual scrub can supersede a frame; real errors still propagate.
            if (error !== undefined) { throw error; }
        }
        if (index === frameNames.length - 1) playing = false;
        if (playing) timer = setTimeout(advance, 100);
    }
    plot.on('plotly_buttonclicked', event => {
        if (event.button.name === 'play' && !playing) {
            playing = true;
            advance();
        } else if (event.button.name === 'pause') {
            playing = false;
            clearTimeout(timer);
        }
    });
    plot.on('plotly_sliderstart', () => {
        playing = false;
        clearTimeout(timer);
    });
    """.replace("FRAME_NAMES", names)
    return fig.to_html(
        full_html=True,
        include_plotlyjs=True,
        auto_play=False,
        post_script=script,
        config={"displaylogo": False, "responsive": True},
    )
