#!/usr/bin/env python3
"""Build the static site: site/index.html with the article list from published/*.yaml.

    python3 tools/build_site.py --version v0.9 --out _site
"""
import argparse, glob, html, os, shutil
import yaml

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def articles(demo=False):
    out = []
    pat = os.path.join(ROOT, "published", "demo" if demo else "", "*.yaml")
    for p in sorted(glob.glob(pat)):
        with open(p) as f:
            a = yaml.safe_load(f) or {}
        out.append(a)
    return sorted(out, key=lambda a: str(a.get("date", "")), reverse=True)


def li(a):
    e = html.escape
    if a.get("demo"):  # test entries: no DOI, link to the demo issue
        href, tag, extra = str(a.get("url", "")), '<span class="demo">DEMO</span>', " · not a real paper"
    else:
        href, tag, extra = "https://doi.org/" + str(a.get("doi", "")), "", ""
    return ('<li>%s<a href="%s">%s</a><br><span class="meta">%s · %s · reviewed under rules %s%s</span></li>'
            % (tag, e(href), e(str(a.get("title", "untitled"))), e(", ".join(a.get("authors", []))),
               e(str(a.get("date", ""))), e(str(a.get("rules", ""))), extra))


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
    if "-dev" in a.version or "-rc" in a.version or a.version.startswith("preview-"):
        arts += articles(demo=True)  # development builds also list the test publications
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
