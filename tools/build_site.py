#!/usr/bin/env python3
"""Build the static site: site/index.html with the article list from published/*.yaml.

    python3 tools/build_site.py --version v0.9 --out _site
"""
import argparse, glob, html, os, shutil
import yaml

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def articles():
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "published", "*.yaml"))):
        with open(p) as f:
            a = yaml.safe_load(f) or {}
        out.append(a)
    return sorted(out, key=lambda a: str(a.get("date", "")), reverse=True)


def li(a):
    e = html.escape
    doi = str(a.get("doi", ""))
    return ('<li><a href="https://doi.org/%s">%s</a><br><span class="meta">%s · %s · reviewed under rules %s</span></li>'
            % (e(doi), e(str(a.get("title", "untitled"))), e(", ".join(a.get("authors", []))),
               e(str(a.get("date", ""))), e(str(a.get("rules", "")))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--out", default="_site")
    a = ap.parse_args()
    shutil.rmtree(a.out, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "site"), a.out)
    if a.version.startswith("preview-"):  # preview-<sha>: keep it short
        a.version = a.version[:len("preview-") + 7]
    arts = articles()
    lst = "\n".join(li(x) for x in arts) if arts else '<li class="meta">Nothing published yet.</li>'
    p = os.path.join(a.out, "index.html")
    with open(p) as f:
        page = f.read()
    page = page.replace("{{ARTICLES}}", lst).replace("{{VERSION}}", html.escape(a.version))
    with open(p, "w") as f:
        f.write(page)
    print("built %s (%d articles, %s)" % (a.out, len(arts), a.version))


if __name__ == "__main__":
    main()
