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
from folk_dance_lab.networks import contact_graph, coupling_matrix, laplacian, visual_graph
from folk_dance_lab.player import circle_html, game_html, player_html
from folk_dance_lab.plots import GOLD, TEAL, series, style
from folk_dance_lab.scenes import SCENES, scene_config

st.set_page_config(page_title="Folk Dance Synchronization Lab", page_icon="◉", layout="wide")
ROOT = Path(__file__).parent
START, JOIN, GAME, FLOOR, MUSIC, STEP, COMPARE, PREDICT, MATHS = PAGES = [
    "Start here",
    "Join the circle",
    "Game: lead the dance",
    "Make your own dance",
    "Following the music",
    "Staying in step",
    "Lines, circles and pairs",
    "Predicting the dance",
    "The maths, step by step",
]
FORMATIONS = {"Circle": "cycle", "Open line": "path", "Separate pairs": "pairs"}
SIGHT = {"Nobody": "none", "Next but one": "second-neighbors", "Everyone": "all-to-all"}
STYLES = {"Steady pull": "entrainment", "Accented beats": "accent", "No music": "none"}
NAMES = {
    "persistence": "Freeze: repeat the last position",
    "linear": "Linear model",
    "esn": "Small neural network",
    "music tempo": "Keep the beat",
}

# Every setting has a key, so choices survive visits to pages that hide the controls.
DEFAULTS = {
    "n": 8,
    "formation": "Circle",
    "sight": "Nobody",
    "kh": 0.8,
    "kv": 0.3,
    "style": "Steady pull",
    "force": 0.8,
    "pattern": "2+2+3",
    "period": 2.0,
    "movement_period": 2.05,
    "spread": 0.1,
    "duration": 24,
    "seed": 42,
    "kick": False,
    "kick_time": 10,
    "kick_dancer": 1,
    "kick_amplitude": 2.0,
    "budget": "Each link",
    "width": 0.07,
    "s1": 1.0,
    "s2": 0.7,
    "s3": 0.9,
    "s4": 0.7,
    "normalize": True,
}
PRESETS = {
    "Holding hands, with music": {},
    "Holding hands, no music": {"style": "No music"},
    "Open line": {"formation": "Open line"},
    "Music only, no contact": {"kh": 0.0},
    "Everyone can see everyone": {"sight": "Everyone", "kh": 0.0, "style": "No music"},
    "Seven-beat accents": {"style": "Accented beats"},
    "Someone stumbles": {"kick": True},
}
for name, value in DEFAULTS.items():
    st.session_state[name] = st.session_state.get(name, value)


def apply_preset():
    st.session_state.update(DEFAULTS | PRESETS[st.session_state.preset])


@st.cache_data(max_entries=16, show_spinner=False)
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


def theme():
    return {"bg": bg, "panel": panel, "text": text, "muted": muted, "border": border, "dark": dark}


def play(result):
    components.html(player_html(result, theme()), height=540)


def real_music():
    """Links to real folk music and dances, shown on two pages."""
    st.subheader("Hear the real thing")
    st.markdown(
        "The tune in this app was made up by computer to follow the model. It is **not** real "
        "folk or Balkan music. In many real dances, the beats come in uneven groups of 2 and 3, "
        "which dancers feel as quick and slow steps:"
    )
    st.markdown(
        "- **Abdala** (Bulgaria), 9 beats, 2+2+2+3: "
        "[watch the dance](https://www.youtube.com/watch?v=I4efhvr4Fqg)\n"
        "- **Makedonsko horo** (Bulgaria), 7 beats, 3+2+2: "
        "[watch the dance](https://www.youtube.com/watch?v=wv8o_x9njBE). You can choose this "
        "beat grouping in the app.\n"
        "- **Karşılama** (Turkey), 9 beats, 2+2+2+3: "
        "[listen to the music](https://www.youtube.com/watch?v=-XKjjcBBbAE)\n"
        "- **Gankino horo**, a kind of kopanitsa (Bulgaria), 11 beats, 2+2+3+2+2: "
        "[listen to the music](https://www.youtube.com/watch?v=ftFDlml_zp4), played fast and then "
        "slowly"
    )


def heading(title, lede):
    st.markdown(f"<h1>{title}</h1><p class='lede'>{lede}</p>", unsafe_allow_html=True)


def settings():
    """Sidebar controls for the visitor's own dance; changes apply immediately."""
    st.selectbox("Start from an example", list(PRESETS), key="preset", on_change=apply_preset)
    st.slider("Number of dancers", 4, 24, step=2, key="n")
    st.selectbox("Formation", list(FORMATIONS), key="formation")
    st.slider(
        "Pull through held hands",
        0.0,
        3.0,
        step=0.1,
        key="kh",
        help="How strongly dancers adjust to the neighbours they hold hands with. 0 means "
        "no hands. Called Kₕ in the maths.",
    )
    st.selectbox("Who they watch", list(SIGHT), key="sight")
    if st.session_state.sight != "Nobody":
        st.slider(
            "Pull through watching", 0.0, 2.0, step=0.1, key="kv", help="Called Kᵥ in the maths."
        )
    st.selectbox("Music", list(STYLES), key="style")
    if st.session_state.style != "No music":
        st.slider("Pull of the music", 0.0, 2.0, step=0.1, key="force", help="F in the maths.")
        st.selectbox("Beat grouping", list(PATTERNS), key="pattern")
        st.slider("Length of one musical cycle · s", 1.5, 6.0, step=0.1, key="period")
    st.checkbox("Make someone stumble", key="kick")
    if st.session_state.kick:
        st.session_state.kick_dancer = min(st.session_state.kick_dancer, st.session_state.n)
        st.number_input("Which dancer", 1, st.session_state.n, key="kick_dancer")
        st.slider("When · s", 1, 11, key="kick_time")
        st.slider("How far out of step · radians", 0.0, 3.0, step=0.1, key="kick_amplitude")
    with st.expander("More settings"):
        st.slider("Dancers' natural cycle · s", 1.5, 6.0, step=0.05, key="movement_period")
        st.slider("Difference in natural pace · rad/s", 0.0, 0.6, step=0.02, key="spread")
        st.slider("Length of the dance · s", 12, 60, step=4, key="duration")
        st.number_input("Random start", 0, 100000, key="seed")
        st.selectbox(
            "Strength applies to",
            ["Each link", "All links together"],
            key="budget",
            help="'All links together' divides a fixed total strength among the links.",
        )
        if st.session_state.style == "Accented beats":
            st.slider("Accent width · share of cycle", 0.02, 0.20, step=0.01, key="width")
            for i in range(len(PATTERNS[st.session_state.pattern])):
                st.slider(f"Accent {i + 1} strength", 0.0, 2.0, step=0.1, key=f"s{i + 1}")
            st.checkbox("Keep overall accent power fixed", key="normalize")


def build_config():
    s = st.session_state
    rng = np.random.default_rng(int(s.seed))
    # Hidden accent settings are replaced by valid ones when accents are not in use.
    accents = (
        dict(width=s.width, strengths=(s.s1, s.s2, s.s3, s.s4), normalize=s.normalize)
        if s.style == "Accented beats"
        else {}
    )
    return Simulation(
        h=contact_graph(s.n, FORMATIONS[s.formation]),
        v=visual_graph(s.n, SIGHT[s.sight]),
        omega=2 * np.pi / s.movement_period + rng.normal(0, s.spread, s.n),
        theta0=rng.uniform(-np.pi, np.pi, s.n),
        kh=s.kh,
        kv=s.kv if s.sight != "Nobody" else 0.0,
        force=s.force,
        music=Music(kind=STYLES[s.style], period=s.period, pattern=s.pattern, **accents),
        duration=s.duration,
        dt=0.05,
        budget="edge" if s.budget == "Each link" else "total",
        kick=Kick(float(s.kick_time), int(s.kick_dancer) - 1, s.kick_amplitude) if s.kick else None,
    )


with st.sidebar:
    st.markdown('<div class="wordmark">Folk Dance<br>Synchronization Lab</div>', True)
    page = st.radio("Pages", PAGES, label_visibility="collapsed")
    appearance = st.radio("Appearance", ["Light", "Dark"], horizontal=True)
    if page in (FLOOR, MUSIC, STEP, PREDICT):
        st.divider()
        st.markdown("**Your dance**")
        settings()

dark = appearance == "Dark"
bg, panel, text, muted, border, link = (
    ("#0b141c", "#111f2a", "#e5eeef", "#a5b6c0", "#2b3d4a", "#2ed0bd")
    if dark
    else ("#faf8f3", "#ffffff", "#182d36", "#4c606b", "#dbe0db", "#0b7a6f")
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
h1 {{font-size:2.1rem!important;letter-spacing:-.02em;line-height:1.2!important;}}
h2 {{font-size:1.4rem!important;letter-spacing:-.01em;}}
h3 {{font-size:1.05rem!important;}}
.wordmark {{font-size:1.15rem;font-weight:700;line-height:1.35;color:{text};margin-bottom:1.2rem;}}
.lede {{font-size:1.12rem;color:{muted};max-width:760px;line-height:1.65;}}
[data-testid="stMarkdownContainer"] li {{color:{text};}}
[data-testid="stMarkdownContainer"] :is(p,li) {{max-width:820px;line-height:1.65;}}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {{line-height:1.4;}}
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
[data-testid="stBaseButton-primary"] p {{color:#ffffff;}}
/* Wide formulas scroll sideways on phones. */
.katex-display {{overflow-x:auto;overflow-y:hidden;padding:.3rem 0;}}
[data-testid="stMarkdownContainer"] :is(th,td) {{border-color:{border}!important;}}
.footer a {{color:{link};}}
.note {{border-left:2px solid #16b8a6;padding:8px 16px;color:{muted};
font-size:.88rem;line-height:1.6;}}
.footer {{border-top:1px solid {border};padding-top:18px;margin-top:35px;color:{muted};
font-size:.8rem;}}
</style>""",
    unsafe_allow_html=True,
)

if page in (FLOOR, MUSIC, STEP, PREDICT):
    try:
        with st.spinner("Computing the dance…"):
            result = st.session_state.result = run_cached(build_config())
    except (ValueError, RuntimeError) as exc:
        st.error(str(exc))
        st.stop()
    c, t, theta = result.config, result.t, result.theta
    r = order_parameter(theta)

if page == START:
    heading(
        "How do dancers fall into step without a leader?",
        "In a folk dance circle, each dancer holds hands with only two others. Still, the whole "
        "circle can end up moving as one. This small simulation lets you see and hear how that "
        "happens, and when it doesn't.",
    )
    st.markdown("Pick a scene and press **Play**. Turn your sound on if you can.")
    titles = [s.title for s in SCENES]
    scene = SCENES[titles.index(st.radio("Scene", titles, label_visibility="collapsed"))]
    st.markdown(scene.setup)
    result = run_cached(scene_config(scene))
    play(result)
    st.markdown(f"**What happens:** {scene.notice}")
    if scene.music:
        st.caption(
            "The tune was made up for this app. It is not real folk or Balkan music. There are "
            "links to the real thing further down this page."
        )
    with st.expander("How to read the picture"):
        st.markdown(
            "- **Every dancer repeats one simple movement:** a hop that ends in a stamp. Each "
            "dancer's stamp has its own pitch.\n"
            "- **The dots** show when each dancer stamps, one row per dancer. Scattered dots mean "
            "they are out of step. Dots lined up in columns mean they stamp together.\n"
            "- **The percentage** is 100% when everyone is at exactly the same point of the "
            "movement, and near 0% when they are spread evenly around it.\n"
            "- **The gold lines** are held hands."
        )
    st.header("Where the idea came from")
    st.markdown(
        "I started folk dancing in the spring of 2024. We do dances from Bulgaria, Turkey, "
        "Romania, Hungary and other countries, and in many of them we hold hands, link pinkies "
        "or even hold each other's belts. Every year, new members join who don't know the dances "
        "yet, and they tend to copy a senior dancer next to them."
    )
    st.markdown(
        "That reminded me of the Kuramoto model, in which many oscillators, each with its own "
        "rhythm, pull on one another. At the time I was doing my master's under Prof. Hayato "
        "Chiba, who [proved the Kuramoto conjecture](https://doi.org/10.1017/etds.2013.68): "
        "Kuramoto's prediction of how synchrony appears in a group of infinitely many "
        "oscillators as the pull between them grows. This app is my way of putting the two "
        "together."
    )
    st.markdown("*Sim Jia Hui*")
    real_music()
    st.header("Why is this interesting?")
    st.markdown(
        "**Agreeing with your neighbours is not the same as agreeing as a group.** In scene 4, "
        "every dancer is fairly close to the two people beside them, yet the circle as a whole "
        "never comes together. When 300 simulated circles started at random, 54 of them, "
        "about one in six, ended up stuck like this. With shared music, none did. An open line "
        "cannot get stuck in this way, because the wave needs a closed loop to travel around."
    )
    st.markdown(
        "**Dance makes an abstract question easy to picture.** How do many separate rhythms "
        "become one? The same kind of equation is used to study electric power networks, "
        "coordinated vehicles and synchronized clocks. A dance circle has the same ingredients: "
        "who is connected to whom, how strongly, and whether there is a shared signal."
    )
    st.markdown(
        "**The same questions have been asked of real dancers.** Researchers recorded 13 folk "
        "dancers in a circle, with a leader in the centre, and took away touch, "
        "sight or music in turn. Each loss made the group less synchronized. This model has "
        "the same three ingredients, so it offers a simple place to think about what each one "
        "does."
    )
    st.markdown(
        '<div class="note">This is a simplified model, not a recording or a prediction of real '
        "people. Here, dancers who hold hands affect each other equally, whereas a "
        "newcomer copying a senior dancer is more one-sided. Whether real circles get "
        "stuck in waves is a question it raises, not one it answers, although waves like these "
        "have been seen among violinists linked in a ring who heard each other with a delay. "
        "The waves themselves are well known to mathematicians. Sources are under "
        "<b>The maths, step by step</b>.</div>",
        unsafe_allow_html=True,
    )
    st.header("Where to go next")
    st.markdown(
        f"- **{JOIN}:** become one of the dancers yourself.\n"
        f"- **{GAME}:** you hear the music, and seven dancers depend on you.\n"
        f"- **{FLOOR}:** choose the dancers, formation and music yourself.\n"
        f"- **{COMPARE}:** see which formation gets into step best.\n"
        f"- **{MATHS}:** build up the equation from a single dancer."
    )

elif page == JOIN:
    heading(
        "Join the circle",
        "You are one of eight dancers. The other seven are simulated and respond to you as you "
        "tap. Can you get into step with them? Can you get them to follow you?",
    )
    components.html(circle_html(theme()), height=700, scrolling=True)
    st.subheader("Things to try")
    st.markdown(
        "1. **Join in.** Watch and listen first, then tap each time the others stamp.\n"
        "2. **Lead them.** Once you are together, slowly speed up or slow down. The others can "
        "only feel you through your two neighbours, yet the whole circle may follow.\n"
        "3. **Lose them.** Go much faster. At some point they can no longer keep up. If your "
        "hands get tired, let the computer tap for you.\n"
        "4. **Change the coupling strength** while you dance. It sets how strongly dancers who "
        "hold hands pull on each other. With a loose grip, the others soon stop following you; "
        "with a firm one, you can lead them much faster.\n"
        "5. **Compete with the music.** Turn the music on and try to lead again.\n"
        "6. **Break a wave.** Sometimes the circle gets stuck in a wave, as in scene 4 on the "
        "start page. Stop tapping for a while. This lets go of your neighbours' hands and "
        "turns the circle into a line, which cannot hold a wave."
    )
    st.caption("Your taps stay in your browser. Nothing is recorded or sent.")
    st.subheader("How fast can you lead them?")
    st.markdown(
        "There is an exact limit. Suppose the other dancers share the same natural pace, "
        "$\\omega$, and you keep a steady pace, $\\Omega$, whatever they do. In a circle of $N$ "
        "dancers without music, they can follow you when"
    )
    st.latex(r"|\Omega-\omega|<\frac{2K}{N-1}")
    st.markdown(
        "**Why?** To change pace, every dancer needs a pull from their neighbours, and all of it "
        "has to come from you. You have two hands, and each can pull with strength at most $K$. "
        "That total, $2K$, is shared among $N-1$ dancers. So the more dancers there are, the "
        "more gently you have to lead."
    )
    with st.expander("Proof"):
        st.markdown(
            "Number the others $1,\\dots,m$ with $m=N-1$, and let "
            "$\\theta_0=\\theta_{m+1}$ be you. Write $g_i=K\\sin(\\theta_{i+1}-\\theta_i)$ for "
            "$i=0,\\dots,m$. If everyone keeps your pace, then "
            "$\\Omega-\\omega=g_i-g_{i-1}$ for each $i=1,\\dots,m$. Adding these up gives "
            "$m(\\Omega-\\omega)=g_m-g_0$. Since $|g_i|\\le K$, this requires "
            "$|\\Omega-\\omega|\\le 2K/m$.\n\n"
            "Conversely, if $|\\Omega-\\omega|<2K/m$, take $g_i=(i-m/2)(\\Omega-\\omega)$ and gaps "
            "$\\arcsin(g_i/K)$. These are antisymmetric, so they add up to zero around the "
            "circle, as they must. Every gap is smaller than a quarter of a cycle, so the "
            "linearization is minus a graph Laplacian with positive weights and one dancer (you) "
            "held fixed. All its eigenvalues are negative, so the state is stable.\n\n"
            "The result is local: from some starting positions, the circle can settle into a wave "
            "instead. Oscillators driven by one leader, or *pacemaker*, on rings and chains were "
            "studied by Radicchi and Meyer-Ortmanns (2006); see the sources under "
            f"**{MATHS}**."
        )

elif page == GAME:
    heading(
        "Lead the dance",
        "You are the only one who can hear the music. Step in time, and bring the whole circle "
        "with you through your two hands.",
    )
    components.html(game_html(theme()), height=680, scrolling=True)
    st.subheader("How to play")
    st.markdown(
        "- **Step** when a mark reaches the ring: left arrow, right arrow, or the spacebar to "
        "stamp. On a phone, use the buttons.\n"
        "- **Gold light** means that a dancer is in step with the music. The more dancers in the "
        "light, the more points each step is worth.\n"
        "- **Miss three steps in a row** and you lose the lead until your next good step.\n"
        "- **Let go** of your neighbours with the up arrow, and press it again to take their "
        "hands. You will need this once the wave comes.\n"
        "- Wireless headphones can delay the sound. If you always seem to be late, try without "
        "them."
    )
    st.caption(
        "Your stars are kept in your browser only. The steps and tunes were made up for this game."
    )
    with st.expander("What is real here?"):
        st.markdown(
            "The seven dancers are not scripted. They follow the same equation as in the rest "
            "of the app, and your steps set the position of the dancer they hold hands with. "
            "The waves, the recoveries and the limit on how fast you can pull people along all "
            "come from the model.\n\n"
            "The points and stars are only for fun, and nothing here has been compared with how "
            "people really lead a dance."
        )

elif page == FLOOR:
    heading(
        "Make your own dance",
        "Change the settings on the left, then press Play. The dance is recalculated each time.",
    )
    play(result)
    late = float(r[t >= c.duration * 0.8].mean())
    verdict = (
        "the group is in step"
        if late > 0.9
        else "the group is partly in step"
        if late > 0.5
        else "the group is not in step"
    )
    st.markdown(f"**By the end, {verdict}** ({late:.0%} on average over the last fifth).")
    st.markdown(
        "**Things to try**\n"
        "- Set *Pull through held hands* to 0, then raise it slowly. When do the stamps merge?\n"
        "- Choose *Holding hands, no music* and try several numbers under *More settings → "
        "Random start*. Can you find a circle that gets stuck?\n"
        "- Turn the circle into separate pairs. Each pair agrees, but does the group?"
    )
    with st.expander("Download this dance"):
        downloads = st.columns(3)
        for column, label, data, filename, mime in zip(
            downloads,
            ["Trajectory CSV", "Complete run JSON", "Complete run NPZ"],
            [export_csv(result), export_json(result), export_npz(result)],
            ["trajectory.csv", "simulation.json", "simulation.npz"],
            ["text/csv", "application/json", "application/octet-stream"],
            strict=True,
        ):
            column.download_button(
                label, data, filename, mime, on_click="ignore", use_container_width=True
            )
        st.caption(
            "CSV holds the position of each dancer over time. JSON and NPZ also hold every "
            "setting, so the dance can be recomputed exactly."
        )

elif page == MUSIC:
    heading(
        "Following the music",
        "Music gives everyone the same signal. Do the dancers lock on to it, and do they land "
        "on the beat or slightly off it?",
    )
    play(result)
    m = c.music
    if m.kind == "none":
        st.info("There is no music in this dance. Choose a music style on the left.")
    else:
        d = entrainment(t, theta, m)
        locked = (d["plv"] > 0.99) & (np.abs(d["frequency_error"]) < 0.02)
        lag = np.angle(np.mean(np.exp(1j * d["lag"]), axis=0)) * m.period / (2 * np.pi)
        st.markdown(
            f"**{int(locked.sum())} of {len(locked)} dancers are following the music** over the "
            "last 30% of the dance."
        )
        st.subheader("Early or late?")
        colors = [(TEAL if ok else "#a9b4ba") for ok in locked]
        fig = go.Figure(go.Bar(x=np.arange(1, len(lag) + 1), y=lag * 1000, marker_color=colors))
        render(
            style(fig, 300).update_layout(
                xaxis_title="Dancer", yaxis_title="Ahead of the beat · ms"
            )
        )
        st.markdown(
            "Below zero means the dancer stamps after the first beat of the cycle; above zero, "
            "before it. Dancers whose natural pace is slower than the music settle slightly late, "
            "and faster ones slightly early. They still keep the same tempo as the music. Grey "
            "bars are dancers who are not following it."
        )
        st.subheader("What the music does in the model")
        if m.kind == "entrainment":
            st.markdown(
                "**Steady pull:** at every moment, each dancer is drawn towards the current point "
                "of the musical cycle. The accents you hear come from the beat grouping, but in "
                "this style they do not affect the dancers. Choose *Accented beats* to let them."
            )
        else:
            one = np.linspace(0, m.period, 400)
            render(
                style(
                    go.Figure(go.Scatter(x=one, y=m.envelope(one), line_color=GOLD)), 260
                ).update_layout(xaxis_title="Time within one cycle · s", yaxis_title="Strength")
            )
            st.markdown(
                f"**Accented beats:** the music pulls only around its accents, grouped "
                f"{m.pattern}. Each accent draws dancers towards their stamp. With several "
                "accents per cycle, the pulls can compete, so dancers may lock on less firmly."
            )
    real_music()
    if m.kind != "none":
        with st.expander("Exact measurements"):
            table(
                {
                    "dancer": np.arange(1, len(lag) + 1),
                    "phase locking (0–1)": d["plv"],
                    "pace difference · rad/s": d["frequency_error"],
                    "full turns gained or lost": [s["total"] for s in d["slips"]],
                }
            )
            st.caption(
                "Measured over the last 30% of the run, comparing one movement cycle with one "
                "musical cycle. A dancer counts as following when phase locking exceeds 0.99 and "
                "the pace difference is below 0.02 rad/s. A short run cannot prove permanent "
                "locking."
            )

elif page == STEP:
    heading(
        "Staying in step",
        "A closer look at your dance: the whole group, two chosen dancers, and what happens "
        "after a stumble.",
    )
    st.subheader("The whole group, and neighbours only")
    render(
        series(t, {"Whole group": r, "Dancers holding hands": neighbor_coherence(theta, c.h)}, "")
    )
    st.markdown(
        "1 means perfectly in step. When the hand-holding line is high but the group line stays "
        "low, neighbours agree and the group does not."
    )
    st.subheader("Two dancers")
    a, b = st.columns(2)
    i = a.selectbox("First dancer", range(1, c.h.shape[0] + 1), index=0) - 1
    j = b.selectbox("Second dancer", range(1, c.h.shape[0] + 1), index=1) - 1
    delta = pair_difference(theta, i, j)
    render(series(t, {f"Dancer {j + 1} ahead of dancer {i + 1}": delta / (2 * np.pi)}, "Cycles"))
    st.markdown(
        "A flat line means the two keep a constant distance in the movement. A steady slope means "
        f"one keeps overtaking the other. In this dance, that happened "
        f"**{phase_slips(delta)['total']}** times."
    )
    st.subheader("Recovering from a stumble")
    if c.kick is None:
        st.info("Tick “Make someone stumble” on the left to see how the group recovers.")
    else:
        rt, error, recovered = perturbation_comparison(c)
        render(series(rt, {"Disturbance": error}, "Radians", cursor=c.kick.time))
        st.markdown(
            f"**The group recovered in {recovered:.1f} s.**"
            if recovered is not None
            else "**The group did not recover before the dance ended.**"
        )
        st.caption(
            "Compared with the same dance without the stumble, ignoring a shift shared by "
            "everyone. Recovered means below 0.1 rad for at least 2 s."
        )
    with st.expander("For mathematicians: how the network sets the speed"):
        vals = np.linalg.eigvalsh(laplacian(coupling_matrix(c.h, c.v, c.kh, c.kv, c.budget)))
        exp = eigenmode_experiment(n=c.h.shape[0])
        st.markdown(
            "Near synchrony, with equal natural paces and no music, small differences obey "
            "$\\dot\\eta=-L\\eta$, where $L$ is the weighted graph Laplacian. Each eigenmode fades "
            f"as $e^{{-\\lambda_k t}}$. For your network, the slowest rate is $\\lambda_2=$ "
            f"{max(0.0, vals[1]):.3f} per second."
        )
        render(
            series(
                exp["t"],
                {"Full simulation": exp["observed"], "Linear theory": exp["predicted"]},
                "Size of a small disturbance",
            )
        )
        st.caption(
            f"A separate check on a circle with K = 0.8: the largest difference between theory "
            f"and simulation is {exp['max_absolute_error']:.1e} rad."
        )

elif page == COMPARE:
    heading(
        "Lines, circles and pairs",
        "Which formation gets into step best? Every formation gets the same dancers and the same "
        "starting positions, without music. Because luck matters, we repeat it many times.",
    )
    left, right = st.columns(2)
    count = left.slider("Number of dancers", 4, 24, 8, step=2, key="compare_n")
    seeds = right.slider("Number of random groups", 5, 20, 10, 5)
    budget = st.radio(
        "What should be equal?",
        ["Strength of each link", "Total strength of all links"],
        horizontal=True,
        help="A circle has one more link than an open line. Equal strength per link therefore "
        "gives the circle slightly more in total.",
    )
    if st.button("Compare formations", type="primary"):
        convention = "edge" if budget.startswith("Strength") else "total"
        with st.spinner("Dancing…"):
            st.session_state.sweep_rows = sweep_cached(count, convention, seeds, 18)
            st.session_state.sweep_label = (
                f"{count} dancers, {seeds} random groups, {budget.lower()}"
            )
    if "sweep_rows" in st.session_state:
        rows = st.session_state.sweep_rows
        labels = {value: name for name, value in FORMATIONS.items()}
        fig = go.Figure()
        # Small horizontal offsets keep the ranges of the formations apart.
        for graph, offset, color in (
            ("path", -0.02, "#7c83e8"),
            ("cycle", 0, TEAL),
            ("pairs", 0.02, "#e08a4c"),
        ):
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
                    name=labels[graph],
                    line_color=color,
                )
            )
        render(
            style(fig).update_layout(
                xaxis_title="Pull between dancers", yaxis_title="In step after 18 s (0–1)"
            )
        )
        st.caption(
            f"Shown: {st.session_state.sweep_label}. Points are averages; bars cover the middle "
            "90% of groups. Points are shifted sideways slightly so the bars do not overlap."
        )
        middle = {row["formation"]: row for row in rows if row["coupling"] == 0.8}
        st.markdown(
            f"At a pull of 0.8, the circle was better in step than the open line in "
            f"**{middle['cycle']['seeds_above_path']} of {middle['cycle']['seeds']}** groups."
        )
        with st.expander("All numbers"):
            table(
                {
                    "formation": [labels[row["formation"]] for row in rows],
                    "pull": [row["coupling"] for row in rows],
                    "average": [row["mean_R"] for row in rows],
                    "5th percentile": [row["p05_R"] for row in rows],
                    "95th percentile": [row["p95_R"] for row in rows],
                }
            )
            st.download_button(
                "Comparison JSON", json.dumps(rows, indent=2), "sweep.json", "application/json"
            )
    st.subheader("How to think about it")
    st.markdown(
        "- **Circle:** news of a change can travel both ways round, so differences even out "
        "faster.\n"
        "- **Open line:** the two ends are far apart and only linked through everyone between "
        "them.\n"
        "- **Separate pairs:** partners agree with each other, but nothing connects one pair to "
        "the next.\n\n"
        "Here the dancers start less than a third of a cycle apart. If they start anywhere at "
        "all, a circle can also get stuck in a wave, as in scene 4 on the start page. So the "
        "circle is usually quicker, but not always safer."
    )

elif page == PREDICT:
    heading(
        "Predicting the dance",
        "Suppose you watch the first 80% of a dance. Could you say where dancer 1 will be for "
        "the rest of it?",
    )
    st.markdown(
        "Four methods try. Each sees the same first part of your dance, then has to continue alone."
    )
    st.markdown(
        "- **Freeze** assumes nothing changes. It is the least we should expect to beat.\n"
        "- **Linear model** learns a simple rule for getting from one moment to the next.\n"
        "- **Small neural network** (an *echo state network*) also keeps a memory of the past.\n"
        "- **Keep the beat** is told the tempo of the music and simply continues."
    )
    # A uniform grid; the extra sample at a stumble is not a regular time step.
    ft = np.linspace(0, c.duration, int(c.duration / 0.2) + 1)
    sampled = np.column_stack([np.interp(ft, t, x) for x in theta.T])
    step = c.music.omega * (ft[1] - ft[0]) if c.music.kind != "none" else None
    try:
        f = st.session_state.forecast = forecast_cached(sampled, step)
    except (ValueError, RuntimeError) as exc:
        st.warning(f"One of the methods failed on this dance: {exc}")
        st.stop()
    rest = ft[f["test_start"] :]
    traces = {"What really happens": f["actual"][:, 0]}
    traces |= {NAMES[k]: v[:, 0] for k, v in f["predictions"].items()}
    fig = series(rest, traces, "Position in the movement")
    fig.data[0].line = dict(width=6, color="#8b9aa3")
    for trace, color in zip(fig.data[1:], ["#d2a03f", "#7c83e8", "#e0605f", TEAL], strict=False):
        trace.line.color = color
    fig.update_traces(line_shape="spline")
    render(fig)
    st.caption(
        "The curve peaks (+1) each time dancer 1 stamps. A good prediction stays on top of the "
        "thick grey line."
    )
    errors = {NAMES[row["model"]]: row["phase_circular_rmse_rad"] for row in f["scores"]}
    table(
        {
            "method": list(errors),
            "typical error (% of a cycle)": [f"{e / (2 * np.pi):.1%}" for e in errors.values()],
        }
    )
    st.subheader("What this shows")
    st.markdown(
        "Once the dancers are locked to the music, the future is easy: just keep the beat. A "
        "neural network can look impressive next to *Freeze*, but that is a low bar. In our tests "
        "over 60 dances that included a stumble, it beat the linear model only about half the "
        "time, and *Keep the beat* was far more accurate than both. Try a dance "
        "without music, or one where someone stumbles late."
    )
    with st.expander("Technical details"):
        table(
            {
                "method": [NAMES[row["model"]] for row in f["scores"]],
                "phase error · rad": [row["phase_circular_rmse_rad"] for row in f["scores"]],
                "error in R": [row["order_parameter_rmse"] for row in f["scores"]],
                "phase error in validation · rad": [
                    row["validation_phase_rmse"] for row in f["scores"]
                ],
            }
        )
        st.markdown(
            "Targets are $\\cos\\theta_1$, $\\sin\\theta_1$ and $R$, sampled every 0.2 s and split "
            "60/20/20 in time order. Models are refitted on the first 80%, and the last 20% is "
            "predicted recursively with no further input. Errors are root-mean-square, with phase "
            "error measured around the circle. The linear model is ridge regression (α = 0.01); "
            "the echo state network has 64 units, spectral radius 0.85 and leak 0.4. Settings "
            "were fixed in advance, and the network's score depends on its random initialization."
        )
        report = {
            "scores": f["scores"],
            "time_s": rest.tolist(),
            "actual": f["actual"].tolist(),
            "predictions": {k: v.tolist() for k, v in f["predictions"].items()},
            "simulation": json.loads(export_json(result)),
            "protocol": "60/20/20 chronological; fixed hyperparameters; autonomous test",
        }
        st.download_button(
            "Forecast report JSON", json.dumps(report), "forecast.json", "application/json"
        )

else:
    heading(
        "The maths, step by step",
        "The whole model is one equation. Here it is, built up one dancer at a time.",
    )
    st.header("1. One dancer is a clock hand")
    st.markdown(
        "A repeated movement can be drawn as a hand going round a clock. We only track **where in "
        "the movement** the dancer is, written $\\theta$ (theta), and how fast they go round when "
        "left alone, $\\omega$ (omega). The dancer stamps each time the hand passes the start."
    )
    st.latex(r"\text{speed of the hand}=\dot\theta=\omega")
    st.header("2. Two dancers adjust to each other")
    st.markdown(
        "If your partner is a little ahead, you speed up; if they are behind, you slow down. The "
        "sine function does exactly this: it is positive when the other is ahead, negative when "
        "they are behind, and zero when you match. $K$ is how strongly you respond."
    )
    st.latex(r"\dot\theta_{\text{you}}=\omega+K\,\sin(\theta_{\text{partner}}-\theta_{\text{you}})")
    a, b = st.columns(2)
    k = a.slider("How strongly they respond, K", 0.0, 2.0, 0.5, 0.1)
    apart = b.slider("How far apart they start (% of a cycle)", 5, 50, 30, 5)
    time = np.linspace(0, 10, 300)
    gap = (
        2 * np.arctan(np.tan(np.pi * apart / 100) * np.exp(-2 * k * time)) / (2 * np.pi)
        if apart < 50
        else np.full(300, 0.5)
    )
    fig = series(time, {"Gap between the two dancers": gap * 100}, "% of a cycle")
    render(fig.update_layout(yaxis_range=[-2, 54]))
    st.markdown(
        "Two dancers with the same natural pace always close the gap, faster for larger $K$. The "
        "one exception is starting exactly half a cycle apart: each is pulled equally both ways, "
        "so nothing moves. The slightest nudge would break that balance."
    )
    st.header("3. A whole group")
    st.markdown(
        "Each dancer adds up the pulls from everyone they are linked to. The formation decides "
        "who that is. This is known as the **Kuramoto model** on a network."
    )
    st.latex(
        r"\dot\theta_i=\underbrace{\omega_i}_{\text{own pace}}"
        r"+\underbrace{K_h\sum_{\text{hands}}\sin(\theta_j-\theta_i)}_{\text{touch}}"
        r"+\underbrace{K_v\sum_{\text{watched}}\sin(\theta_j-\theta_i)}_{\text{sight}}"
        r"+\underbrace{F\sin(\phi-\theta_i)}_{\text{music}}"
    )
    st.markdown(
        "The music term works like one more partner, whose position in the cycle is $\\phi$ (phi). "
        "The difference is that the music never adjusts to the dancers."
    )
    st.header("4. Measuring “in step”")
    st.markdown(
        "Draw every dancer as a dot on one clock face, then find the average position of the dots. "
        "If they are bunched together, the average lies near the edge. If they are spread out, it "
        "lies near the centre. Its distance from the centre is $R$, between 0 and 1."
    )
    spread = st.slider("How spread out the dancers are (% of the clock)", 0, 100, 40, 5)
    angles = 2 * np.pi * spread / 100 * (np.arange(8) - 3.5) / 8 + np.pi / 2
    points, mean = np.exp(1j * angles), np.exp(1j * angles).mean()
    ring = np.exp(1j * np.linspace(0, 2 * np.pi, 200))
    fig = go.Figure(
        [
            go.Scatter(x=ring.real, y=ring.imag, mode="lines", line_color=border),
            go.Scatter(
                x=[0, mean.real], y=[0, mean.imag], mode="lines", line=dict(color=GOLD, width=6)
            ),
            go.Scatter(
                x=points.real, y=points.imag, mode="markers", marker=dict(size=16, color=TEAL)
            ),
        ]
    )
    left, right = st.columns([1, 1])
    with left:
        render(
            style(fig, 320).update_layout(
                showlegend=False,
                xaxis=dict(visible=False, range=[-1.2, 1.2]),
                yaxis=dict(visible=False, range=[-1.2, 1.2], scaleanchor="x"),
            )
        )
    right.metric("In step, R", f"{abs(mean):.2f}")
    right.markdown("The gold line reaches from the centre to the average position.")
    right.latex(r"R=\left|\frac1N\sum_j e^{i\theta_j}\right|")
    st.header("5. Why a circle can get stuck")
    st.markdown(
        "Go once around the circle and add up the gaps between neighbours, each measured the "
        "short way round the clock. You return to the "
        "dancer you started from, so the total must be a whole number of turns: 0, or 1, or −1, "
        "and so on. If it is 0, the gaps can shrink away. If it is 1, they cannot all shrink, "
        "because the total stays at 1 unless some pair drifts a full half cycle apart."
    )
    st.markdown(
        "With 8 dancers, the group then settles with each dancer about an eighth of a cycle ahead "
        "of the next. Both neighbours pull equally in opposite directions, so everyone stays put. "
        "Mathematicians call this a **twisted state**. An open line has no loop, so it has no such "
        "trap. Music breaks the trap by pulling everyone towards the same point."
    )
    st.header("Go deeper")
    with st.expander("Complete equations, assumptions and accuracy"):
        st.markdown((ROOT / "docs/MATHEMATICAL_AUDIT.md").read_text(encoding="utf-8"))
    with st.expander("Research behind this, sources and limits"):
        st.markdown((ROOT / "docs/RESEARCH.md").read_text(encoding="utf-8"))

st.markdown(
    '<div class="footer">Folk Dance Synchronization Lab by Sim Jia Hui · '
    '<a href="https://github.com/simjiahui/folk-dance-synchronization-lab">Code and full '
    "results</a> · A mathematical model; no recordings of people</div>",
    unsafe_allow_html=True,
)
