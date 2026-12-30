"""Real-browser checks against a running local app.

Run: python examples/browser_smoke.py [--screenshots]
Uses CHROMIUM_PATH, /usr/bin/chromium, or Playwright's installed browser.
"""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from folk_dance_lab.io import import_json

ROOT = Path(__file__).resolve().parents[1]
SHOTS = ROOT / "docs/screenshots"
PAGES = [
    "Join the circle",
    "Game: lead the dance",
    "Make your own dance",
    "Following the music",
    "Staying in step",
    "Lines, circles and pairs",
    "Predicting the dance",
    "The maths, step by step",
]


def settled(page):
    page.wait_for_timeout(600)
    page.locator('[data-test-script-state="notRunning"]').wait_for()
    assert page.locator('[data-testid="stException"]').count() == 0


def player(page):
    frame = page.locator('iframe[title="st.iframe"]').element_handle().content_frame()
    frame.wait_for_function("window.playerState")
    return frame


def check_game(page, frame):
    # Whole dances, played at once by the rules that visitors play by.
    play = "([dance, how]) => game.play(dance, how)"
    for dance in range(5):
        assert frame.evaluate(play, [dance, {"idle": True}])["stars"] == 0
        if dance < 3:
            assert frame.evaluate(play, [dance, {"error": 0.05, "skip": 6}])["stars"] == 3
            assert frame.evaluate(play, [dance, {"error": 0.1, "skip": 4}])["stars"] >= 1
    # Perfect steps cannot break the wave; letting go for a while can.
    stuck = frame.evaluate(play, [3, {}])
    freed = frame.evaluate(play, [3, {"error": 0.05, "free": [2, 4]}])
    assert stuck["stars"] == 0 and stuck["inStep"] < 3, stuck
    assert freed["stars"] >= 2 and freed["end"] == 8, freed
    assert frame.evaluate(play, [4, {"error": 0.05, "free": [0, 3]}])["stars"] >= 2

    # A real dance with the keyboard, then letting go and taking hands again.
    frame.get_by_role("button", name="Start").click()
    keys = {"left": "ArrowLeft", "right": "ArrowRight", "stamp": "Space"}
    for _ in range(5):
        wait, key = frame.evaluate("game.steps()[0]")
        page.wait_for_timeout(max(0, wait * 1000))
        page.keyboard.press(keys[key])
    state = frame.evaluate("game.state()")
    assert state["hits"] == 5 and state["points"] > 0 and state["audio"] == "running", state
    page.keyboard.press("ArrowUp")
    assert not frame.evaluate("game.state()")["hands"]
    page.keyboard.press("ArrowUp")
    assert frame.evaluate("game.state()")["hands"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", action="store_true")
    args = parser.parse_args()
    with sync_playwright() as p, TemporaryDirectory() as temporary:
        executable = os.environ.get("CHROMIUM_PATH")
        if not executable and Path("/usr/bin/chromium").exists():
            executable = "/usr/bin/chromium"
        browser = p.chromium.launch(
            executable_path=executable, args=["--no-sandbox", "--disable-dev-shm-usage"]
        )
        page = browser.new_page(viewport={"width": 1440, "height": 1200}, accept_downloads=True)
        errors = []
        page.on("pageerror", lambda error: errors.append(error.message))
        page.goto("http://127.0.0.1:8501", wait_until="networkidle")
        page.get_by_role("heading", name="Why is this interesting?").wait_for()

        # Play, sound scheduling, pause and seeking on a scene with music.
        page.get_by_text("Scene 3: Someone stumbles", exact=True).click()
        page.get_by_text("Now with music as well.").wait_for()  # The new scene has loaded.
        settled(page)
        frame = player(page)
        state = "window.playerState"
        assert frame.evaluate(state)["time"] == 0, "Playback must wait for the visitor"
        frame.get_by_role("button", name="Play").click()
        page.wait_for_timeout(1500)
        playing = frame.evaluate(state)
        assert playing["playing"] and 0.8 < playing["time"] < 3, playing
        assert playing["queued"] > 5 and playing["audio"] == "running", playing
        frame.get_by_role("button", name="Pause").click()
        paused = frame.evaluate(state)["time"]
        page.wait_for_timeout(300)
        assert frame.evaluate(state)["time"] == paused, "Pause did not stop playback"
        frame.evaluate("e => { const s = document.getElementById('seek'); s.value = e; "
                       "s.dispatchEvent(new Event('input')); }", 11.2)  # fmt: skip
        assert abs(frame.evaluate(state)["time"] - 11.2) < 0.06
        if args.screenshots:
            page.screenshot(path=str(SHOTS / "dance-floor.png"))

        for name in PAGES:
            page.get_by_test_id("stSidebar").get_by_text(name, exact=True).click()
            settled(page)
            if name == "Join the circle":
                frame = page.locator('iframe[title="st.iframe"]').element_handle().content_frame()
                frame.wait_for_function("window.circle")
                # The limit for leading the others, in the code that visitors run.
                for sign in (-1, 1):
                    inside, outside = (
                        frame.evaluate(
                            "([x, k]) => circle.drift(x * circle.reach(k), k, 200)", [sign * s, 1.5]
                        )
                        for s in (0.95, 1.05)
                    )
                    assert inside < 0.01 and outside > 1, (inside, outside)
                button = frame.locator("#tap")
                button.click()
                for _ in range(4):
                    page.wait_for_timeout(600)
                    page.keyboard.press("Space")
                state = frame.evaluate("circle.state()")
                assert state["taps"] == 4 and state["audio"] == "running", state
                page.wait_for_timeout(500)  # Faster repeats count as accidental.
                button.click()
                assert frame.evaluate("circle.state()")["taps"] == 5
                # The coupling can change mid-dance, and the spacebar still taps afterwards.
                frame.locator("#pull").focus()
                page.keyboard.press("End")
                assert "3.0" in frame.locator("#pullValue").inner_text()
                page.wait_for_timeout(500)
                page.keyboard.press("Space")
                assert frame.evaluate("circle.state()")["taps"] == 6
                frame.get_by_label("Tap for me").check()
                frame.locator("#music").check()
                page.wait_for_timeout(6000)
                assert frame.evaluate("circle.state()")["taps"] >= 3
                if args.screenshots:
                    page.screenshot(path=str(SHOTS / "join.png"))
            if name == "Game: lead the dance":
                frame = page.locator('iframe[title="st.iframe"]').element_handle().content_frame()
                frame.wait_for_function("window.game")
                check_game(page, frame)
                if args.screenshots:
                    page.screenshot(path=str(SHOTS / "game.png"))
            if name == "Make your own dance":
                page.get_by_text("Download this dance").click()
                for label in ("Trajectory CSV", "Complete run NPZ", "Complete run JSON"):
                    with page.expect_download() as info:
                        page.get_by_role("button", name=label).click()
                    assert info.value.failure() is None
                info.value.save_as(Path(temporary) / "run.json")
                assert import_json((Path(temporary) / "run.json").read_bytes()).theta.shape[1] == 8
            if name == "The maths, step by step":
                page.get_by_text("Complete equations, assumptions and accuracy").click()
                page.get_by_role("heading", name="Leading a circle").wait_for()
                shown = page.get_by_test_id("stMain")
                assert shown.locator(".katex").count() > 80
                assert shown.locator(".katex-error").count() == 0
                assert "$" not in shown.inner_text(), "A formula is shown as source text"
            if name == "Lines, circles and pairs":
                page.get_by_role("button", name="Compare formations").click()
                page.get_by_text("All numbers").wait_for(timeout=60000)
                settled(page)
            if args.screenshots:
                slug = {"Lines, circles and pairs": "formations", "Predicting the dance": "predict"}
                if name in slug:
                    page.screenshot(path=str(SHOTS / f"{slug[name]}.png"))
        page.get_by_text("Dark", exact=True).click()
        settled(page)
        assert not errors, errors
        browser.close()
        print(json.dumps({"pages_checked": 1 + len(PAGES), "page_errors": errors}))


if __name__ == "__main__":
    main()
