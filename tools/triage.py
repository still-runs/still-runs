#!/usr/bin/env python3
"""still-runs triage: the first automated look at a submission issue.

Checks the form, the repository at the submitted commit, the still-runs.yml
manifest, the original paper's DOI, the licence and the bibliography DOIs.
Sorts the submission into a lane and writes a numbered fix list. It never
rejects; a human decides.

    python3 tools/triage.py --issue-file tests/fixtures/good-issue.md
    python3 tools/triage.py --repo still-runs/still-runs --issue 12 [--json out.json]
"""
import argparse, json, re, sys
import yaml

import srlib

LANES = {"ready": "Ready for the gate", "fix": "Needs author fixes", "attention": "Editor attention"}


def triage(body, author=None, local_manifest=None):
    r = {"checks": [], "fixes": [], "flags": [], "form": srlib.parse_form(body)}
    f = r["form"]

    def add(kind, name, detail):
        r["checks"].append([kind, name, detail])
        if kind == "fix":
            r["fixes"].append(detail)
        elif kind == "flag":
            r["flags"].append(detail)

    # 1. form
    missing = [srlib.FORM[k] for k in ("repo", "sha", "original", "authors", "ai") if not f[k]]
    if missing:
        add("fix", "form", "Fill in: " + ", ".join(missing) + ".")
    else:
        add("pass", "form", "Required fields filled in.")
    repo = srlib.repo_of(f["repo"])
    sha = f["sha"].strip().lower()
    if f["repo"] and not repo:
        add("fix", "repository", "Repository URL must look like https://github.com/owner/repo.")
    if f["sha"] and not re.fullmatch(r"[0-9a-f]{40}", sha):
        add("fix", "commit", "Commit SHA must be the full 40-character SHA.")
        sha = ""
    if f["ai"] and f["ai"].lower() != "none" and not f["disclosure"]:
        add("fix", "AI disclosure", "AI assistance is declared; say in a few sentences how it was used.")
    authors = srlib.logins(f["authors"])
    if author and authors and author.lower() not in authors:
        add("info", "authors", "The issue was opened by someone not on the author list (%s)." % author)
    r["authors"] = authors

    manifest = None
    if repo and sha:
        # 2. repository and commit
        s, rp = srlib.gh("repos/" + repo)
        if s != 200:
            add("flag", "repository", "%s is not reachable (HTTP %s); it must be public." % (repo, s))
            return finish(r)
        if rp.get("private"):
            add("fix", "repository", "The repository must be public.")
        s, c = srlib.gh("repos/%s/commits/%s" % (repo, sha))
        if s != 200:
            add("fix", "commit", "Commit %s is not in %s." % (sha[:12], repo))
            return finish(r)
        add("pass", "commit", "%s@%s exists." % (repo, sha[:12]))
        lic = (rp.get("license") or {}).get("spdx_id")
        if not lic or lic == "NOASSERTION":
            add("fix", "licence", "Add a licence file to %s (none detected)." % repo)
        else:
            add("pass", "licence", lic)

        # 3. manifest
        mpath = f["manifest"].strip() or "still-runs.yml"
        if local_manifest:  # tests: a local file stands in for the repo's manifest
            mpath, s, b = local_manifest, 200, open(local_manifest, "rb").read()
        else:
            s, b = srlib.raw(repo, sha, mpath)
        if s != 200:
            add("fix", "manifest", "No %s at this commit; see docs/manifest.md." % mpath)
        else:
            try:
                manifest = yaml.safe_load(b.decode("utf-8", "replace"))
                probs = srlib.validate_manifest(manifest)
            except yaml.YAMLError as e:
                probs = ["%s does not parse as YAML (%s)" % (mpath, str(e).splitlines()[0][:80])]
                manifest = None
            if probs:
                add("fix", "manifest", "; ".join(probs) + ".")
            else:
                add("pass", "manifest", "%s is valid." % mpath)
        if isinstance(manifest, dict):
            kind = str(manifest.get("type", "reproduction")).lower()
            add("info", "type", {"retro": "Retro: a reproduction first written up elsewhere (%s)." % (manifest.get("previously") or {}).get("year", "?"),
                                 "then-and-now": "Then and now: an old code against its modern edition."}.get(kind, "Reproduction."))
            # Software Heritage: the code must be findable even if the repo goes away
            sw = str((manifest.get("archive") or {}).get("swhid", "")).strip() if isinstance(manifest.get("archive"), dict) else ""
            if not sw:
                add("info", "archive", "No Software Heritage ID yet (`archive.swhid`); one is required before publication.")
            else:
                ok = srlib.swhid_resolves(sw)
                if ok:
                    add("pass", "archive", "%s is in the Software Heritage archive." % sw.split(";")[0])
                elif ok is False:
                    add("info", "archive", "%s is not archived yet: ask Software Heritage to save %s "
                        "(https://archive.softwareheritage.org/save/) before publication." % (sw.split(";")[0], f["repo"].strip()))
                else:
                    add("info", "archive", "Could not check %s (network)." % sw.split(";")[0])
            s, tree = srlib.gh("repos/%s/git/trees/%s?recursive=1" % (repo, sha))
            paths = {t["path"] for t in (tree or {}).get("tree", [])}
            gone = [p for p in srlib.manifest_paths(manifest) if p.rstrip("/") not in paths]
            if gone:
                add("fix", "files", "Paths named in the manifest are missing at this commit: " + ", ".join(gone) + ".")
            elif paths:
                add("pass", "files", "Every path in the manifest exists.")
            # 4. bibliography
            src = str((manifest.get("article") or {}).get("source", "")).rstrip("/")
            bibs = sorted(p for p in paths if p.endswith(".bib") and (not src or p.startswith(src + "/") or p == src))[:3]
            dois = []
            for p in bibs:
                s, b = srlib.raw(repo, sha, p)
                if s == 200:
                    dois += srlib.bib_dois(b.decode("utf-8", "replace"))
            dois = sorted(set(dois))[:80]
            if not bibs:
                add("info", "citations", "No .bib file in the article source.")
            elif dois:
                res = srlib.check_dois(dois)
                bad = [d for d, ok in res.items() if ok is False]
                if bad:
                    kind = "flag" if len(bad) >= 3 or len(bad) / len(dois) >= 0.25 else "fix"
                    add(kind, "citations", "%d of %d bibliography DOIs do not resolve: %s." % (len(bad), len(dois), ", ".join(bad[:5])))
                else:
                    add("pass", "citations", "All %d bibliography DOIs resolve." % len(dois))

    # 5. original paper
    o = (manifest or {}).get("original") if isinstance(manifest, dict) else None
    doi = srlib.find_doi(f["original"]) or (srlib.find_doi(str(o.get("doi", ""))) if isinstance(o, dict) else None)
    if doi:
        ok, title = srlib.doi_resolves(doi)
        if ok is False:
            add("flag", "original", "The original paper's DOI %s does not resolve." % doi)
        elif ok:
            add("pass", "original", "%s resolves%s." % (doi, (": " + title[:80]) if title else ""))
        else:
            add("info", "original", "Could not check %s (network)." % doi)
    elif f["original"]:
        add("info", "original", "No DOI for the original paper; a link is fine when it has none.")
    return finish(r)


def finish(r):
    r["lane"] = "attention" if r["flags"] else ("fix" if r["fixes"] else "ready")
    return r


def markdown(r, title=""):
    sym = {"pass": "✅", "fix": "🛠️", "flag": "⚠️", "info": "ℹ️"}
    out = ["### still-runs triage%s" % (": " + title if title else ""), "", "**Lane:** " + LANES[r["lane"]], ""]
    out += ["- %s **%s** %s" % (sym[k], n, d) for k, n, d in r["checks"]]
    if r["fixes"]:
        out += ["", "**For the authors:**"] + ["%d. %s" % (i + 1, x) for i, x in enumerate(r["fixes"])]
    out += ["", "_Automated and deterministic. Passing means nothing obvious is missing; it is not a verdict._"]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--issue", type=int, help="issue number in --repo")
    g.add_argument("--issue-file", help="a file holding an issue body (for tests)")
    ap.add_argument("--repo", default="still-runs/still-runs")
    ap.add_argument("--manifest-file", help="use this local still-runs.yml instead of the repo's (tests)")
    ap.add_argument("--json", help="also write the result as JSON here")
    a = ap.parse_args()
    if a.issue_file:
        body, author, title = open(a.issue_file).read(), None, a.issue_file
    else:
        s, i = srlib.gh("repos/%s/issues/%d" % (a.repo, a.issue))
        if s != 200:
            sys.exit("issue %d: HTTP %s" % (a.issue, s))
        body, author, title = i.get("body") or "", i["user"]["login"], i["title"]
    r = triage(body, author, a.manifest_file)
    if a.json:
        with open(a.json, "w") as fh:
            json.dump(r, fh, indent=1, ensure_ascii=False)
    print(markdown(r, title))


if __name__ == "__main__":
    main()
