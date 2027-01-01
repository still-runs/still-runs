# still-runs

> **DEV: not open for submissions.** This journal is being built now.
> Pilot (invited authors) from February 2027. Watch the repo or open a
> discussion if you'd like to take part.

**still-runs is a journal for reproductions of scientific code that keep
checking themselves. It asks one question, does the old code still run?, and
keeps asking: your CI reruns it every month, and the article shows the
answer with a date.**

**Reproducible science, in public, at scale.**

You take a published paper and its code, rerun it today, and write up what came
out the same and what didn't. Already did that somewhere else? Bring it in as
a *retro* article. Modernised a classic? A *then and now* article shows it
gives the same answers. The machines do every check a machine can do. One
named human signs off on each paper. Articles get a DOI on Zenodo.

AI help is welcome and must be disclosed. A human
author owns the conclusions.

**Reading the journal?** It's at https://still-runs.github.io/still-runs/.

## This repo is the journal's back end

Everything that isn't a published article happens here. Review is open: see
[RULES.md](RULES.md#review-is-open).

- **Submissions are screened here.** Each submission is an issue. Bots check the
  form, the manifest, the licence and every DOI, read your own CI run at the
  exact commit, and post an AI review. One human editor signs off.
- **Work in progress:** [open submissions](https://github.com/still-runs/still-runs/issues?q=is%3Aissue+label%3Asubmission), each with its bot checklist,
  its AI review and its stage label (`triage`, `needs-fix`, `ai-review`,
  `human-review`, ...). Issues labeled `demo` are fake papers for development.
- **How to submit** (once open; pilot authors by invitation
  from February 2027):
  1. Put your reproduction in a public GitHub repo, with a CI workflow that
     reruns it and a [`still-runs.yml`](docs/manifest.md) manifest.
  2. Open an issue with the [submission form](../../issues/new/choose): repo,
     exact commit, original paper, authors, AI statement.
  3. Fix what the bots ask for; push a new commit and update the issue.
- **The rules:** [RULES.md](RULES.md). The AI reviewer's prompt and rubric:
  [review/](review/).

## How it works

| Step | Who | What |
|---|---|---|
| 1. Submit | you | An issue with your repo, the exact commit, and a [`still-runs.yml`](docs/manifest.md) manifest. Type: reproduction, retro or then-and-now. |
| 2. Triage | bot, seconds | Form, manifest, licence, the original paper's DOI, every bibliography DOI, the Software Heritage ID. You get a numbered fix list. |
| 3. Gate | bot, seconds | Reads **your own CI run** for that commit: did the reproduction pass, are the images pinned, are the outputs kept, does it rerun on a schedule. The journal never runs your code. |
| 4. AI review | bot, minutes | Claims vs outputs vs the original paper. With its model and [prompt](review/prompt.md) disclosed. |
| 5. Sign-off | one human | Is the question worth asking, are the claims fair, is anything hidden? Never an author of the paper. |
| 6. Publish | bot | Zenodo DOI, listed on the site, linked to the original paper and the archived code. |
| 7. Keep checking | your CI, monthly | A scheduled rerun; the article shows "still runs as of <date>" or when it broke ([tools/status.py](tools/status.py)). |

## The rules

[RULES.md](RULES.md) is the contract. The worked example is the TISEAN
reproduction ([examples/tisean-archive](examples/tisean-archive)); it passes
triage and the gate. [examples/broken](examples/broken) is a deliberately bad
one.

## Try the checks

```sh
pip install pyyaml
cd tools
python3 triage.py --issue-file ../tests/fixtures/good-issue.md --manifest-file ../examples/tisean-archive/still-runs.yml
python3 gate.py --repo martykube/tisean-archive --sha 49737b8faedd7875a9b3d46ff9d421dba173a724 --manifest-file ../examples/tisean-archive/still-runs.yml
python3 -m unittest discover -s ../tests
```

## Volunteer

Reviewers wanted: see [REVIEWERS.md](REVIEWERS.md).

## Run your own journal

Fork it, or carry this one on if we stop: [RUNBOOK.md](RUNBOOK.md). The code is MIT, articles
are CC-BY 4.0, DOIs live on Zenodo, and there are no secrets that only one
person holds.

## Licence and credit

Code: MIT ([LICENSE](LICENSE)). Articles: CC-BY 4.0. The article template in
[`template/`](template) is the ReScience C template (GPL-3.0, history kept).
still-runs is independent and not affiliated with ReScience C, whose work on
reproducible science inspired it.
