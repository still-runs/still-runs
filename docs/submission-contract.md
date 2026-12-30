# Submission contract (draft)

A submission repository must provide, at the submitted commit:

1. **`reproduce/run_all.sh OUTDIR`**: reruns every figure and table in the
   article. No interactive steps. Fetches public inputs by URL and checksum.
2. **`reproduce/expected.txt`**: one line per reported number, in the form the
   scripts print it. The article quotes these values.
3. **`reproduce/check_expected.sh LOG`**: exits nonzero if any expected line is
   missing from the run log. Lines that are known to vary by platform are
   marked as warnings, with a reason.
4. **`.github/workflows/reproduce.yml`**: a workflow named `reproduce` that
   runs 1 and 3 on push, with container images pinned by digest, and uploads
   the log and figures as artifacts. Time limit: 60 minutes.
5. **`article/`**: the ReScience template (or compatible), building
   `article.pdf`, with metadata saying what kind of AI help was used.
6. **A licence** for code and text, and the original work's licence, if the
   original code is redistributed.

The TISEAN reproduction (`martykube/tisean-archive`, `paper/`) meets this
contract, apart from the directory names; see `examples/`.
