#!/usr/bin/env python3
"""Run triage, then (if ready) the gate, for one issue; post or update a single
bot comment and set the lifecycle labels. Used by .github/workflows/checks.yml.

    python3 tools/checks.py --repo still-runs/still-runs --issue 12 [--dry-run]

With --dry-run (or without a token that can write) it only prints.
"""
import argparse, json, os, sys, urllib.request

import srlib, triage, gate as gatemod
import yaml

MARK = "<!-- still-runs-checks -->"
STAGE_LABELS = ["triage", "needs-fix", "attention", "gate", "ai-review"]


def api(method, path, data=None):
    req = urllib.request.Request("https://api.github.com/" + path, method=method,
                                 data=json.dumps(data).encode() if data is not None else None,
                                 headers={"Authorization": "Bearer " + (srlib.TOKEN or ""),
                                          "Accept": "application/vnd.github+json", "User-Agent": srlib.UA})
    with urllib.request.urlopen(req, timeout=20) as r:
        b = r.read()
        return json.loads(b) if b else None


def run(repo, number):
    s, issue = srlib.gh("repos/%s/issues/%d" % (repo, number))
    if s != 200:
        sys.exit("issue %d: HTTP %s" % (number, s))
    t = triage.triage(issue.get("body") or "", issue["user"]["login"])
    parts = [triage.markdown(t)]
    stage = {"ready": "gate", "fix": "needs-fix", "attention": "attention"}[t["lane"]]
    if t["lane"] == "ready":
        f = t["form"]
        rp, sha = srlib.repo_of(f["repo"]), f["sha"].strip().lower()
        s, b = srlib.raw(rp, sha, f["manifest"].strip() or "still-runs.yml")
        g = gatemod.gate(rp, sha, yaml.safe_load(b))
        parts.append(gatemod.markdown(g))
        stage = {"pass": "ai-review", "fix": "needs-fix", "pending": "gate"}[g["result"]]
    info = {"stage": stage, "repo": "", "sha": "", "manifest": "", "original": ""}
    if t["lane"] == "ready":
        info.update(repo=rp, sha=sha, manifest=f["manifest"].strip() or "still-runs.yml", original=f["original"])
    run.info = info
    return issue, stage, MARK + "\n" + "\n---\n\n".join(parts)


def post(repo, issue, stage, body):
    n = issue["number"]
    mine = [c for c in api("GET", "repos/%s/issues/%d/comments?per_page=100" % (repo, n)) if MARK in (c.get("body") or "")]
    if mine:
        api("PATCH", "repos/%s/issues/comments/%d" % (repo, mine[0]["id"]), {"body": body})
    else:
        api("POST", "repos/%s/issues/%d/comments" % (repo, n), {"body": body})
    labels = [l["name"] for l in issue.get("labels", []) if l["name"] not in STAGE_LABELS] + [stage]
    api("PUT", "repos/%s/issues/%d/labels" % (repo, n), {"labels": labels})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--issue", type=int, required=True)
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    issue, stage, body = run(a.repo, a.issue)
    print(body)
    print("\nstage label:", stage)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a") as f:
            f.write(body + "\n\n**Stage:** `%s`\n" % stage)
    if not a.dry_run:
        post(a.repo, issue, stage, body)
    if os.environ.get("GITHUB_OUTPUT"):  # hand the submission to the review job
        with open(os.environ["GITHUB_OUTPUT"], "a") as f:
            for k, v in run.info.items():
                f.write("%s<<EOF_SR\n%s\nEOF_SR\n" % (k, v))


if __name__ == "__main__":
    main()
