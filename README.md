# still-runs

> **DEV: not open for submissions.** This journal is being built in the open.
> Pilot (invited authors) from February 2027. Watch the repo or open a
> discussion if you'd like to take part.

**still-runs is a journal for reproductions of scientific code. It asks one
question: does the old code still run?**

You take a published paper and its code, rerun it today, and write up what came
out the same and what didn't. The machines do every check a machine can do. One
named human signs off on each paper. Articles get a DOI on Zenodo.

Machine generated, punk rock: AI help is welcome and must be disclosed. A human
author owns the conclusions.

## How it works

| Step | Who | What |
|---|---|---|
| 1. Submit | you | An issue with your repo, the exact commit, and a [`still-runs.yml`](docs/manifest.md) manifest. |
| 2. Triage | bot, seconds | Form, manifest, licence, the original paper's DOI, every bibliography DOI. You get a numbered fix list. |
| 3. Gate | bot, seconds | Reads **your own CI run** for that commit: did the reproduction pass, are the images pinned, are the outputs kept. The journal never runs your code. |
| 4. AI review | bot, minutes | Claims vs outputs vs the original paper. Public, with its model and prompt disclosed. *(Phase 2.)* |
| 5. Sign-off | one human | Is the question worth asking, are the claims fair, is anything hidden? Never an author of the paper. |
| 6. Publish | bot | Zenodo DOI, listed on the site. |

Two review lanes: the **free queue** runs on the journal's capped budget, in
order. With **own key**, you run the same pinned review workflow in your
repository with your own API key and skip the queue. Paying buys speed, never
acceptance, and no money ever reaches the journal.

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

## If we stop

Anyone can carry this on: [RUNBOOK.md](RUNBOOK.md). The code is MIT, articles
are CC-BY 4.0, DOIs live on Zenodo, and there are no secrets that only one
person holds.

## Licence and credit

Code: MIT ([LICENSE](LICENSE)). Articles: CC-BY 4.0. The article template in
[`template/`](template) is the ReScience C template (GPL-3.0, history kept).
still-runs is independent and not affiliated with ReScience C, whose work on
reproducible science inspired it.
