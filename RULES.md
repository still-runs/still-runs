# Rules (v0, draft)

These rules are versioned with the journal's releases. Every article records
the release that reviewed it.

## What we publish

Reproductions of published scientific results that come with code: you rerun
the original paper's computations (with its code, or your own reimplementation)
and report what came out the same and what didn't. Negative and partial results
are welcome. Out of scope for now: work that needs data that can't be shared,
GPUs, or more than about 6 hours of CI time.

## What your repository must have, at the submitted commit

1. **`still-runs.yml`** at the root (or a path you give in the form): the
   [manifest](docs/manifest.md) that names everything below.
2. **A run script** that reruns every figure and table in the article. No
   interactive steps. Public inputs are fetched by URL and checked by checksum.
3. **An expected-results file**: one line per reported number, in the form the
   scripts print it. The article quotes these values, not hand-copied ones.
4. **A check script** that exits nonzero if an expected line is missing from the
   run's log. Lines known to vary by platform may be marked as warnings, with a
   reason.
5. **A GitHub Actions workflow that runs 2 and 4** on push, and keeps the log
   and figures as artifacts. Images it pulls are pinned by `@sha256` digest.
6. **The article source**, built with the template in [`template/`](template)
   (or compatible), and its PDF.
7. **A licence** for the code and text, and the original's licence if you
   redistribute its code.
8. **An AI statement**: none, code, prose, or both, and how. A human author
   owns the conclusions.

## The process

1. Open a submission issue. The bots triage it, then read your CI run for the
   exact commit (the gate). Fix what they list and edit the issue; they re-run.
2. AI review: public, with its model and prompt disclosed. You can answer it.
3. One editor signs off (`/accept`), or asks for changes. An editor never signs
   off on a paper they wrote.
4. The bot deposits the article on Zenodo and lists it on the site.

## Review is open

Everything happens in public, on the submission issue: the bot checks, the AI
review, your answers, other reviewers' comments and the editor's decision,
including "not accepted". Nothing is reviewed behind closed doors, and the
record stays up whatever the outcome. Submitting means you agree to this:
submit a paper, then defend it. Keep it about the work, not the people.

## Limits

One submission per author per month. Each submitter reviews one other
submission when asked.
