#!/usr/bin/env python3
"""Build the static site from site/ and published/*.yaml.

The home page lists the articles; each article gets its own page
(articles/<id>/) with the abstract, links to read it, and the evidence behind
it: the code at the exact commit, the CI run that reproduced it, the
submission with its bot checks and reviews, and the DOI.

    python3 tools/build_site.py --version v0.9 --out _site
"""
import argparse, glob, html, os, re, shutil
import yaml

import status as status_mod

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
e = html.escape


def articles(demo=False):
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, "published", "demo" if demo else "", "*.yaml"))):
        with open(p) as f:
            a = yaml.safe_load(f) or {}
        a.setdefault("id", os.path.splitext(os.path.basename(p))[0])
        out.append(a)
    return sorted(out, key=lambda a: str(a.get("date", "")), reverse=True)


def slug(a):
    return re.sub(r"[^a-z0-9-]+", "-", str(a["id"]).lower()).strip("-")


TYPE_NAMES = {"retro": "retro", "then-and-now": "then and now"}


def badge(a):
    """The "still runs?" line for an article, from its live status (if any)."""
    st = a.get("status") or {}
    if not st or st.get("state") == "unknown":
        return '<span class="st">%s</span>' % e(st.get("line", "reruns monthly")) if a.get("workflow") else ""
    cls = "st-runs" if st.get("state") == "runs" else "st-broke"
    return '<span class="st %s">%s</span>' % (cls, link(st.get("run_url", ""), st.get("line", "")))


def li(a):
    tag = '<span class="demo">DEMO</span>' if a.get("demo") else ""
    kind = TYPE_NAMES.get(str(a.get("type", "")))
    kind = '<span class="kind">%s</span>' % e(kind) if kind else ""
    extra = " · not a real paper" if a.get("demo") else ""
    b = badge(a)
    return ('<li>%s%s<a href="articles/%s/">%s</a><br><span class="meta">%s · %s · reviewed under rules %s%s</span>%s</li>'
            % (tag, kind, slug(a), e(str(a.get("title", "untitled"))), e(", ".join(a.get("authors", []))),
               e(str(a.get("date", ""))), e(str(a.get("rules", ""))), extra, ("<br>" + b) if b else ""))


def link(url, text):
    return '<a href="%s">%s</a>' % (e(url), e(text)) if url else e(text)


def article_page(a, version, template):
    o = a.get("original") or {}
    orig = e(str(o.get("citation", "")))
    if o.get("doi"):
        orig += " " + link("https://doi.org/" + str(o["doi"]), "doi:" + str(o["doi"]))
    reads = []
    if a.get("pdf_url"):
        reads.append('<a class="read" href="%s">Read the PDF</a>' % e(a["pdf_url"]))
    if a.get("article_url"):
        reads.append('<a class="read" href="%s">Read the article source</a>' % e(a["article_url"]))
    repo, sha = a.get("repo", ""), str(a.get("sha", ""))
    rows = [
        ("Still runs?", badge(a) or "-"),
        ("Type", e(TYPE_NAMES.get(str(a.get("type", "")), "reproduction"))),
        ("Code", link("https://github.com/%s/tree/%s" % (repo, sha), "%s @ %s" % (repo, sha[:12])) if repo else "-"),
        ("Reproduce run", link(a.get("run_url", ""), "the CI run that reran it at this commit") if a.get("run_url") else "-"),
        ("Submission", link(a.get("issue_url", ""), "the issue: bot checks, AI review, sign-off") if a.get("issue_url") else "-"),
        ("Signed off by", e(str(a.get("signed_off_by", ""))) or ("nobody (demo)" if a.get("demo") else "-")),
        ("Archived", link("https://archive.softwareheritage.org/" + str(a["swhid"]), str(a["swhid"]).split(";")[0]) if a.get("swhid") else "-"),
        ("DOI", link("https://doi.org/" + str(a["doi"]), str(a["doi"])) if a.get("doi") else ("none: demo papers are never published" if a.get("demo") else "-")),
    ]
    ev = "\n".join("      <tr><td>%s</td><td>%s</td></tr>" % (k, v) for k, v in rows)
    banner = ('<div class="banner"><b>DEMO.</b> A fake paper used to develop the journal. '
              'Not real research; never published.</div>') if a.get("demo") else ""
    abstract = str(a.get("abstract", "")).strip()
    rep = {"{{TITLE}}": e(str(a.get("title", "untitled"))), "{{AUTHORS}}": e(", ".join(a.get("authors", []))),
           "{{DATE}}": e(str(a.get("date", ""))), "{{RULES}}": e(str(a.get("rules", ""))),
           "{{ORIGINAL}}": orig or "-", "{{ABSTRACT}}": e(abstract) or "-",
           "{{ABSTRACT_SHORT}}": e(abstract[:200]), "{{READ_LINKS}}": " ".join(reads) or "-",
           "{{EVIDENCE}}": ev, "{{DEMO_BANNER}}": banner, "{{VERSION}}": e(version)}
    page = template
    for k, v in rep.items():
        page = page.replace(k, v)
    return page


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--version", required=True)
    ap.add_argument("--out", default="_site")
    ap.add_argument("--live-status", action="store_true",
                    help="ask GitHub for each article's latest scheduled rerun (the monthly rebuild does this)")
    a = ap.parse_args()
    shutil.rmtree(a.out, ignore_errors=True)
    shutil.copytree(os.path.join(ROOT, "site"), a.out, ignore=shutil.ignore_patterns("article.html"))
    if a.version.startswith("preview-"):  # preview-<sha>: keep it short
        a.version = a.version[:len("preview-") + 7]
    arts = articles()
    if "-dev" in a.version or "-rc" in a.version or a.version.startswith("preview-"):
        arts += articles(demo=True)  # development builds also list the test publications
    if a.live_status:
        for art in arts:
            if art.get("repo") and art.get("workflow"):
                art["status"] = status_mod.status(art["repo"], art["workflow"])
    with open(os.path.join(ROOT, "site", "article.html")) as f:
        template = f.read()
    for art in arts:
        d = os.path.join(a.out, "articles", slug(art))
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "index.html"), "w") as f:
            f.write(article_page(art, a.version, template))
    lst = "\n".join(li(x) for x in arts) if arts else '<li class="meta">Nothing published yet.</li>'
    p = os.path.join(a.out, "index.html")
    with open(p) as f:
        page = f.read()
    page = page.replace("{{ARTICLES}}", lst).replace("{{VERSION}}", e(a.version))
    with open(p, "w") as f:
        f.write(page)
    print("built %s (%d articles, %s)" % (a.out, len(arts), a.version))


if __name__ == "__main__":
    main()
