"""Check the generated site in Chromium at mobile, tablet and desktop sizes."""

import argparse
from contextlib import contextmanager
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread

from playwright.sync_api import expect, sync_playwright


DIST = Path(__file__).resolve().parents[1] / "dist"


class QuietHandler(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@contextmanager
def preview():
    if not (DIST / "index.html").exists():
        raise SystemExit("Missing dist/index.html. Run python build.py first.")
    with ThreadingHTTPServer(("127.0.0.1", 0), partial(QuietHandler, directory=str(DIST))) as server:
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            yield f"http://127.0.0.1:{server.server_port}/"
        finally:
            server.shutdown()
            thread.join()


def test_viewport(browser, url, width, height, scheme, screenshots):
    context = browser.new_context(viewport={"width": width, "height": height}, color_scheme=scheme)
    try:
        page = context.new_page()
        failures = []
        page.on("pageerror", lambda error: failures.append(str(error)))
        page.on("requestfailed", lambda request: failures.append(request.url))
        page.on("response", lambda response: failures.append(f"{response.status} {response.url}")
                if response.status >= 400 else None)
        page.goto(url, wait_until="networkidle")
        expect(page.locator("html")).to_have_attribute("data-theme", scheme)
        for target in ("about", "research", "publications", "education", "contact"):
            link = page.locator(f'nav a[href="#{target}"]')
            link.click()
            expect(page).to_have_url(url + "#" + target)
            expect(page.locator("#" + target)).to_be_visible()
        for image in page.locator(".teaser img").all():
            image.scroll_into_view_if_needed()
            expect(image).to_have_js_property("complete", True)
            assert image.evaluate("img => img.naturalWidth > 0"), "Unreadable publication teaser"
        for details in page.locator(".publication details").all():
            details.locator("summary").click()
            expect(details).to_have_js_property("open", True)
        assert page.evaluate("document.documentElement.scrollWidth <= innerWidth"), f"Overflow at {width}px"
        page.evaluate("window.scrollTo({top: 0, behavior: 'instant'})")
        if screenshots:
            page.screenshot(path=screenshots / f"{width}-{scheme}.png", full_page=True)
        before = page.locator("body").evaluate("el => getComputedStyle(el).color")
        alternate = "light" if scheme == "dark" else "dark"
        page.locator("#theme").click()
        expect(page.locator("html")).to_have_attribute("data-theme", alternate)
        page.reload(wait_until="networkidle")
        expect(page.locator("html")).to_have_attribute("data-theme", alternate)
        after = page.locator("body").evaluate("el => getComputedStyle(el).color")
        assert before != after, "Theme switch did not change foreground color"
        assert not failures, "\n".join(failures)
        print(f"Passed {width}x{height}, {scheme} system theme, navigation, disclosure and override persistence")
    finally:
        context.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--executable", help="Use an installed Chromium/Edge executable")
    parser.add_argument("--screenshots", type=Path, help="Optional directory for full-page screenshots")
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots.mkdir(exist_ok=True, parents=True)
    with preview() as url, sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path=args.executable)
        try:
            for width, height in ((320, 688), (390, 844), (768, 1024), (1440, 900)):
                for scheme in ("light", "dark"):
                    test_viewport(browser, url, width, height, scheme, args.screenshots)
        finally:
            browser.close()


if __name__ == "__main__":
    main()
