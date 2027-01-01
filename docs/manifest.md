# The still-runs.yml manifest (version 1)

One small file at the root of your repository tells the bots where things are,
so you never have to rename your directories.

```yaml
still-runs: 1                  # manifest version (required)
type: reproduction             # optional: reproduction (default) | retro | then-and-now

original:                      # the paper you reproduce
  doi: 10.1063/1.166424        # a DOI, or `url:` if it has none
  title: "..."                 # optional
  year: 1999                   # optional

reproduce:
  run: paper/repro/run_all.sh          # reruns every figure and table
  expected: paper/repro/expected.txt   # one line per reported number
  check: paper/repro/check_expected.sh # nonzero exit if a line is missing from the log
  workflow: .github/workflows/ci.yml   # the GitHub Actions workflow that runs them
  job: paper                           # optional: the job id within it
  minutes: 30                          # optional: rough wall time

article:
  source: paper/article                # the article source directory
  pdf: paper/article/article.pdf       # optional: the built PDF

living:
  schedule: monthly                    # monthly | weekly: the workflow has a matching schedule: trigger

archive:
  swhid: swh:1:dir:<40 hex>            # Software Heritage ID of the code (required before publication)

previously:                            # retro articles only: where it first appeared
  year: 2020
  url: https://...                     # or doi:, or note: when there is no link

ai:
  use: code+prose                      # none | code | prose | code+prose
  statement: >                         # required unless none
    How AI was used, in a few sentences.
```

Every path must exist at the submitted commit. The gate looks for a completed,
successful run of `workflow` (and of `job`, if given) for that exact commit.

Full examples: [examples/tisean-archive/still-runs.yml](../examples/tisean-archive/still-runs.yml);
in the demo-papers repo, demo 6 (then-and-now) and demo 7 (retro, with a
Software Heritage ID).

`living:` tells the gate to look for the `schedule:` trigger, and the site to
show the latest scheduled run on the article page ("still runs as of ...").
