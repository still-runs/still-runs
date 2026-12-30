# rerun-journal (strawman)

**Status: a strawman for discussion, not a journal yet.** This is an independent
proposal by Marty Kube. It is not affiliated with or endorsed by ReScience C.
The name is a placeholder.

## The idea

Reproduction journals like [ReScience C](https://rescience.github.io/) are
swamped. AI tools make reproductions much cheaper to produce, but each one still
needs a volunteer to read it. The cheap step got cheaper and the expensive step
didn't change.

A reproduction, though, is the one kind of paper a machine can check: you can
**just run it**. This lane moves the machine checks first, so humans only spend
time on what needs a human:

1. **Machine gate (minutes, no human).** The submission's own CI reruns every
   figure and table in a pinned container and compares the output to the numbers
   the article reports. If anything fails, the submission isn't ready yet.
2. **Machine pre-review (an hour, disclosed AI).** A bot reads the article
   against the outputs and posts a short report: which claims each output
   backs, which claims nothing backs, and how the article compares with the
   original paper. Editors see this report. It isn't a verdict.
3. **One human review (an afternoon).** A reviewer judges what a machine can't:
   is the question worth asking, are the claims fair, is anything hidden?
4. **Publish.** Article PDF, Zenodo DOI, done.

AI help is allowed and must be disclosed. A human author signs the article and
owns its conclusions.

## Contents

- [PLAN.md](PLAN.md): the problem, the design, phases, and open questions.
- [docs/submission-contract.md](docs/submission-contract.md): what a
  submission repository has to provide so the machine gate can run.
- [examples/tisean-archive.md](examples/tisean-archive.md): a worked example,
  the TISEAN reproduction, which already meets the contract.
- `.github/ISSUE_TEMPLATE/submission.yml`: the submission form (an issue).
- `.github/workflows/gate.yml`: the gate (a strawman sketch, not yet tested).
- `template/`: the ReScience C article template (GPL-3.0), brought over with its
  full git history so that credit and licence come along with it.

## Licence

The `template/` directory keeps its GPL-3.0 licence (`template/COPYING`).
Everything else here is offered for discussion; a licence comes before any
real use.
