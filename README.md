# zenastangbi.github.io

An English academic homepage for GitHub Pages. The build uses Python 3.9+ and its standard library. All site assets are served locally.

## Update content

Edit [content/site.json](content/site.json) to update the biography, research interests, education, contact information, and publications. Education dates may describe enrollment only. Each publication has an ordered author list, a short abstract, venue, year, paper URL, code URL, project-page URL and an optional local teaser with descriptive alt text. Use `null` for a missing resource to display TODO. Store only public material in this repository.

## Preview and verify

```sh
python build.py
python scripts/check.py --external
python -m http.server 8000 --directory dist
```

Open `http://localhost:8000`. For the same responsive tests as CI, install `playwright==1.56.0` in a virtual environment, run `python -m playwright install chromium`, then `python scripts/layout.py`.

## Deploy and maintain the profile

Select **Settings → Pages → Build and deployment → Source → GitHub Actions** once. Pull requests run the build, link checks and browser tests. Merging into `main` publishes the verified `dist/` artifact. A manual run on `main` can retry a failed deployment.

The build also refreshes [PROFILE-README.md](PROFILE-README.md). Commit it with content changes. To display it on the GitHub profile, copy it to `README.md` in the public `zenastangbi/zenastangbi` repository.

## Sekai sources

The author order and preprint metadata follow the [arXiv record](https://arxiv.org/abs/2611.06685). The figure is an unmodified copy of the [public repository overview](https://github.com/zenastangbi/Sekai/blob/50c17042e149ac6c13c0cb25b21323f360980a64/assets/overview.png), © 2026 The Sekai Authors. Its [Apache 2.0 license](assets/Sekai-LICENSE.txt) accompanies the image.
