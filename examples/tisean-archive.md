# Worked example: the TISEAN reproduction

Repository: https://github.com/martykube/tisean-archive (`paper/`).
Submitted to ReScience C on 2026-12-29 as
https://github.com/ReScience/submissions/issues/172. It is used here **only as
a demonstration** of the contract. It is not a submission to this lane.

| Contract item | In that repo |
|---|---|
| run_all.sh | `paper/repro/run_all.sh OUTDIR [SANTAFE_DIR]` (~5 min, 16 cores) |
| expected.txt | `paper/repro/expected.txt` (50 lines) |
| check_expected.sh | `paper/repro/check_expected.sh LOG` (i386 lines warn only) |
| workflow | `.github/workflows/ci.yml`, job `paper` |
| article | `paper/article/` (ReScience template, AI use disclosed) |
| pinned images | Debian snapshot + digest for the current build; old releases built from archived sources |

What the gate would have caught during that work: a stale number in the
article (escape factors), and a result that changed with a compiler flag (upo
stability on i386). Both were found by rerunning, not by reading.
