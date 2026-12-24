"""Streamlit entrypoint. Numerical code lives in the independent installable package."""

import json
from html import escape
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components

from folk_dance_lab.experiments import (
    eigenmode_experiment,
    ensemble_sweep,
    perturbation_comparison,
)
from folk_dance_lab.forcing import PATTERNS, Music
from folk_dance_lab.forecast import benchmark, observables
from folk_dance_lab.io import export_csv, export_json, export_npz
from folk_dance_lab.metrics import (
    entrainment,
    neighbor_coherence,
    order_parameter,
    pair_difference,
    phase_slips,
)
from folk_dance_lab.model import Kick, Simulation, simulate
from folk_dance_lab.networks import (
    contact_graph,
    coupling_matrix,
    laplacian,
    spectrum,
    visual_graph,
)
from folk_dance_lab.plots import TEAL, floor_figure, playback_figure, playback_html, series, style

st.set_page_config(page_title="Folk Dance · Synchronization Lab", page_icon="◉", layout="wide")
ROOT = Path(__file__).parent
PAGES = [
    "Dance Floor",
    "Rhythm and Entrainment",
    "Synchronization Analysis",
    "Network Experiment Studio",
    "Forecasting and Mathematical Background",
]


@st.cache_data(max_entries=8, show_spinner=False)
def run_cached(config):
    return simulate(config)


@st.cache_data(max_entries=6, show_spinner=False)
def sweep_cached(n, budget, seeds, duration):
    return ensemble_sweep(range(seeds), n=n, budget=budget, duration=duration)


@st.cache_data(max_entries=4, show_spinner=False)
def forecast_cached(theta, phase_step):
    return benchmark(observables(theta), phase_step=phase_step)


def render(fig, key=None):
    fig.update_layout(
        template="plotly_dark" if dark else "plotly_white",
        font_color=muted,
        legend_font_color=text,
    )
    st.plotly_chart(
        fig,
        theme=None,
        use_container_width=True,
        key=key,
        config={"displaylogo": False, "toImageButtonOptions": {"scale": 3}},
    )


def table(columns):
    """Plain HTML table: unlike st.dataframe, it follows the selected appearance."""
    if isinstance(columns, list):
        columns = {name: [row[name] for row in columns] for name in columns[0]}

    def cell(value):
        return f"{value:.4g}" if isinstance(value, float) else escape(str(value))

    head = "".join(f"<th>{escape(name)}</th>" for name in columns)
    body = "".join(
        "<tr>" + "".join(f"<td>{cell(value)}</td>" for value in row) + "</tr>"
        for row in zip(*columns.values(), strict=True)
    )
    st.markdown(
        f"<div class='data'><table><thead><tr>{head}</tr></thead>"
        f"<tbody>{body}</tbody></table></div>",
        unsafe_allow_html=True,
    )


with st.sidebar:
    st.markdown(
        '<div class="wordmark">◉ &nbsp; FOLK DANCE<br><span>SYNCHRONIZATION LAB</span></div>',
        unsafe_allow_html=True,
    )
    page = st.radio("Explore the laboratory", PAGES)
    appearance = st.selectbox("Appearance", ["Midnight", "Paper"], index=0)
    st.divider()
    preset = st.selectbox(
        "Experiment preset",
        [
            "Connected circle",
            "Open contact chain",
            "Visual bridges",
            "Music-only entrainment",
            "Seven-unit accents",
            "Perturb & recover",
        ],
    )
    with st.form("simulation_controls"):
        with st.expander("Formation & interactions", expanded=True):
            n = st.slider("Dancers", 4, 24, 8, step=2)
            kind = st.selectbox(
                "Contact network",
                ["cycle", "path", "pairs"],
                index=1 if preset == "Open contact chain" else 0,
            )
            visual = st.selectbox(
                "Visual network",
                ["none", "second-neighbors", "all-to-all"],
                index=2 if preset == "Visual bridges" else 0,
            )
            kh = st.slider(
                "Contact coupling Kₕ",
                0.0,
                3.0,
                0.0 if preset == "Music-only entrainment" else 0.8,
                0.1,
            )
            kv = st.slider(
                "Visual coupling Kᵥ", 0.0, 2.0, 0.3 if preset == "Visual bridges" else 0.0, 0.1
            )
            budget_label = st.selectbox(
                "Coupling convention", ["Fixed edge coupling", "Fixed total channel budgets"]
            )
        with st.expander("Music & movement"):
            family = st.selectbox(
                "Forcing family",
                ["Phase-difference entrainment", "Structured accents", "Unforced"],
                index=1 if preset == "Seven-unit accents" else 0,
            )
            pattern = st.selectbox(
                "Accent grouping", ["regular", "2+2+3", "2+3+2", "3+2+2"], index=1
            )
            period = st.slider("Musical cycle period · s", 2.0, 8.0, 4.0, 0.25)
            width = st.slider("Accent width · cycle fraction", 0.02, 0.20, 0.07, 0.01)
            s1 = st.slider("Accent 1 strength", 0.0, 2.0, 1.0, 0.1)
            s2 = st.slider("Accent 2 strength", 0.0, 2.0, 0.7, 0.1)
            s3 = st.slider("Accent 3 strength", 0.0, 2.0, 0.9, 0.1)
            s4 = st.slider("Accent 4 strength · regular only", 0.0, 2.0, 0.7, 0.1)
            normalize = st.checkbox("Normalize accent envelope RMS", True)
            force = st.slider("Musical forcing strength F", 0.0, 2.0, 0.4, 0.1)
            movement_period = st.slider("Natural movement cycle · s", 2.0, 8.0, 4.25, 0.25)
            spread = st.slider("Natural frequency spread · rad/s", 0.0, 0.4, 0.08, 0.01)
        with st.expander("Perturbation & numerics"):
            duration = st.slider("Duration · s", 12, 60, 24, step=4)
            seed = st.number_input("Random seed", 0, 100000, 42)
            kick_enabled = st.checkbox("Enable phase kick", value=preset == "Perturb & recover")
            kick_time = st.slider("Kick time · fraction of run", 0.1, 0.8, 0.4, 0.1)
            kick_dancer = st.number_input("Perturbed dancer (1-based)", 1, n, 1)
            kick_amplitude = st.slider("Phase kick · rad", 0.0, 3.0, 1.2, 0.1)
        submitted = st.form_submit_button(
            "Run simulation", type="primary", use_container_width=True
        )
    st.caption(
        "DOP853 · rtol 10⁻⁸ · atol 10⁻¹⁰\n\nPublic demo: ≤24 dancers, ≤60 s, ≤120 playback frames."
    )

dark = appearance == "Midnight"
bg, panel, text, muted, border = (
    ("#0b141c", "#111f2a", "#e5eeef", "#97aab5", "#253642")
    if dark
    else ("#f5f5ef", "#ffffff", "#182d36", "#526774", "#dbe3df")
)
st.markdown(
    f"""
<style>

.stApp {{background:{bg};color:{text};
--text-color:{text};--background-color:{bg};--secondary-background-color:{panel};}}
[data-testid="stSidebar"] {{background:{panel};border-right:1px solid {border};}}
[data-testid="stSidebar"] * {{color:{text};}}
[data-testid="stHeader"] {{background:transparent;}}
.block-container {{padding-top:2.4rem;max-width:1480px;padding-bottom:3rem;}}
h1,h2,h3,p,label,[data-testid="stMetricValue"],[data-testid="stMetricLabel"] {{color:{text};}}
h1 {{font-size:2.85rem!important;letter-spacing:-.06em;line-height:1.08!important;}}
h2 {{font-size:1.45rem!important;letter-spacing:-.035em;}}
h3 {{font-size:1.05rem!important;}}
.wordmark {{font-size:1.2rem;font-weight:750;letter-spacing:.12em;color:{text};
margin-bottom:1.7rem;}}
.wordmark span {{font-size:.61rem;color:#15bbaa;letter-spacing:.19em;}}
.eyebrow {{font-size:.69rem;font-weight:700;letter-spacing:.22em;color:#16b8a6;
margin-bottom:.7rem;}}
.lede {{font-size:1.06rem;color:{muted};max-width:790px;line-height:1.7;}}
.tag {{display:inline-block;padding:5px 10px;border:1px solid {border};border-radius:20px;
font-size:.7rem;letter-spacing:.04em;color:{muted};margin-right:7px;}}
[data-testid="stMetric"] {{background:{panel};border:1px solid {border};border-radius:12px;
padding:17px 21px;}}
[data-testid="stMetricValue"] {{font-size:1.8rem;font-weight:600;}}
[data-testid="stCaptionContainer"] {{opacity:1;}}
[data-testid="stCaptionContainer"] p {{color:{muted};}}
.data {{overflow-x:auto;margin-bottom:1rem;}}
.data table {{width:100%;border-collapse:collapse;font-size:.88rem;color:{text};}}
.data th, .data td {{border:1px solid {border};padding:7px 11px;text-align:right;}}
.data th {{background:{panel};color:{muted};font-weight:600;}}
.data th:first-child, .data td:first-child {{text-align:left;}}
[data-testid="stExpander"] {{border-color:{border};}}
[data-testid="stForm"] {{border:0;padding:0;}}
[data-baseweb="select"] > div, [data-baseweb="input"], [data-baseweb="input"] input {{
background:{panel}!important;color:{text}!important;}}
[data-baseweb="popover"] *, [role="listbox"] {{background:{panel};color:{text};}}
[data-testid="stNumberInput"] button {{background:{panel};color:{text};}}
[data-testid="stDownloadButton"] button {{background:{panel};color:{text};}}
[data-testid="stSidebar"] [data-baseweb="select"] * {{color:{text};}}
[data-testid="stBaseButton-secondary"] {{background:{panel};color:{text};}}
.note {{border-left:2px solid #16b8a6;padding:8px 16px;color:{muted};
font-size:.88rem;line-height:1.6;}}
.footer {{border-top:1px solid {border};padding-top:18px;margin-top:35px;color:{muted};
font-size:.76rem;letter-spacing:.03em;}}
</style>""",
    unsafe_allow_html=True,
)

if submitted or "result" not in st.session_state:
    try:
        rng = np.random.default_rng(int(seed))
        music_kind = {
            "Phase-difference entrainment": "entrainment",
            "Structured accents": "accent",
            "Unforced": "none",
        }[family]
        config = Simulation(
            h=contact_graph(n, kind),
            v=visual_graph(n, visual),
            omega=2 * np.pi / movement_period + rng.normal(0, spread, n),
            theta0=rng.uniform(-1.7, 1.7, n),
            kh=kh,
            kv=kv,
            force=force,
            music=Music(
                kind=music_kind,
                period=period,
                pattern=pattern,
                width=width,
                strengths=(s1, s2, s3, s4),
                normalize=normalize,
            ),
            duration=duration,
            dt=0.05,
            budget="edge" if budget_label.startswith("Fixed edge") else "total",
            kick=Kick(duration * kick_time, int(kick_dancer) - 1, kick_amplitude)
            if kick_enabled
            else None,
        )
        with st.spinner("Integrating movement phases…"):
            st.session_state.result = run_cached(config)
        st.session_state.run_seed = int(seed)
    except (ValueError, RuntimeError) as exc:
        st.error(str(exc))
        if "result" not in st.session_state:
            st.stop()

result = st.session_state.result
c, t, theta = result.config, result.t, result.theta
r = order_parameter(theta)
active_n = len(c.h)

st.markdown(
    '<div class="eyebrow">COMPUTATIONAL MOVEMENT / INTERACTIVE RESEARCH</div>',
    unsafe_allow_html=True,
)
headings = {
    PAGES[0]: (
        "The mathematics of<br>moving together.",
        "Explore how touch, sight, and a shared rhythm bring a group into synchrony. "
        "A small mathematical world. Every movement computed.",
    ),
    PAGES[1]: (
        "One rhythm.<br>Many responses.",
        "Separate musical-cycle entrainment from structured accent forcing, "
        "and inspect what locking means in a finite observation window.",
    ),
    PAGES[2]: (
        "Look beneath<br>the collective motion.",
        "Measure coherence, winding, recovery, and the local geometry of stability.",
    ),
    PAGES[3]: (
        "Change the network.<br>Keep the comparison fair.",
        "Compare paths, cycles, and pairs with identical initial conditions and "
        "explicit coupling budgets.",
    ),
    PAGES[4]: (
        "Predict with care.<br>Explain with mathematics.",
        "Test autonomous forecasts against simple baselines. Understand the "
        "assumptions behind every equation and every claim.",
    ),
}
st.markdown(
    f"<h1>{headings[page][0]}</h1><p class='lede'>{headings[page][1]}</p>", unsafe_allow_html=True
)
st.markdown(
    f"<span class='tag'>{active_n} DANCERS</span><span class='tag'>"
    f"{c.music.kind.upper()}</span><span class='tag'>"
    f"{c.duration:g} s · SEED {st.session_state.run_seed}</span>",
    unsafe_allow_html=True,
)
st.write("")

if page == PAGES[0]:
    cols = st.columns(4)
    cols[0].metric("Final global coherence", f"{r[-1]:.3f}")
    neighbor = neighbor_coherence(theta, c.h)
    cols[1].metric("Final contact coherence", f"{neighbor[-1]:.3f}")
    cols[2].metric("Contact / visual edges", f"{int(c.h.sum() / 2)} / {int(c.v.sum() / 2)}")
    cols[3].metric("Musical cycle", f"{c.music.period:.2f} s")
    st.write("")
    st.subheader("The dance floor")
    st.caption(
        "Color and clock-hand direction encode computed movement phase. Solid gold: "
        "contact. Dotted violet: visual links. Play or scrub the shared timeline below."
    )
    fig = playback_figure(result)
    fig.update_layout(
        template="plotly_dark" if dark else "plotly_white",
        paper_bgcolor=bg,
        plot_bgcolor=bg,
        font_color=muted,
        legend_font_color=text,
    )
    fig.layout.updatemenus[0].bgcolor = panel
    fig.layout.updatemenus[0].bordercolor = border
    components.html(
        playback_html(fig),
        height=630,
    )
    st.markdown(
        '<div class="note">An abstract phase model inspired by group formations. '
        "The radial sway is a phase glyph, not validated choreography or biomechanics. "
        "Playback subsamples the solver output; exports retain every sample.</div>",
        unsafe_allow_html=True,
    )
    with st.expander("Inspect an exact simulation sample"):
        index = st.slider("Simulation sample", 0, len(t) - 1, 0)
        render(floor_figure(result, index), "snapshot")
        table(
            {"dancer": np.arange(1, active_n + 1), "unwrapped phase · rad": theta[index]},
        )
    st.subheader("Take the experiment with you")
    downloads = st.columns(3)
    downloads[0].download_button(
        "↓ Trajectory CSV",
        export_csv(result),
        "trajectory.csv",
        "text/csv",
        on_click="ignore",
        use_container_width=True,
    )
    downloads[1].download_button(
        "↓ Complete run JSON",
        export_json(result),
        "simulation.json",
        "application/json",
        on_click="ignore",
        use_container_width=True,
    )
    downloads[2].download_button(
        "↓ Complete run NPZ",
        export_npz(result),
        "simulation.npz",
        "application/octet-stream",
        on_click="ignore",
        use_container_width=True,
    )
    st.caption(
        "JSON and NPZ contain graphs, solver settings, phases, and all model inputs for "
        "re-simulation. CSV contains trajectory data only; download JSON alongside it."
    )

elif page == PAGES[1]:
    m = c.music
    left, right = st.columns([1.65, 1])
    with left:
        st.subheader("The musical signal")
        signal = m.envelope(t)
        render(
            series(
                t,
                {
                    "Accent envelope g(t)": signal,
                    "Cycle reference sin φₘ(t)": np.sin(m.phase(t)),
                    "Active dancer 1 drive D₁(t)": m.drive(t, theta[:, 0]),
                },
                "Signal amplitude",
            )
        )
        if m.kind != "accent":
            st.caption(
                "The accent envelope is an illustrative comparison here. The active "
                "simulation uses "
                + ("sin(φₘ − θᵢ)." if m.kind == "entrainment" else "no musical drive.")
            )
        pulse_count = sum(PATTERNS[m.pattern])
        st.caption(
            f"Accent grouping: {m.pattern}. One musical cycle = {pulse_count} equal units. "
            "Movement phase θ is separate from cycle phase φₘ and pulse phase "
            f"{pulse_count}φₘ. Equal cycle periods do not mean equal pulse rates across "
            "the four-unit regular and seven-unit patterns."
        )
    with right:
        st.subheader("Two distinct models")
        st.latex(r"D_i=\sin(\phi_m(t)-\theta_i)")
        st.caption("Phase-difference entrainment: continuous attraction to musical cycle phase.")
        st.latex(r"D_i=g(t)\,Z(\theta_i),\quad Z=-\sin\theta_i")
        st.caption(
            "Structured accents: smooth periodic envelope multiplied by a chosen phase "
            "response curve. This is a modeling assumption."
        )
        st.metric("Envelope RMS before scaling", f"{m.rms:.3f}")
        st.caption(
            "RMS normalization fixes ∫g²dt/T=1. It does not fix the state-dependent "
            "energy of gZ or make the two forcing families energy-equivalent."
        )
    st.subheader("Finite-window 1:1 entrainment diagnostics")
    if m.kind == "none":
        st.info("This run is unforced. The musical reference below is hypothetical.")
    d = entrainment(t, theta, m)
    table(
        {
            "dancer": np.arange(1, active_n + 1),
            "cycle PLV": d["plv"],
            "frequency mismatch · rad/s": d["frequency_error"],
            "tail slip count": [s["total"] for s in d["slips"]],
        }
    )
    st.caption(
        "Last 30% of the run. PLV measures lag concentration; frequency mismatch is "
        "a least-squares slope of unwrapped θ−φₘ. Neither alone proves asymptotic "
        "locking. Other p:q relations are not tested."
    )
    render(
        series(
            t,
            {
                f"Dancer {i + 1} − musical cycle": theta[:, i] - m.phase(t)
                for i in range(min(active_n, 4))
            },
            "Unwrapped cycle lag · rad",
        )
    )

elif page == PAGES[2]:
    st.subheader("Coherence across scales")
    render(
        series(
            t, {"Global R": r, "Contact mean cos Δ": neighbor_coherence(theta, c.h)}, "Coherence"
        )
    )
    a, b = st.columns(2)
    i = a.selectbox("First dancer", list(range(1, active_n + 1)), index=0) - 1
    j = b.selectbox("Second dancer", list(range(1, active_n + 1)), index=1) - 1
    delta = pair_difference(theta, i, j)
    render(
        series(
            t,
            {"Unwrapped Δ": delta, "Wrapped Δ": pair_difference(theta, i, j, True)},
            "θⱼ − θᵢ · rad",
        )
    )
    st.metric("Accepted phase-slip transitions", phase_slips(delta)["total"])
    st.caption(
        "Winding cells are centered at 2πk. A crossing is accepted 0.15 rad past "
        "an odd-π boundary; returns count again. Imposed kicks can count as crossings. "
        "Between-sample slips may be missed. Wrapped differences lie in [−π, π)."
    )
    left, right = st.columns(2)
    with left:
        st.subheader("Graph geometry")
        effective = coupling_matrix(c.h, c.v, c.kh, c.kv, c.budget)
        vals = np.linalg.eigvalsh(laplacian(effective))
        st.metric("Effective algebraic connectivity λ₂", f"{vals[1]:.4f} s⁻¹")
        render(
            style(
                go.Figure(go.Bar(x=np.arange(active_n), y=vals, marker_color=TEAL))
            ).update_layout(xaxis_title="Mode", yaxis_title="Eigenvalue · s⁻¹")
        )
        with st.expander("Unweighted channel spectra"):
            st.write({"contact": spectrum(c.h).tolist(), "visual": spectrum(c.v).tolist()})
    with right:
        st.subheader("Independent local stability check")
        exp = eigenmode_experiment(n=active_n)
        render(
            series(
                exp["t"],
                {"Nonlinear simulation": exp["observed"], "Linear prediction": exp["predicted"]},
                "Eigenmode amplitude",
            )
        )
        st.caption(
            f"Separate unforced identical-frequency cycle experiment: amplitude 0.02 rad, "
            f"edge K=0.8. λ={exp['rate']:.4f} s⁻¹; maximum amplitude discrepancy "
            f"{exp['max_absolute_error']:.2e}. η′=−Lη applies locally near synchrony, "
            "with symmetric positive couplings. A common phase shift remains neutral."
        )
    st.subheader("Perturbation recovery")
    if c.kick is None:
        st.info("Enable a phase kick in the sidebar and run to compare against a matched control.")
    else:
        rt, error, recovered = perturbation_comparison(c)
        render(
            series(rt, {"Relative-phase RMS vs control": error}, "Error · rad", cursor=c.kick.time)
        )
        st.write(
            "Recovery: "
            + (
                f"{recovered:.2f} s after kick"
                if recovered is not None
                else "not observed within this recording"
            )
        )
        st.caption(
            "Compare to a no-kick run, remove the circular common phase displacement, "
            "then require RMS ≤0.1 rad for 2 s. Control values at the extra kick sample "
            "are linearly interpolated. This measures relative-phase recovery, "
            "not absolute alignment to music."
        )

elif page == PAGES[3]:
    st.subheader("Matched network comparison")
    st.write(
        "Each seed draws new frequencies and initial phases, reused across all formations "
        "and coupling values. The same comparison is repeated over many seeds, because one "
        "random draw can reverse the ranking. These independent experiments are unforced and "
        "have no visual links, so contact topology is the only network variable."
    )
    convention = st.radio("Experiment coupling budget", ["edge", "total"], horizontal=True)
    st.caption(
        "edge: each edge has weight K. total: the sum of undirected edge weights equals "
        "K for each nonempty channel. These answer different questions."
    )
    seeds = st.slider("Random seeds", 5, 20, 10, 5)
    if st.button("Run reproducible sweep", type="primary"):
        with st.spinner(f"Running nine matched experiments for {seeds} seeds…"):
            st.session_state.sweep_rows = sweep_cached(active_n, convention, seeds, 18)
    if "sweep_rows" in st.session_state:
        rows = st.session_state.sweep_rows
        fig = go.Figure()
        # Small horizontal offsets keep the seed ranges of the formations apart.
        for graph, offset in (("path", -0.02), ("cycle", 0), ("pairs", 0.02)):
            selected = [row for row in rows if row["formation"] == graph]
            fig.add_trace(
                go.Scatter(
                    x=[row["coupling"] + offset for row in selected],
                    y=[row["mean_R"] for row in selected],
                    error_y=dict(
                        type="data",
                        symmetric=False,
                        array=[row["p95_R"] - row["mean_R"] for row in selected],
                        arrayminus=[row["mean_R"] - row["p05_R"] for row in selected],
                    ),
                    mode="lines+markers",
                    name=graph,
                )
            )
        render(
            style(fig).update_layout(
                xaxis_title="K · s⁻¹", yaxis_title="Tail R · mean, 5–95% of seeds"
            )
        )
        table(
            {
                "formation": [row["formation"] for row in rows],
                "K": [row["coupling"] for row in rows],
                "budget": [row["budget"] for row in rows],
                "mean R": [row["mean_R"] for row in rows],
                "5th percentile": [row["p05_R"] for row in rows],
                "95th percentile": [row["p95_R"] for row in rows],
                "seeds above path": [
                    "–"
                    if row["formation"] == "path"
                    else f"{row['seeds_above_path']}/{row['seeds']}"
                    for row in rows
                ],
            }
        )
        st.download_button(
            "↓ Sweep JSON", json.dumps(rows, indent=2), "sweep.json", "application/json"
        )
        st.caption(
            "Points are means over seeds 0, 1, 2, …; bars span the 5th to 95th percentile of "
            "seeds. Points are "
            "offset sideways for legibility. The last column counts seeds in which that "
            "formation was more coherent than the open path. The table describes the last "
            "executed sweep; changing "
            "controls does not silently rerun it. Tail mean = last 30 samples "
            "at 0.1 s spacing of each 18 s run."
        )
    st.subheader("Theoretical comparison of contact graphs")
    rows = []
    for graph in ("path", "cycle", "pairs"):
        h = contact_graph(active_n, graph)
        for budget in ("edge", "total"):
            a = coupling_matrix(h, np.zeros_like(h), 1, 0, budget)
            values = np.linalg.eigvalsh(laplacian(a))
            rows.append(
                {
                    "formation": graph,
                    "budget": budget,
                    "edges": int(h.sum() / 2),
                    "λ₂ at K=1": max(0.0, float(values[1])),
                    "neutral modes": int(np.sum(abs(values) < 1e-10)),
                }
            )
    table(rows)
    st.caption(
        "λ₂ governs the slowest transverse linear relaxation only for connected, "
        "symmetric, unforced, identical-frequency systems near synchrony. "
        "Disconnected pairs cannot restore global synchrony by contact alone."
    )

else:
    tab1, tab2, tab3 = st.tabs(
        ["Forecast laboratory", "Mathematical background", "Research & limits"]
    )
    with tab1:
        st.subheader("Can a model forecast the next movement cycles?")
        st.write(
            "Targets: cos θ₁, sin θ₁, and global R. A 60/20/20 chronological split reports "
            "validation separately, then refits on the first 80% for a held-out test. "
            "The entire test is an autonomous rollout: no future phases, music, or graph "
            "inputs. These are within-run forecasts, not generalization to new dancers."
        )
        st.caption(
            "Fixed settings: ridge α=0.01; ESN 64 units, spectral radius 0.85, "
            "leak 0.4, seed 42. Features standardized on each training history only. "
            "ESN washout ≤20 samples. No tuning on validation or test data."
        )
        if st.button("Evaluate forecasters", type="primary"):
            try:
                with st.spinner("Fitting chronological baselines and reservoir…"):
                    # Uniform observation grid; extra exact-time kick sample is not a timestep.
                    ft = np.linspace(0, c.duration, int(c.duration / 0.2) + 1)
                    sampled = np.column_stack(
                        [np.interp(ft, t, theta[:, i]) for i in range(active_n)]
                    )
                    # The tempo baseline only applies when music drives the run.
                    step = c.music.omega * (ft[1] - ft[0]) if c.music.kind != "none" else None
                    st.session_state.forecast = forecast_cached(sampled, step)
                    st.session_state.forecast_t = ft
                    st.session_state.forecast_config = export_json(result)
            except (ValueError, RuntimeError) as exc:
                st.warning(str(exc))
        if "forecast" in st.session_state:
            f = st.session_state.forecast
            table(
                {
                    "model": [row["model"] for row in f["scores"]],
                    "phase error · rad": [row["phase_circular_rmse_rad"] for row in f["scores"]],
                    "R error": [row["order_parameter_rmse"] for row in f["scores"]],
                    "R outside 0–1": [row["out_of_range_R_fraction"] for row in f["scores"]],
                    "validation phase error": [row["validation_phase_rmse"] for row in f["scores"]],
                }
            )
            ft = st.session_state.forecast_t[f["test_start"] :]
            traces = {"Held-out true R": f["actual"][:, 2]}
            traces.update({key: pred[:, 2] for key, pred in f["predictions"].items()})
            render(series(ft, traces, "Order parameter R"))
            st.caption(
                "Music tempo simply continues dancer 1 at the known tempo. When dancers are "
                "locked to the music it is nearly exact, so beating persistence is not evidence "
                "of a powerful forecaster. The ESN score also changes with its random "
                "initialization. Forecasts are not clipped to [0,1]; out-of-range fractions are "
                "reported. "
                "A circular phase score avoids the 2π discontinuity. Scores describe "
                "the last evaluated run; run again after changing the simulation."
            )
            report = {
                "scores": f["scores"],
                "train_end": f["train_end"],
                "test_start": f["test_start"],
                "time_s": ft.tolist(),
                "actual": f["actual"].tolist(),
                "predictions": {k: v.tolist() for k, v in f["predictions"].items()},
                "simulation": json.loads(st.session_state.forecast_config),
                "protocol": "60/20/20 chronological; fixed hyperparameters; autonomous test",
            }
            st.download_button(
                "↓ Forecast report JSON", json.dumps(report), "forecast.json", "application/json"
            )
    with tab2:
        st.latex(
            r"\dot\theta_i=\omega_i+K_h\sum_jH_{ij}\sin(\theta_j-\theta_i)"
            r"+K_v\sum_jV_{ij}\sin(\theta_j-\theta_i)+F_iD_i"
        )
        st.info(
            "Positive coupling is attractive in this implementation. Negative leading signs "
            "with the same phase-difference order would give repulsive coupling. "
            "The standalone engine accepts signed coefficients."
        )
        st.latex(r"R(t)=\left|\frac1N\sum_j e^{i\theta_j(t)}\right|,\qquad L=D-A")
        st.latex(r"\dot\eta=-L_A\eta,\qquad a_k(t)=a_k(0)e^{-\lambda_k t}")
        st.markdown((ROOT / "docs/MATHEMATICAL_AUDIT.md").read_text())
    with tab3:
        st.markdown((ROOT / "docs/RESEARCH.md").read_text())

st.markdown(
    '<div class="footer">FOLK DANCE SYNCHRONIZATION LAB &nbsp; / &nbsp; v0.1.0 '
    "&nbsp; / &nbsp; An open scientific instrument · No motion capture or recorded music</div>",
    unsafe_allow_html=True,
)
