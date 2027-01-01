#!/usr/bin/env python3
"""still-runs status: does a published reproduction still run?

Reads the submitter's own CI, as the gate does, but for the latest
*scheduled* run of the reproduce workflow, not the submitted commit. The
journal still never runs the code. The site shows the result on each article:
"still runs as of <date>", or "broke on <date> (last passed <date>)".

    python3 tools/status.py --repo still-runs/demo-papers --workflow .github/workflows/demo-06.yml
"""
import argparse, json, os, sys

import srlib


def summarise(runs):
    """From workflow runs (newest first), the status dict the site shows."""
    done = [r for r in runs if r.get("status") == "completed" and r.get("conclusion") in ("success", "failure", "timed_out")]
    if not done:
        return {"state": "unknown", "line": "no scheduled rerun yet"}
    last = done[0]
    day = (last.get("run_started_at") or last.get("created_at") or "")[:10]
    st = {"checked": day, "run_url": last.get("html_url", "")}
    if last.get("conclusion") == "success":
        st.update(state="runs", line="still runs as of %s" % day)
    else:
        good = next((r for r in done if r.get("conclusion") == "success"), None)
        gday = (good.get("run_started_at") or good.get("created_at") or "")[:10] if good else ""
        st.update(state="broke", last_pass=gday,
                  line="broke on %s%s" % (day, " (last passed %s)" % gday if gday else ""))
    return st


def status(repo, workflow):
    wf = os.path.basename(str(workflow))
    s, d = srlib.gh("repos/%s/actions/workflows/%s/runs?event=schedule&per_page=20" % (repo, wf))
    if s != 200:
        return {"state": "unknown", "line": "status unavailable (HTTP %s)" % s}
    return summarise((d or {}).get("workflow_runs", []))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--workflow", required=True)
    a = ap.parse_args()
    st = status(a.repo, a.workflow)
    print(json.dumps(st, indent=1))
    return 0 if st["state"] != "broke" else 1


if __name__ == "__main__":
    sys.exit(main())
