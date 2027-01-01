#!/usr/bin/env python3
"""still-runs gate: did the submitter's own CI rerun the reproduction at the
submitted commit, and did it pass?

The journal never runs submitted code. The gate only reads: the workflow named
in still-runs.yml, its run for the exact commit, the run's artifacts, and
whether the images it uses are pinned. Run it after triage says "ready".

    python3 tools/gate.py --repo martykube/tisean-archive --sha 49737b8f... --manifest still-runs.yml
    python3 tools/gate.py --repo ... --sha ... --manifest-file examples/tisean-archive/still-runs.yml
"""
import argparse, json, sys
import yaml

import srlib


def gate(repo, sha, manifest):
    r = {"checks": [], "fixes": [], "repo": repo, "sha": sha}

    def add(kind, name, detail):
        r["checks"].append([kind, name, detail])
        if kind == "fix":
            r["fixes"].append(detail)

    rep = manifest.get("reproduce") or {}
    wf = str(rep.get("workflow", ""))
    job = rep.get("job")

    # 1. the reproduce workflow file and what it pulls
    s, b = srlib.raw(repo, sha, wf)
    if s != 200:
        add("fix", "workflow", "%s is not in the repository at this commit." % wf)
        return finish(r)
    text = b.decode("utf-8", "replace")
    imgs = srlib.unpinned_images(text)
    if imgs:
        add("fix", "pinned images", "Pin these images by @sha256 digest: " + ", ".join(imgs[:6]) + ".")
    else:
        add("pass", "pinned images", "No unpinned images pulled by the workflow.")
    crons = srlib.workflow_schedules(text)
    if manifest.get("living"):
        if crons:
            add("pass", "living", "Reruns on a schedule (%s), so the article can show whether it still runs." % ", ".join(crons[:3]))
        else:
            add("fix", "living", "`living.schedule` is declared but %s has no `schedule:` trigger." % wf)
    else:
        add("info", "living", "No scheduled rerun. Add a `schedule:` trigger and `living:` to the manifest, "
            "so the article can keep showing whether the code still runs.")
    acts = srlib.uses_unpinned_actions(text)
    if acts:
        add("info", "actions", "Third-party actions not pinned to a commit SHA: " + ", ".join(acts[:6]) + ".")
    s, tree = srlib.gh("repos/%s/git/trees/%s?recursive=1" % (repo, sha))
    dockerfiles = [t["path"] for t in (tree or {}).get("tree", []) if t["path"].split("/")[-1].startswith("Dockerfile")][:20]
    loose = []
    for p in dockerfiles:
        s, b = srlib.raw(repo, sha, p)
        if s == 200:
            loose += ["%s (%s)" % (i, p) for i in srlib.unpinned_from(b.decode("utf-8", "replace"))]
    if loose:
        add("info", "Dockerfiles", "Base images not pinned by digest: " + "; ".join(loose[:5]) + ".")
    elif dockerfiles:
        add("pass", "Dockerfiles", "%d Dockerfile(s), base images pinned." % len(dockerfiles))

    # 2. the run for this exact commit
    s, runs = srlib.gh("repos/%s/actions/runs?head_sha=%s&per_page=50" % (repo, sha))
    mine = [w for w in (runs or {}).get("workflow_runs", []) if w.get("path") == wf]
    if not mine:
        add("fix", "run", "No run of %s for commit %s. Push the commit or re-run the workflow." % (wf, sha[:12]))
        return finish(r)
    done = [w for w in mine if w.get("status") == "completed"]
    if not done:
        add("info", "run", "The run for this commit is still going: %s" % mine[0]["html_url"])
        r["pending"] = True
        return finish(r)
    run = sorted(done, key=lambda w: w.get("run_started_at") or "")[-1]
    r["run"] = run["html_url"]
    if job:
        s, jobs = srlib.gh("repos/%s/actions/runs/%d/jobs?per_page=100" % (repo, run["id"]))
        name = srlib.job_name(text, job)
        js = [j for j in (jobs or {}).get("jobs", []) if (j.get("name") or "") == name or (j.get("name") or "").startswith(name + " (")]
        if not js:
            add("fix", "run", "Job `%s` not found in %s." % (job, run["html_url"]))
        elif js[0].get("conclusion") != "success":
            add("fix", "run", "Job `%s` concluded `%s`: %s" % (job, js[0].get("conclusion"), js[0].get("html_url")))
        else:
            add("pass", "run", "Job `%s` passed at this commit: %s" % (job, js[0].get("html_url")))
    elif run.get("conclusion") != "success":
        add("fix", "run", "The reproduce run concluded `%s`: %s" % (run.get("conclusion"), run["html_url"]))
    else:
        add("pass", "run", "The reproduce run passed at this commit: %s" % run["html_url"])

    # 3. outputs kept as artifacts (so a reviewer can look without rerunning)
    s, arts = srlib.gh("repos/%s/actions/runs/%d/artifacts" % (repo, run["id"]))
    n = (arts or {}).get("total_count", 0)
    if n:
        add("pass", "artifacts", "%d artifact(s) uploaded by the run." % n)
    else:
        add("info", "artifacts", "The run uploaded no artifacts; uploading the log and figures lets reviewers see them.")

    # 4. expected results
    s, b = srlib.raw(repo, sha, str(rep.get("expected", "")))
    lines = [l for l in b.decode("utf-8", "replace").splitlines() if l.strip() and not l.startswith("#")] if s == 200 else []
    if lines:
        add("pass", "expected", "%d expected-result lines." % len(lines))
    else:
        add("fix", "expected", "The expected-results file is missing or empty.")
    return finish(r)


def finish(r):
    r["result"] = "pending" if r.get("pending") else ("fix" if r["fixes"] else "pass")
    return r


def markdown(r):
    sym = {"pass": "✅", "fix": "🛠️", "info": "ℹ️"}
    head = {"pass": "Passed: on to the AI review", "fix": "Needs author fixes", "pending": "Waiting for the run to finish"}
    out = ["### still-runs gate: `%s@%s`" % (r["repo"], r["sha"][:12]), "", "**Result:** " + head[r["result"]], ""]
    out += ["- %s **%s** %s" % (sym[k], n, d) for k, n, d in r["checks"]]
    if r["fixes"]:
        out += ["", "**For the authors:**"] + ["%d. %s" % (i + 1, x) for i, x in enumerate(r["fixes"])]
    out += ["", "_The journal never runs your code: this reads your own CI run for the exact commit._"]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--sha", required=True)
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--manifest", default="still-runs.yml", help="path of the manifest in the repo")
    g.add_argument("--manifest-file", help="a local manifest file (for tests)")
    ap.add_argument("--json")
    a = ap.parse_args()
    if a.manifest_file:
        m = yaml.safe_load(open(a.manifest_file))
    else:
        s, b = srlib.raw(a.repo, a.sha, a.manifest)
        if s != 200:
            sys.exit("no %s at %s@%s" % (a.manifest, a.repo, a.sha))
        m = yaml.safe_load(b)
    probs = srlib.validate_manifest(m)
    if probs:
        sys.exit("manifest problems: " + "; ".join(probs))
    r = gate(a.repo, a.sha, m)
    if a.json:
        with open(a.json, "w") as fh:
            json.dump(r, fh, indent=1)
    print(markdown(r))


if __name__ == "__main__":
    main()
