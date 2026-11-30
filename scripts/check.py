"""Validate links and assets in the generated Pages site. Uses only Python's stdlib."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from functools import cache
from html.parser import HTMLParser
from pathlib import Path
import re
from urllib.parse import unquote, urljoin, urlsplit
from urllib.request import Request, urlopen


ROOT = Path(__file__).resolve().parents[1] / "dist"
BASE = "https://site.invalid/"


class Document(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = Counter()
        self.refs = []

    def handle_starttag(self, tag, attrs):
        values = dict(attrs)
        if values.get("id"):
            self.ids[values["id"]] += 1
        for key in ("href", "src", "poster"):
            if key in values:
                self.refs.append(values[key] or "")


@cache
def document(path):
    page = Document()
    page.feed(path.read_text(encoding="utf-8"))
    page.close()
    return page


def check_external(url):
    request = Request(url, headers={"User-Agent": "Mozilla/5.0 (academic site link check)"})
    try:
        with urlopen(request, timeout=25) as response:
            print(f"{response.status}  {url}", flush=True)
            return None
    except OSError as error:
        return f"{url}: {error}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--external", action="store_true", help="Also request external HTTP(S) links")
    args = parser.parse_args()
    if not (ROOT / "index.html").is_file():
        raise SystemExit("Missing dist/index.html. Run python build.py first.")
    errors = []
    external = set()
    internal = 0
    for path in sorted(ROOT.rglob("*")):
        if path.suffix == ".html":
            page = document(path)
            errors.extend(f"{path.name}: duplicate id {key}" for key, n in page.ids.items() if n > 1)
            refs = page.refs
        elif path.suffix == ".css":
            refs = re.findall(r"""url\(\s*["']?([^"')]+)["']?\s*\)""", path.read_text(encoding="utf-8"))
        else:
            continue
        for ref in refs:
            scheme = urlsplit(ref).scheme
            if scheme in {"mailto", "tel", "data"}:
                continue
            if scheme in {"http", "https"} or ref.startswith("//"):
                external.add(urljoin(BASE, ref))
                continue
            label = f"{path.relative_to(ROOT)}: {ref!r}"
            if not ref or scheme or ref.startswith("/"):
                errors.append(f"{label} must be a portable, nonempty local reference")
                continue
            url = urlsplit(urljoin(BASE + path.relative_to(ROOT).as_posix(), ref))
            target = ROOT / unquote(url.path).lstrip("/")
            if target.is_dir():
                target /= "index.html"
            if not target.is_file():
                errors.append(f"{label} target missing")
            elif url.fragment and target.suffix == ".html" and unquote(url.fragment) not in document(target).ids:
                errors.append(f"{label} fragment missing")
            internal += 1
    if args.external:
        with ThreadPoolExecutor(max_workers=4) as pool:
            errors.extend(error for error in pool.map(check_external, sorted(external)) if error)
    if errors:
        raise SystemExit("\n".join(errors))
    status = "checked" if args.external else "discovered"
    print(f"Passed: {internal} local references checked, {len(external)} external URLs {status}.")


if __name__ == "__main__":
    main()
