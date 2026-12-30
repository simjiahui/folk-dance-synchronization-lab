"""Browser pages with animation and sound: the dance player, "Join the circle" and the game.

Dancer motion and stamps come from the simulated phases. The tune is an original
pattern synthesized in the browser; it follows the simulated musical cycle.
"""

import json
from importlib.resources import files

import numpy as np

from .forcing import PATTERNS, Music
from .metrics import order_parameter

# Scale steps above D for a four-cycle tune; None is a rest.
TUNES = {
    7: [
        [0, None, 2, None, 4, 3, 2],
        [3, None, 5, None, 4, None, 2],
        [4, None, 5, 6, 7, 5, 4],
        [3, None, 2, 1, 0, None, None],
    ],
    8: [
        [0, None, 2, None, 4, None, 3, 2],
        [3, None, 5, None, 4, None, 2, None],
        [4, None, 5, 6, 7, None, 5, 4],
        [3, None, 2, 1, 0, None, None, None],
    ],
}
SCALE = [0, 2, 3, 5, 7, 9, 10, 12]  # Semitones: D dorian.


def stamps(t, theta):
    """Times at which each dancer completes a cycle (first upward crossings of 2 pi k)."""
    times = []
    for phase in np.asarray(theta).T / (2 * np.pi):
        reached = np.floor(phase[0])
        found = []
        for i in range(1, len(t)):
            while phase[i] >= reached + 1:
                reached += 1
                share = (reached - phase[i - 1]) / (phase[i] - phase[i - 1])
                found.append(float(t[i - 1] + np.clip(share, 0, 1) * (t[i] - t[i - 1])))
        times.append(found)
    return times


def score(music, duration):
    """Notes [time, kind, value, loudness] that follow the simulated musical cycle."""
    if music.kind == "none":
        return []
    groups = PATTERNS[music.pattern]
    steps = 7 if sum(groups) == 7 else 8
    step = music.period / steps
    onsets = {int(round(x * steps)): s for x, s in zip(music.onsets, music.strengths, strict=False)}
    start = -music.phase0 / (2 * np.pi) * music.period
    notes = []
    cycle = int(np.floor(-start / music.period))
    while start + cycle * music.period < duration:
        for k in range(steps):
            time = start + (cycle * steps + k) * step
            if not 0 <= time < duration:
                continue
            if k in onsets:
                notes.append([time, "drum", 0 if k == 0 else 1, float(onsets[k])])
            else:
                notes.append([time, "tick", 0, 0.5])
            tone = TUNES[steps][cycle % 4][k]
            if tone is not None:
                notes.append([time, "tune", 62 + SCALE[tone], 1.0])
        cycle += 1
    return notes


def player_data(result):
    theta, config = result.theta, result.config
    return {
        "t": np.round(result.t, 4).tolist(),
        "phase": np.round(theta, 3).tolist(),
        "sync": np.round(order_parameter(theta), 4).tolist(),
        "stamps": [np.round(s, 3).tolist() for s in stamps(result.t, theta)],
        "notes": score(config.music, config.duration),
        "hands": np.argwhere(np.triu(config.h, 1) * config.kh != 0).tolist(),
        "sight": np.argwhere(np.triu(config.v, 1) * config.kv != 0).tolist(),
        "duration": config.duration,
        "stumble": [config.kick.time, config.kick.dancer] if config.kick else None,
    }


def _page(name, data, colors):
    """Self-contained page; colors gives bg, panel, text, muted, border and dark."""
    folder = files(__package__)
    page = folder.joinpath(name).read_text(encoding="utf-8")
    page = page.replace("/*STAGE*/", folder.joinpath("stage.js").read_text(encoding="utf-8"))
    return page.replace("/*DATA*/null", json.dumps(data, allow_nan=False)).replace(
        "/*COLORS*/null", json.dumps(colors)
    )


def player_html(result, colors):
    return _page("player.html", player_data(result), colors)


def circle_html(colors, dancers=8, period=2.1):
    """The visitor is dancer 1; the others are simulated live in the browser."""
    tune = Music(kind="entrainment", period=period)
    loop = 4 * period
    data = {
        "dancers": dancers,
        "period": period,
        "notes": score(tune, loop - 1e-9),
        "loop": loop,
    }
    return _page("circle.html", data, colors)


def game_html(colors, dancers=8):
    """The visitor hears the music and leads. Tunes are four cycles long, in units of a cycle."""
    tunes = {
        pattern: score(Music(kind="entrainment", period=1.0, pattern=pattern), 4 - 1e-9)
        for pattern in ("regular", "3+2+2")
    }
    return _page("game.html", {"dancers": dancers, "tunes": tunes}, colors)
