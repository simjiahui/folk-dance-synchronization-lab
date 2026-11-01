from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).parents[1] / "app.py")


def app():
    return AppTest.from_file(APP, default_timeout=30).run()


def by_label(elements, label):
    return next(e for e in elements if e.label == label)


def test_default_and_download_widgets():
    at = app()
    assert not at.exception
    assert len(at.metric) == 4
    downloads = at.get("download_button")
    assert len(downloads) == 3
    for element in downloads:
        assert element.proto.url
    before = at.session_state.result.theta.copy()
    by_label(at.slider, "Contact coupling Kₕ").set_value(1.4)
    by_label(at.button, "Run simulation").click().run()
    assert not at.exception
    assert at.session_state.result.config.kh == 1.4
    assert abs(at.session_state.result.theta - before).max() > 0.01


def test_all_pages_and_experiment_actions():
    at = app()
    nav = by_label(at.radio, "Explore the laboratory")
    for page in nav.options[1:]:
        by_label(at.radio, "Explore the laboratory").set_value(page).run()
        assert not at.exception, page
        if page == "Network Experiment Studio":
            by_label(at.button, "Run reproducible sweep").click().run()
            assert len(at.session_state.sweep_rows) == 9
            assert not at.exception
        if page == "Forecasting and Mathematical Background":
            by_label(at.button, "Evaluate three forecasters").click().run()
            assert len(at.session_state.forecast["scores"]) == 3
            assert not at.exception


def test_accent_kick_and_light_theme():
    at = app()
    by_label(at.selectbox, "Appearance").set_value("Paper").run()
    by_label(at.selectbox, "Forcing family").set_value("Structured accents")
    by_label(at.checkbox, "Enable phase kick").check()
    by_label(at.button, "Run simulation").click().run()
    assert not at.exception
    assert at.session_state.result.config.music.kind == "accent"
    assert at.session_state.result.config.kick is not None
    by_label(at.radio, "Explore the laboratory").set_value("Synchronization Analysis").run()
    assert not at.exception
