import numpy as np
from numpy.testing import assert_allclose

from folk_dance_lab.forcing import Music
from folk_dance_lab.model import Simulation, simulate
from folk_dance_lab.networks import contact_graph, visual_graph
from folk_dance_lab.plots import floor_traces, playback_figure


def test_playback_frames_and_rhythm_are_simulation_outputs():
    c = Simulation(
        contact_graph(4),
        visual_graph(4),
        np.ones(4),
        np.arange(4) * 0.3,
        music=Music(kind="accent"),
        duration=2,
    )
    result = simulate(c)
    fig = playback_figure(result)
    assert len(fig.frames) <= 120
    assert_allclose(fig.data[5].y, c.music.drive(result.t, result.theta[:, 0]))
    for frame in fig.frames:
        k = int(frame.name)
        assert_allclose(frame.data[3].customdata, result.theta[k])
        assert_allclose(frame.data[4].x, result.t[k])


def test_clock_hands_encode_movement_phase():
    theta = np.array([0, np.pi / 2, np.pi, -np.pi / 2])
    traces = floor_traces(theta, contact_graph(4), visual_graph(4))
    xx = np.array([x for x in traces[2].x if x is not None]).reshape(-1, 2)
    yy = np.array([y for y in traces[2].y if y is not None]).reshape(-1, 2)
    assert_allclose(xx[:, 1] - xx[:, 0], 0.25 * np.cos(theta), atol=1e-15)
    assert_allclose(yy[:, 1] - yy[:, 0], 0.25 * np.sin(theta), atol=1e-15)
