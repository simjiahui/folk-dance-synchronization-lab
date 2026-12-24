"""The short guided scenes on the start page, and how often a circle gets stuck."""

from dataclasses import dataclass
from functools import partial

import numpy as np

from .forcing import Music
from .metrics import order_parameter, wrap
from .model import Kick, Simulation, simulate
from .networks import contact_graph, visual_graph

DANCERS = 8
TEMPO = Music(kind="entrainment", period=2.0)
SILENCE = Music(kind="none", period=2.0)


@dataclass(frozen=True)
class Scene:
    title: str
    setup: str
    notice: str
    hands: bool
    music: bool
    seed: int = 4
    kick: Kick | None = None


SCENES = [
    Scene(
        "Scene 1: Everyone on their own",
        "Eight dancers start at different moments. Each has a slightly different natural pace, "
        "and nobody pays attention to anyone else.",
        "The stamps stay scattered. Now and then a few coincide, but only by chance.",
        hands=False,
        music=False,
    ),
    Scene(
        "Scene 2: Holding hands",
        "The same dancers and the same start, but now each one feels the pull of the two "
        "neighbours whose hands they hold. There is still no music and no leader.",
        "Within a few seconds the scattered stamps merge into one. Nobody can feel the whole "
        "group, yet the whole group agrees.",
        hands=True,
        music=False,
    ),
    Scene(
        "Scene 3: Someone stumbles",
        "Now with music as well. After 10 seconds, dancer 3 is suddenly thrown almost half a "
        "cycle out of step.",
        "The neighbours are pulled off slightly, then the circle and the music bring "
        "everyone back together.",
        hands=True,
        music=True,
        kick=Kick(10.0, 2, 2.6),
    ),
    Scene(
        "Scene 4: The circle that gets stuck",
        "Holding hands without music again, as in scene 2. Only the starting positions and "
        "natural paces are different.",
        "The stamps never merge. They travel around the circle as a wave: each dancer is "
        "fairly close to their neighbours, but opposite dancers are out of step.",
        hands=True,
        music=False,
        seed=11,
    ),
    Scene(
        "Scene 5: Music frees the circle",
        "The same start as the stuck circle, but this time everyone also hears the music.",
        "The shared beat gives everyone the same reference, and the wave disappears.",
        hands=True,
        music=True,
        seed=11,
    ),
]


def group(seed, hands=True, music=False, formation="cycle", **settings):
    """Dancers with different natural paces, starting anywhere in the cycle."""
    rng = np.random.default_rng(seed)
    return Simulation(
        contact_graph(DANCERS, formation),
        visual_graph(DANCERS),
        2 * np.pi / 2.1 + rng.normal(0, 0.2, DANCERS),
        rng.uniform(-np.pi, np.pi, DANCERS),
        kh=1.0 if hands else 0.0,
        kv=0.0,
        force=0.8 if music else 0.0,
        music=TEMPO if music else SILENCE,
        **settings,
    )


def scene_config(scene):
    return group(scene.seed, scene.hands, scene.music, duration=24, kick=scene.kick)


def winding(theta):
    """Net full turns of phase going once around the circle; nonzero means a wave."""
    return int(np.rint(np.sum(wrap(np.roll(theta, -1) - theta)) / (2 * np.pi)))


def _outcome(seed, formation, music):
    r = simulate(
        group(seed, music=music, formation=formation, duration=40, dt=0.1, rtol=1e-6, atol=1e-8)
    )
    return {
        "R": float(order_parameter(r.theta[-30:]).mean()),
        "wave": formation == "cycle" and winding(r.theta[-1]) != 0,
    }


def stuck_ensemble(seeds, map_fn=map):
    """Outcome after 40 s for a hand-holding circle, with music, and an open line."""
    seeds = list(seeds)
    report = {"seeds": len(seeds)}
    for name, formation, music in (
        ("circle", "cycle", False),
        ("circle_with_music", "cycle", True),
        ("line", "path", False),
    ):
        runs = list(map_fn(partial(_outcome, formation=formation, music=music), seeds))
        report[name] = {
            "stuck_in_wave": sum(run["wave"] for run in runs),
            "R_above_0.9": sum(run["R"] > 0.9 for run in runs),
            "median_R": float(np.median([run["R"] for run in runs])),
        }
    return report
