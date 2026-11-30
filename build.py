"""Build the academic homepage and the companion GitHub profile from shared data."""

import json
import re
import shutil
from html import escape
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parent
OUTPUT = ROOT / "dist"


def h(value):
    return escape(str(value), quote=True)


def link(url, label):
    if not url or url == "TODO":
        return f'<span class="missing">{h(label)} · TODO</span>'
    if urlsplit(url).scheme != "https":
        raise ValueError(f"Expected a public HTTPS link for {label}")
    return f'<a href="{h(url)}">{h(label)}</a>'


def linked_text(text):
    """Render the inline Markdown links shared with the profile README."""
    parts = []
    start = 0
    for match in re.finditer(r"\[([^\]]+)\]\((https://[^\s)]+)\)", text):
        parts.extend((h(text[start:match.start()]), link(match[2], match[1])))
        start = match.end()
    return "".join(parts) + h(text[start:])


def publication(item, name):
    authors = ", ".join(
        f'<strong>{h(author)}</strong>' if author == name else h(author)
        for author in item["authors"]
    )
    resources = " ".join(link(item[key], label) for key, label in
                         (("paper", "Paper"), ("code", "Code"), ("project", "Project Page")))
    teaser = item.get("teaser")
    if teaser and teaser != "TODO":
        source = (ROOT / teaser).resolve()
        if not source.is_relative_to((ROOT / "assets").resolve()) or not source.is_file():
            raise ValueError(f"Missing or invalid teaser asset: {teaser}")
        visual = (f'<a class="teaser" href="{h(teaser)}" aria-label="View full-size figure for '
                  f'{h(item["title"])}"><img src="{h(teaser)}" alt="{h(item["teaser_alt"])}"></a>')
    else:
        visual = '<div class="missing">Teaser · TODO</div>'
    return f"""<article class="publication">
      <div class="figure-column">{visual}</div>
      <div class="paper-content">
        <p class="meta">{h(item["venue"])} <span> / </span> {h(item["year"])}</p>
        <h3>{h(item["title"])}</h3>
        <p class="authors">{authors}</p>
        <details><summary>Abstract</summary><p>{h(item["summary"])}</p></details>
        <div class="resources">{resources}</div>
      </div></article>"""


def build():
    data = json.loads((ROOT / "content/site.json").read_text(encoding="utf-8-sig"))
    github = data["github"]
    if not github.startswith("https://"):
        github = "https://github.com/" + github.lstrip("@")
    handle = github.rstrip("/").rsplit("/", 1)[-1]
    name = data.get("name") or "TODO"
    portrait = data["portrait"]
    header = handle if name == "TODO" else name
    bio = data["bio"]
    beyond = [paragraph.format(brand=data["brand"], online_nickname=data["online_nickname"],
                               handle=handle, github=github) for paragraph in data["beyond_research"]]
    beyond_html = "".join(f"<p>{linked_text(paragraph)}</p>" for paragraph in beyond)
    biography = "".join(f'<p class="bio">{linked_text(p)}</p>' for p in bio)
    orcid = data["orcid"]
    orcid_id = orcid.rsplit("/", 1)[-1]
    interests = "".join(
        f'<li><h3>{h(topic["name"])}</h3><p>{h(topic["description"])}</p></li>'
        for topic in data["interests"]
    )
    papers = "".join(publication(paper, name) for paper in data["publications"])
    education = "".join(
        f'<li><p class="meta">{h(entry["date"])}</p><h3>{h(entry["program"])}</h3>'
        + (f'<p>{h(entry["department"])}</p>' if entry["department"] else "")
        + '</li>' for entry in data["education"]
    )
    email = data.get("email")
    email_html = (f'<a href="mailto:{h(email)}">{h(email)}</a>'
                  if email and email != "TODO" else '<span class="missing">TODO</span>')
    nav = (("about", "About Me"), ("research", "Research Interests"), ("publications", "Publications"),
           ("education", "Education"), ("contact", "Contact"), ("beyond", "Beyond Research"))
    nav_html = "".join(f'<a href="#{section}">{label}</a>' for section, label in nav)
    page = f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="description" content="{h(header)} · {h(data['role'])} at the {h(data['university'])}.">
  <title>{h(header)} · Academic Homepage</title>
  <link rel="stylesheet" href="assets/styles.css">
  <script src="assets/theme.js" defer></script>
</head>
<body id="top">
  <a class="skip" href="#main">Skip to content</a>
  <header><div class="bar wrap"><a class="brand" href="#top">{h(data["brand"])}</a>
    <nav aria-label="Sections">{nav_html}</nav>
    <button id="theme" hidden type="button" aria-label="Dark mode" aria-pressed="false">Dark mode</button>
  </div></header>
  <main id="main" class="wrap">
    <div class="intro">
      <section id="about" aria-labelledby="about-label">
        <h2 class="label" id="about-label">About Me</h2>
        <h1>{h(name) if name != "TODO" else h(handle)}</h1>
        <p class="chinese-name" lang="zh-CN">{h(data["chinese_name"])}</p>
        {'<p class="missing">Name · TODO</p>' if name == "TODO" else ''}
        {biography}
      </section>
      <img class="portrait" src="{h(portrait['src'])}" alt="{h(portrait['alt'])}"
           width="{h(portrait['width'])}" height="{h(portrait['height'])}" fetchpriority="high">
    </div>
      <section id="research" aria-labelledby="interests-label">
        <h2 class="label" id="interests-label">Research Interests</h2>
        <ul class="interests">{interests}</ul>
      </section>
    <section id="publications" class="publications"><h2>Publications</h2>{papers}</section>
    <div class="closing">
      <section id="education"><h2>Education</h2><p>{h(data["university"])}</p>
        <ul class="education-list">{education}</ul></section>
      <section id="contact"><h2>Contact</h2><dl><dt>Email</dt><dd>{email_html}</dd>
        <dt>GitHub</dt><dd>{link(github, "@"+handle)}</dd>
        <dt>ORCID</dt><dd>{link(orcid, orcid_id)}</dd></dl></section>
    </div>
    <section id="beyond"><h2>Beyond Research</h2>{beyond_html}</section>
  </main>
</body></html>
"""
    OUTPUT.mkdir(exist_ok=True)
    shutil.copytree(ROOT / "assets", OUTPUT / "assets", dirs_exist_ok=True)
    (OUTPUT / "index.html").write_text(page, encoding="utf-8")
    (OUTPUT / ".nojekyll").touch()
    lines = [f"# {header}", "", f'[Academic homepage]({data["homepage"]}) · [ORCID]({orcid})', "", "\n\n".join(bio), "",
             "## Research interests", ""]
    if name == "TODO":
        lines[2:2] = ["Name · TODO", ""]
    lines.extend(f'- {topic["name"]}' for topic in data["interests"])
    lines.extend(["", "## Publications", ""])
    for item in data["publications"]:
        lines.extend([f'### {item["title"]}', "", ", ".join(item["authors"]),
                      "", f'{item["venue"]} · {item["year"]}', "", item["summary"], ""])
        links = [f'[{label}]({item[key]})' if item[key] and item[key] != "TODO" else f'{label} · TODO'
                 for key, label in (("paper", "Paper"), ("code", "Code"), ("project", "Project Page"))]
        lines.extend([" · ".join(links), ""])
    lines.extend(["## Contact", "", f'- [GitHub]({github})',
                  f'- Email: {email or "TODO"}', "", "## Beyond Research", "", "\n\n".join(beyond), ""])
    (ROOT / "PROFILE-README.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    build()
