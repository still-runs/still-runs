# Worked example: the TISEAN reproduction

Repository: https://github.com/martykube/tisean-archive (`paper/`), commit
`49737b8faedd7875a9b3d46ff9d421dba173a724`. That work is submitted to
ReScience C, so here it is **a demonstration only**: never a still-runs
submission and never a still-runs DOI.

[`still-runs.yml`](still-runs.yml) is the manifest it would carry. With it, the
TISEAN repository passes triage (form, commit, GPL-2.0 licence, manifest, all
8 bibliography DOIs, the original paper's DOI) and the gate (the `paper` job of
its CI passed at that commit, images pinned, artifacts kept, 62 expected
lines), without renaming a single directory.

What a gate would have caught during that work: a stale number in the article
(escape factors), and a result that changed with a compiler flag (upo
stability on i386). Both were found by rerunning, not by reading.
