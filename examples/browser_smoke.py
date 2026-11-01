"""Real-browser checks against a running local app; no external browsing required.

Run: python examples/browser_smoke.py [--screenshots]
Requires Chromium (CHROMIUM_PATH, /usr/bin/chromium, or Playwright's installed browser).
"""

import argparse
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory

from playwright.sync_api import sync_playwright

from folk_dance_lab.io import import_json

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--screenshots", action="store_true")
    args = parser.parse_args()
    with sync_playwright() as p, TemporaryDirectory() as temporary:
        executable = os.environ.get("CHROMIUM_PATH")
        if not executable and Path("/usr/bin/chromium").exists():
            executable = "/usr/bin/chromium"
        browser = p.chromium.launch(
            executable_path=executable,
            headless=True,
            args=["--no-sandbox", "--disable-dev-shm-usage"],
        )
        context = browser.new_context(
            viewport={"width": 1512, "height": 1250}, device_scale_factor=1, accept_downloads=True
        )
        page = context.new_page()
        errors = []
        stage = "load"
        page.on(
            "pageerror",
            lambda error: errors.append(
                {
                    "stage": stage,
                    "message": error.message,
                    "stack": error.stack,
                }
            ),
        )
        page.goto("http://127.0.0.1:8501", wait_until="networkidle")
        page.get_by_role("heading", name="The dance floor", exact=True).wait_for()
        iframe = page.frame_locator('iframe[title="st.iframe"]')
        iframe.locator(".plotly-graph-div").wait_for()
        frame = page.locator('iframe[title="st.iframe"]').element_handle().content_frame()
        frame.wait_for_function("document.querySelector('.plotly-graph-div')._fullLayout")
        graph = "document.querySelector('.plotly-graph-div')"
        # The floor must stay still until the user presses Play.
        page.wait_for_timeout(400)
        assert frame.evaluate(f"{graph}.data[6].x[0]") == 0, "Unexpected startup autoplay"
        before = frame.evaluate(f"Array.from({graph}.data[3].customdata)")
        stage = "play"
        iframe.get_by_text("▶ Play", exact=True).click()
        page.wait_for_timeout(700)
        stage = "pause"
        iframe.get_by_text("Ⅱ Pause", exact=True).click()
        after = frame.evaluate(f"Array.from({graph}.data[3].customdata)")
        cursor = frame.evaluate(f"{graph}.data[6].x[0]")
        assert before != after and cursor > 0, (before, after, cursor)
        paused = cursor
        page.wait_for_timeout(400)
        assert frame.evaluate(f"{graph}.data[6].x[0]") == paused, "Pause did not stop playback"
        stage = "reset"
        frame.evaluate(
            f"Plotly.animate({graph}, ['0'], {{mode:'immediate', "
            "frame:{duration:0,redraw:true},transition:{duration:0}})"
        )
        stage = "downloads"
        with page.expect_download() as info:
            page.get_by_role("button", name="↓ Complete run JSON").click()
        download = info.value
        download.save_as(Path(temporary) / "run.json")
        restored = import_json((Path(temporary) / "run.json").read_bytes())
        assert restored.theta.shape[1] == 8
        # Exercise the real NPZ and CSV browser download routes too.
        for label in ("↓ Trajectory CSV", "↓ Complete run NPZ"):
            with page.expect_download() as info:
                page.get_by_role("button", name=label).click()
            assert info.value.failure() is None
        if args.screenshots:
            page.locator('[data-testid="stMain"]').evaluate("el => el.scrollTop = 0")
            page.wait_for_timeout(800)
            page.screenshot(path=str(ROOT / "docs/screenshots/dance-floor.png"), full_page=True)
        labels = [
            "Rhythm and Entrainment",
            "Synchronization Analysis",
            "Network Experiment Studio",
            "Forecasting and Mathematical Background",
        ]
        for label in labels:
            stage = label
            page.get_by_text(label, exact=True).click()
            page.wait_for_timeout(500)
            page.locator('[data-test-script-state="notRunning"]').wait_for()
            assert page.locator('[data-testid="stException"]').count() == 0, label
            if label == "Network Experiment Studio":
                page.get_by_role("button", name="Run reproducible sweep").click()
                page.get_by_role("button", name="↓ Sweep JSON").wait_for(timeout=30000)
            if label == "Forecasting and Mathematical Background":
                page.get_by_role("button", name="Evaluate three forecasters").click()
                page.get_by_role("button", name="↓ Forecast report JSON").wait_for(timeout=30000)
            if args.screenshots and label in ("Rhythm and Entrainment", "Synchronization Analysis"):
                filename = "rhythm.png" if label.startswith("Rhythm") else "analysis.png"
                page.screenshot(path=str(ROOT / "docs/screenshots" / filename), full_page=True)
        stage = "theme"
        # Change theme in an actual browser and capture the light interface.
        page.get_by_text("Dance Floor", exact=True).click()
        page.locator('[data-testid="stSelectbox"]').filter(
            has=page.get_by_text("Appearance", exact=True)
        ).get_by_role("combobox").click()
        page.get_by_role("option", name="Paper", exact=True).click()
        page.wait_for_timeout(500)
        page.locator('[data-test-script-state="notRunning"]').wait_for()
        page.frame_locator('iframe[title="st.iframe"]').locator(".plotly-graph-div").wait_for()
        if args.screenshots:
            page.locator('[data-testid="stMain"]').evaluate("el => el.scrollTop = 0")
            page.screenshot(
                path=str(ROOT / "docs/screenshots/dance-floor-light.png"), full_page=True
            )
        assert not errors, errors
        browser.close()
        print(
            json.dumps(
                {
                    "browser": "Chromium",
                    "pages_checked": 5,
                    "play_pause_and_synchronized_cursor": "passed",
                    "downloads": ["JSON reimport", "CSV", "NPZ"],
                    "sweep": "passed",
                    "forecast": "passed",
                    "page_errors": errors,
                },
                indent=2,
            )
        )


if __name__ == "__main__":
    main()
