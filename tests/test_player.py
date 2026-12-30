import json
import re

import numpy as np
import pytest
from numpy.testing import assert_allclose
from scipy.integrate import solve_ivp

from folk_dance_lab.forcing import PATTERNS, Music
from folk_dance_lab.metrics import neighbor_coherence, order_parameter
from folk_dance_lab.model import Simulation, simulate
from folk_dance_lab.networks import contact_graph, visual_graph
from folk_dance_lab.player import circle_html, game_html, player_data, player_html, score, stamps
from folk_dance_lab.scenes import SCENES, scene_config, stuck_ensemble, winding


def test_stamps_are_completed_cycles():
    t = np.linspace(0, 10, 201)
    # Dancer 0 completes a cycle every 2 s. Dancer 1 wobbles over one boundary once only.
    theta = np.column_stack([np.pi * t + 0.1, 2 * np.pi + 0.3 * np.sin(t) - 0.1])
    first, second = stamps(t, theta)
    assert_allclose(first, 2 * np.arange(1, 6) - 0.1 / np.pi, atol=1e-9)
    assert len(second) == 1


@pytest.mark.parametrize("pattern", PATTERNS)
def test_audible_drums_match_simulated_onsets(pattern):
    m = Music(kind="accent", period=2.8, pattern=pattern)
    drums = [note[0] for note in score(m, 5.6) if note[1] == "drum"]
    assert_allclose(drums, np.r_[m.onsets, m.onsets + 1] * 2.8, atol=1e-12)
    assert score(Music(kind="none"), 10) == []


def test_player_receives_simulation_values():
    result = simulate(scene_config(SCENES[2]))
    data = player_data(result)
    assert_allclose(data["phase"], result.theta, atol=6e-4)
    assert_allclose(data["sync"], order_parameter(result.theta), atol=6e-5)
    assert len(data["hands"]) == 8
    page = player_html(result, {"bg": "#fff", "dark": False})
    embedded = json.loads(re.search(r"const D = (.*), C = ", page)[1])
    assert embedded == data


def test_scenes_do_what_their_captions_say():
    runs = [simulate(scene_config(scene)) for scene in SCENES]
    alone, hands, stumble, stuck, freed = [order_parameter(r.theta) for r in runs]
    t = runs[0].t
    assert alone.max() < 0.9 and alone[t > 18].mean() < 0.5
    assert hands[0] < 0.3 and hands[t > 6].min() > 0.95
    after = runs[2].t
    assert stumble[(after > 8) & (after < 10)].min() > 0.95
    assert stumble[np.searchsorted(after, 10.0)] < 0.85 and stumble[after > 13].min() > 0.95
    assert stuck[t > 5].max() < 0.5
    assert abs(winding(runs[3].theta[-1])) == 1
    assert neighbor_coherence(runs[3].theta, runs[3].config.h)[-1] > 0.6
    assert freed[t > 6].min() > 0.95 and winding(runs[4].theta[-1]) == 0


def test_stuck_ensemble_counts():
    report = stuck_ensemble([4, 11])
    assert report["circle"]["stuck_in_wave"] == 1
    assert report["circle_with_music"]["stuck_in_wave"] == 0
    assert report["line"]["stuck_in_wave"] == 0


@pytest.mark.parametrize("others", [3, 7])
def test_limit_for_leading_a_circle(others):
    # Phases relative to a steady leader who holds hands with the first and last dancer.
    k = 1.5

    def drift(difference):
        def rhs(_, x):
            ring = np.r_[0, x, 0]
            return -difference + k * (np.sin(ring[:-2] - x) + np.sin(ring[2:] - x))

        x = solve_ivp(rhs, (0, 200), np.zeros(others), t_eval=[100, 200], rtol=1e-8).y
        return abs(x[others // 2, 1] - x[others // 2, 0]) / (2 * np.pi)

    limit = 2 * k / others
    for sign in (-1, 1):
        assert drift(sign * 0.98 * limit) < 0.01
        assert drift(sign * 1.02 * limit) > 1


def test_circle_page_is_complete():
    page = circle_html({"bg": "#fff", "dark": False})
    assert not re.search(r"/\*(DATA|COLORS|STAGE)\*/", page)
    data = json.loads(re.search(r"const D = (.*), C = ", page)[1])
    assert data["notes"] and max(note[0] for note in data["notes"]) < data["loop"]


def test_game_page_is_complete():
    page = game_html({"bg": "#fff", "dark": False})
    assert not re.search(r"/\*(DATA|COLORS|STAGE)\*/", page)
    tunes = json.loads(re.search(r"const D = (.*), C = ", page)[1])["tunes"]
    for pattern, notes in tunes.items():
        # Drums fall where the steps of the dances do; times are in cycles.
        drums = [note[0] for note in notes if note[1] == "drum" and note[0] < 1 - 1e-9]
        assert_allclose(drums, Music(pattern=pattern).onsets, atol=1e-12)
        assert max(note[0] for note in notes) < 4


def test_letting_go_frees_a_circle_from_its_wave():
    # The other seven, left as an open line in a wave at the page's default pull.
    n, k = 7, 1.5
    line = Simulation(
        contact_graph(n, "path"),
        visual_graph(n),
        np.full(n, 2 * np.pi / 2.1),
        2 * np.pi * np.arange(1, 8) / 8,
        kh=k,
        duration=10,
    )
    r = order_parameter(simulate(line).theta)
    assert r[0] < 0.2 and r[-1] > 0.9
