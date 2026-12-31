# Plan: still-runs, a machine-first journal for scientific code reproductions

## Context

ReScience C is drowning in AI-assisted submissions, and its volunteer editors are stalled. Our inbox filter was offered to them on #121 (no reply yet; holiday week). Marty wants a place of his own for work like tisean-archive: **still-runs**, a journal for reproductions of scientific code that asks one question, "does the old code still run?" It is stricter on submission, and machines do the checking, with a full AI review and the whole lifecycle on GitHub. One named human signs off on each paper. It is built so that anyone can take it over if Marty stops. The tone is machine generated, punk rock.

Decided (2026-12-30): name `still-runs` (the GitHub org exists); one repo `still-runs/still-runs`; Marty signs off at launch and nobody signs their own paper; develop first, go live with a release; own DOIs on Zenodo; two review lanes (a free queue on a capped journal budget, or the submitter's own key, or a mix; paying buys speed, never acceptance); pilot on Feb 1, 2027. Trello: board https://trello.com/b/3hoD689R, card W8i02afW.

## AI reviewer: flexible, with GitHub Models as the default

- **Free queue = GitHub Models**, called from Actions with the built-in `GITHUB_TOKEN` (`permissions: models: read`). No API key, no bill, the least friction (the Copilot family). Rate limits are the budget cap: when they're hit, label the issue `queued: review budget` and retry the next day. *To verify in phase 2: the current catalog, the limits, and whether a Claude model is offered there.*
- **Fast lane = the submitter's own key** (Anthropic, OpenAI or Gemini). It runs in **their** Actions, using our review workflow pinned by commit SHA; the journal never sees the key.
- One `review.py` with pluggable backends, **one prompt and one JSON rubric** for all of them, so reviews stay comparable. Every review records backend, model, prompt version and token counts. The gate accepts a fast-lane review only if the pinned workflow ran on the exact submitted commit. We re-run a random sample of reviews on the free lane to spot-check.

## Repo layout (`/data/marty/still-runs`, from the strawman `/data/marty/rerun-journal`)

| Path | What | Source |
|---|---|---|
| `README.md` | the pitch plus a "DEV: not open for submissions" banner | new |
| `RULES.md` | the submission contract | `rerun-journal/docs/submission-contract.md` |
| `still-runs.yml` (in the submitter's repo) | a manifest naming their run/expected/check/workflow/article paths, so tisean-archive fits **without renaming dirs** | new |
| `RUNBOOK.md` | takeover: fork, set mode, Zenodo community + token, Pages, editors | new |
| `EDITORS` | who may sign off | new |
| `LICENSE` (MIT code, CC-BY articles); `template/` keeps GPL-3.0 | | strawman subtree (history kept) |
| `.github/ISSUE_TEMPLATE/submission.yml` | the submission form (+ manifest URL, author list) | strawman |
| `tools/triage.py` | form, original DOI, licence, bibliography DOIs, lanes, fix list | port `/data/marty/rescience-triage/triage/triage.py` (reuse the HTTP layer, `crossref()`, `check_bib()`, `md_issue`) |
| `tools/gate.py` | reads (never runs) the submitter's reproduce run at the exact SHA; checks the manifest files and pinned images | `rerun-journal/.github/workflows/gate.yml` logic |
| `tools/review.py`, `review/prompt.md`, `review/rubric.json` | the AI review, claims vs outputs vs original paper | new |
| `tools/publish.py` | Zenodo deposit (sandbox first) → DOI → `published/<id>.yaml` | new |
| `.github/workflows/` | `triage.yml`, `gate.yml`, `review.yml`, `signoff.yml`, `publish.yml`, `site.yml` | new/ported |
| `site/` | Pages landing page + article list generated from `published/` | new |

**Site = the latest release, not main.** `site.yml` deploys GitHub Pages only when a release is published (plus a manual preview run), so visitors always see a released journal and its footer says "rules vX.Y.Z". Before `v1.0-pilot`, the released page says "in development, not open for submissions". github.com/still-runs/still-runs shows main's README (dev banner); an org profile README goes in `still-runs/.github`. URL: an org's root site `still-runs.github.io` needs a repo named exactly that; ours would serve at `still-runs.github.io/still-runs/` (open question for Marty: live with that, add a one-file redirect repo, or buy a domain later).

**Lifecycle (labels):** `submitted → triage → gate → ai-review → human-review → accepted → published`, or `needs-fix` at any step (the author edits; the bots re-run).
**Sign-off:** a `/accept` comment from someone in `EDITORS` who is **not** in the submission's author list; then `publish.yml` runs.
**Modes:** the repo variable `JOURNAL_MODE` = `dev` (form closed, bots only dry-run on issues labeled `demo`) | `pilot` (invited authors only) | `live`. Going live = tag a release and flip the variable. Each article records the rules release that reviewed it.

## Phases (CSF paper freeze Jan 4 comes first; start Jan 5)

1. **Jan 5–16, skeleton + checks.** Move the strawman to `/data/marty/still-runs`; write README, RULES, the manifest spec, LICENSE, EDITORS; port triage; make the gate real. Add a `still-runs.yml` to tisean-archive (a separate small change there). On Marty's go: create the public repo `still-runs/still-runs` in dev mode, then push.
2. **Jan 12–23, AI review + publishing.** review.py with the GitHub Models backend plus one key backend; run it on TISEAN and measure tokens and time; publish the prompt. Zenodo **sandbox** round trip; signoff.yml with the not-own-paper rule.
3. **Jan 19–30, promotion + runbook.** Landing page on Pages; a demo walkthrough (TISEAN end to end on a `demo` issue: it is already submitted to ReScience, so **demo only, no DOI**; plus the broken fake from `rescience-triage/triage/examples/broken`); RUNBOOK; drafts of the launch blog post, Medium version and LinkedIn text. Tag `v0.9`.
4. **Feb 1, pilot.** Tag `v1.0-pilot`, set `JOURNAL_MODE=pilot`, invite 2–3 authors, publish the blog post + Medium; Marty posts LinkedIn.

**Marty-only steps:** a Zenodo account + "still-runs" community (and a token as an org secret); enabling Pages on the org; the go for the first repo creation and each push; inviting pilot authors.

## Verification

- `tools/triage.py` and `tools/gate.py` against tisean-archive at its submitted commit → all pass; against the broken fake → the expected fix list.
- Workflows green on `demo` issues in dev mode; in `dev`, a non-demo issue gets no bot action.
- review.py produces valid rubric JSON on both backends; the spot-check compares the two.
- `/accept` by the author is refused; `/accept` by an editor triggers the sandbox publish and returns a sandbox DOI.
- The Pages site builds and lists the sandbox article; links checked.
- A takeover drill: follow RUNBOOK.md on a scratch fork and get to a working dev-mode journal.

## Rules kept

Pushes only on Marty's "push" (still-runs is now on the list; the beelink-config commit 5b3f72b isn't pushed yet). No `owner/repo#N` or @mentions in GitHub text. Nothing posted to ReScience without Marty's go. Commits carry Co-Authored-By, no session links.
