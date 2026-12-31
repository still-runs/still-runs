# Runbook: how to run still-runs, or carry it on

If the maintainers disappear, fork this repository and continue. Nothing here
depends on one person.

## What the journal is made of

- **This repository**: the rules, the bots (`tools/`, `.github/workflows/`),
  the submission issues, the list of published articles (`published/`), and the
  site (`site/`).
- **A Zenodo community**: holds every article's PDF and DOI. Articles outlive
  this repository.
- **GitHub Pages**: the site, rebuilt from each release.
- **Secrets**: `ANTHROPIC_API_KEY` for the AI review (a key on its own Anthropic
  Console workspace with a monthly spend limit: when the limit is reached,
  reviews queue with the label `queued: review budget`), and `ZENODO_TOKEN` for
  publishing. Whoever runs a fork brings their own of both.

## Start (or restart) a journal

1. Fork or copy this repository into an organization (at least two owners).
2. Settings → Variables: `JOURNAL_MODE` = `dev`.
3. Create the labels: `submission`, `demo`, `invited`, `triage`, `needs-fix`,
   `attention`, `gate`, `ai-review`, `human-review`, `accepted`, `published`.
4. Settings → Pages: source "GitHub Actions". Settings → Environments →
   github-pages: allow tags matching `v*` to deploy. Publish a release to deploy.
5. AI review: in the Anthropic Console, make a workspace for the journal, set
   its monthly spend limit, create a key in it, and add the key as the
   `ANTHROPIC_API_KEY` secret. Without it the bots still run; reviews queue.
6. Zenodo: create a community, a token with deposit rights, and add it as the
   `ZENODO_TOKEN` secret. Test against sandbox.zenodo.org first.
7. Put the editors' GitHub logins in `EDITORS`.
8. Open an issue with the submission form, label it `demo`, and check that the
   bots answer.
9. Ready: tag a release and set `JOURNAL_MODE` to `pilot` (only issues an editor
   labels `invited`) or `live`.

## Modes

| `JOURNAL_MODE` | Bots act on |
|---|---|
| `dev` (default) | issues labeled `demo` |
| `pilot` | `demo` and `invited` |
| `live` | every `submission` issue |

## When the review budget runs out

The free queue pauses (label `queued: review budget`) and resumes when the
limit resets. If the queue grows past what the editors can sign off, close
submissions with a pinned issue and a `pilot` mode switch, and say so on the
site.
