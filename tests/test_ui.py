from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parents[1] / "app.py")


def app(page=None):
    at = AppTest.from_file(APP, default_timeout=30).run()
    if page:
        by_label(at.radio, "Pages").set_value(page).run()
    assert not at.exception
    return at


def by_label(elements, label):
    return next(e for e in elements if e.label == label)


def test_start_page_scenes():
    at = app()
    assert sum(m.value.count("youtube.com/watch") for m in at.markdown) == 4
    scenes = by_label(at.radio, "Scene")
    for title in scenes.options:
        by_label(at.radio, "Scene").set_value(title).run()
        assert not at.exception, title


def test_settings_apply_at_once_and_survive_navigation():
    at = app("Make your own dance")
    assert len(at.get("download_button")) == 3
    before = at.session_state.result.theta.copy()
    by_label(at.slider, "Pull through held hands").set_value(1.4).run()
    assert at.session_state.result.config.kh == 1.4
    assert abs(at.session_state.result.theta - before).max() > 0.01
    by_label(at.radio, "Pages").set_value("The maths, step by step").run()
    by_label(at.radio, "Pages").set_value("Staying in step").run()
    assert not at.exception
    assert at.session_state.result.config.kh == 1.4


def test_every_example_runs():
    at = app("Make your own dance")
    for name in by_label(at.selectbox, "Start from an example").options:
        by_label(at.selectbox, "Start from an example").set_value(name).run()
        assert not at.exception, name
        assert not at.error, name
    assert at.session_state.result.config.kick is not None  # The last example is a stumble.
    # Fewer dancers than the chosen stumbling dancer must not break the controls.
    by_label(at.number_input, "Which dancer").set_value(8).run()
    by_label(at.slider, "Number of dancers").set_value(4).run()
    assert not at.exception
    assert at.session_state.result.config.kick.dancer == 3


@pytest.mark.parametrize("style", ["Steady pull", "Accented beats", "No music"])
def test_analysis_pages(style):
    at = app("Following the music")
    by_label(at.selectbox, "Music").set_value(style).run()
    by_label(at.radio, "Appearance").set_value("Dark").run()
    by_label(at.checkbox, "Make someone stumble").check().run()
    assert not at.exception
    by_label(at.radio, "Pages").set_value("Staying in step").run()
    assert not at.exception
    by_label(at.radio, "Pages").set_value("Predicting the dance").run()
    assert not at.exception
    assert len(at.session_state.forecast["scores"]) == (3 if style == "No music" else 4)


def test_comparison_and_maths():
    at = app("Lines, circles and pairs")
    by_label(at.slider, "Number of random groups").set_value(5).run()
    by_label(at.button, "Compare formations").click().run()
    assert not at.exception
    assert len(at.session_state.sweep_rows) == 9
    by_label(at.radio, "Pages").set_value("The maths, step by step").run()
    by_label(at.slider, "How far apart they start (% of a cycle)").set_value(50).run()
    assert not at.exception


def test_join_the_circle():
    app("Join the circle")


def test_game():
    app("Game: lead the dance")
