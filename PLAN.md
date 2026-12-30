# Plan: a machine-first review lane for reproductions

*Strawman, 2026-12-29. Target: pilot in February 2027.*

## Problem

- ReScience C: about 30 submissions since late Oct 2026, almost none triaged
  since early Nov. Published 1 (2024), 7 (2025), 2 (2026). The editor asks
  submitters for 2 reviews first. Labels "AI: Code" and "AI: Prose" exist.
- arXiv: 40,363 submissions in Sept 2026 (20,569 in Sept 2024), almost 9,000
  support tickets; two new submissions per submitter per month since 1 Oct 2026.
- curl ended its bug bounty (31 Jan 2026): confirmed reports fell below 5%.
- The shared pattern: producing got cheap, checking didn't. Volunteers are the
  bottleneck.

## Design principle

**Make faking expensive and checking cheap.** A reproduction comes with code
that reruns it. Let the machine do every check a machine can do, and give the
humans the rest.

## Trust model (important)

The journal **never runs submitted code on its own infrastructure.** The
submitter's repository runs the reproduction in its own GitHub Actions (free
for public repos, sandboxed by GitHub). The journal's gate only *reads*:

- the workflow run for the exact submitted commit (status, logs, artifacts);
- whether the workflow file pins its container images by digest and runs
  network-off where it can;
- whether the expected-results file in the repo matches the numbers in the
  article (the article quotes values from `expected.txt`, not by hand).

An editor can re-trigger the run (or fork and run it) to make sure the result
doesn't depend on a cache.

## Pipeline

| Step | Who | Time | Output |
|---|---|---|---|
| 1. Submit issue (repo URL, commit, PDF, disclosure) | author | 10 min | issue |
| 2. Gate: contract check + CI run status for that commit | bot | minutes | pass/fail comment |
| 3. Pre-review: claims vs outputs vs original paper | bot (AI, disclosed) | ~1 h | report comment |
| 4. Human review: question, fairness, honesty | 1 reviewer | an afternoon | accept / revise |
| 5. Publish: tag, Zenodo DOI, PDF | editor + bot | minutes | DOI |

Rules: AI use disclosed (code / prose / both); one submission per author per
month; each submitter reviews one other submission (smaller than ReScience's
two, because the machine does more of the review).

## Phases

0. **Now (Dec 2026):** this strawman. Local only.
1. **Jan 2027:** write the contract precisely; make `tisean-archive/paper` the
   reference example (it already has `run_all.sh`, `check_expected.sh`,
   `expected.txt`, and a CI job). Prototype the gate as a script against that
   repo.
2. **Feb 2027 (pull the trigger):** public GitHub repo. Gate workflow live on
   issues. Pilot with 2-3 volunteer submissions (maybe from the ReScience
   backlog, with their authors' agreement).
3. **Then:** show ReScience the pilot as an **offer, not a competitor**: a
   front-end lane that delivers reproductions already gated and pre-reviewed,
   published there or here. Ask Rougier first.

## Open questions

- Publish here, or feed ReScience? (Preference: feed ReScience if they want
  it. Their name and DOI history are worth more than ours.)
- Who reviews the AI pre-review bot? Its prompt and model version must be
  public, and the authors can answer it.
- Reproductions that need data that can't be shared, GPUs, or hours of
  compute: out of scope for the fast lane.
- Bot costs: who pays for the pre-review model calls?
- Template: keep ReScience's (GPL-3.0, in `template/`) so articles can move
  between the two journals unchanged.
- Name.
