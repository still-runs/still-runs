#!/usr/bin/env python3
"""still-runs AI review: claims vs outputs vs the original paper.

Reads the article (source files, and the PDF if the manifest names one), the
expected-results file and the manifest from the submitter's repo at the exact
commit, asks Claude for a structured review (review/prompt.md, review/rubric.json),
and prints it as Markdown. The review never accepts or rejects; a human does.

    python3 tools/review.py --repo martykube/tisean-archive --sha 934a2e3... [--json out.json]
    python3 tools/review.py --repo ... --sha ... --dry-run     # gather inputs, no API call

Credentials: ANTHROPIC_API_KEY (in CI, a repository or organization secret).
Exit codes: 0 reviewed; 2 bad input; 3 no budget (no key, out of credit, rate
limited: queue and retry later); 4 the model gave no usable review.
"""
import argparse, base64, hashlib, json, os, sys

import yaml

import srlib

HERE = os.path.dirname(os.path.abspath(__file__))
PROMPT_PATH = os.path.join(HERE, "..", "review", "prompt.md")
RUBRIC_PATH = os.path.join(HERE, "..", "review", "rubric.json")
MODEL = os.environ.get("STILL_RUNS_REVIEW_MODEL", "claude-opus-5-6")
PRICE = {"claude-opus-5-6": (4.0, 20.0)}  # $ per million tokens in/out, for the cost note
TEXT_EXT = (".tex", ".md", ".bib", ".yaml", ".yml", ".txt", ".rst")
MAX_TEXT_CHARS = 1_500_000   # far below the 1M-token context; refuse rather than truncate
MAX_PDF_BYTES = 30 * 1024 * 1024


def prompt_version():
    with open(PROMPT_PATH, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


def gather(repo, sha, manifest):
    """Collect what the reviewer reads. Returns (inputs dict, problems list)."""
    art = manifest.get("article") or {}
    rep = manifest.get("reproduce") or {}
    src = str(art.get("source", "")).rstrip("/")
    s, tree = srlib.gh("repos/%s/git/trees/%s?recursive=1" % (repo, sha))
    paths = [t["path"] for t in (tree or {}).get("tree", []) if t.get("type") == "blob"]
    files, probs = {}, []
    for p in sorted(paths):
        name = p.rsplit("/", 1)[-1].lower()
        if any(w in name for w in ("license", "licence", "copying")):
            continue  # licence texts (e.g. of bundled fonts) are not the article
        if (p.startswith(src + "/") or p == src) and p.lower().endswith(TEXT_EXT):
            s, b = srlib.raw(repo, sha, p)
            if s == 200:
                files[p] = b.decode("utf-8", "replace")
    s, b = srlib.raw(repo, sha, str(rep.get("expected", "")))
    expected = b.decode("utf-8", "replace") if s == 200 else ""
    if not expected:
        probs.append("expected-results file not readable")
    pdf = None
    if art.get("pdf"):
        s, b = srlib.raw(repo, sha, str(art["pdf"]))
        if s == 200 and b[:5] == b"%PDF-" and len(b) <= MAX_PDF_BYTES:
            pdf = b
        elif s == 200 and len(b) > MAX_PDF_BYTES:
            probs.append("article PDF is over 30 MB; reviewing the source only")
    if not files and not pdf:
        probs.append("no article source or PDF found under %s" % (src or "(no article.source)"))
    size = sum(len(v) for v in files.values()) + len(expected)
    if size > MAX_TEXT_CHARS:
        probs.append("article text is %d characters, over the %d limit; split it or ask an editor" % (size, MAX_TEXT_CHARS))
    return {"files": files, "expected": expected, "pdf": pdf, "manifest": manifest}, probs


def build_messages(inp, original):
    parts = []
    if inp["pdf"]:
        parts.append({"type": "document", "title": "Article PDF",
                      "source": {"type": "base64", "media_type": "application/pdf",
                                 "data": base64.b64encode(inp["pdf"]).decode()}})
    text = ["<original_paper>\n%s\n</original_paper>" % original,
            "<manifest>\n%s\n</manifest>" % yaml.safe_dump(inp["manifest"], sort_keys=False),
            "<expected_results>\n%s\n</expected_results>" % inp["expected"]]
    for p, body in inp["files"].items():
        text.append('<article_file path="%s">\n%s\n</article_file>' % (p, body))
    text.append("Review this reproduction as instructed. Return only the JSON the schema asks for.")
    parts.append({"type": "text", "text": "\n\n".join(text)})
    return [{"role": "user", "content": parts}]


def call_claude(messages):
    import anthropic
    with open(PROMPT_PATH) as f:
        system = f.read()
    with open(RUBRIC_PATH) as f:
        schema = json.load(f)
    client = anthropic.Anthropic()
    for attempt in range(2):  # resend once if the output missed the schema
        try:
            resp = client.beta.messages.create(
                model=MODEL,
                max_tokens=16000,
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                thinking={"type": "adaptive"},
                output_config={"effort": "high", "format": {"type": "json_schema", "schema": schema}},
                system=system,
                messages=messages,
            )
        except anthropic.AuthenticationError:
            raise Budget("no valid API key configured (set the ANTHROPIC_API_KEY secret)")
        except anthropic.PermissionDeniedError as e:
            raise Budget("API key lacks permission: %s" % e.message)
        except anthropic.RateLimitError:
            raise Budget("rate limited after retries")
        except anthropic.BadRequestError as e:
            if "credit balance" in (e.message or "").lower():
                raise Budget("the review budget is spent (credit balance too low)")
            raise
        if resp.stop_reason == "schema_enforcement_failed" and attempt == 0:
            continue
        if resp.stop_reason != "end_turn":
            raise NoReview("model stopped with %s" % resp.stop_reason
                           + (" (%s)" % resp.stop_details.category if resp.stop_reason == "refusal" and resp.stop_details else ""))
        text = next((b.text for b in reversed(resp.content) if b.type == "text"), "")
        try:
            review = json.loads(text)
        except ValueError:
            raise NoReview("model output was not valid JSON")
        u = resp.usage
        pin, pout = PRICE.get(resp.model, (0, 0))
        meta = {"model": resp.model, "prompt_version": prompt_version(), "request_id": resp._request_id,
                "input_tokens": u.input_tokens, "output_tokens": u.output_tokens,
                "cost_usd_estimate": round((u.input_tokens * pin + u.output_tokens * pout) / 1e6, 4)}
        return review, meta
    raise NoReview("output did not match the schema twice")


class Budget(Exception):
    pass


class NoReview(Exception):
    pass


def markdown(review, meta, repo, sha):
    st = {"supported": "✅", "unsupported": "❔", "contradicted": "❌", "unclear": "〰️"}
    out = ["<!-- still-runs-review sha=%s prompt=%s -->" % (sha, meta["prompt_version"]),
           "### still-runs AI review: `%s@%s`" % (repo, sha[:12]), "",
           "**Recommendation:** %s. %s" % (review["recommendation"], review["recommendation_reason"]), "",
           review["summary"], "", "#### Claims", "", "| | Claim | Backed by | Note |", "|---|---|---|---|"]
    cell = lambda s: str(s).replace("|", "/").replace("\n", " ")
    out += ["| %s | %s | %s | %s |" % (st.get(c["status"], "?"), cell(c["claim"]), cell(c["backed_by"]), cell(c["note"]))
            for c in review["claims"]]
    out += ["", "#### Against the original paper", "", review["original_comparison"], ""]
    if review["concerns"]:
        out += ["#### Concerns", ""] + ["- **%s:** %s" % (c["severity"], c["issue"]) for c in review["concerns"]] + [""]
    if review["questions_for_authors"]:
        out += ["#### Questions for the authors", ""] + ["%d. %s" % (i + 1, q) for i, q in enumerate(review["questions_for_authors"])] + [""]
    out += ["**AI statement:** %s." % review["ai_statement"], "",
            "_AI review by `%s`, prompt version `%s` ([prompt](../blob/main/review/prompt.md)), %d tokens in / %d out. "
            "It is not a decision: one named human editor signs off._" % (meta["model"], meta["prompt_version"], meta["input_tokens"], meta["output_tokens"])]
    return "\n".join(out) + "\n"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--sha", required=True)
    ap.add_argument("--manifest", default="still-runs.yml")
    ap.add_argument("--original", default="", help="the original paper's citation (from the issue form)")
    ap.add_argument("--json", help="write review + metadata here")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--post-issue", type=int, help="post the review on this issue of --journal and set labels")
    ap.add_argument("--journal", default=os.environ.get("GITHUB_REPOSITORY", "still-runs/still-runs"))
    a = ap.parse_args()
    s, b = srlib.raw(a.repo, a.sha, a.manifest)
    if s != 200:
        print("no %s at %s@%s" % (a.manifest, a.repo, a.sha), file=sys.stderr)
        return 2
    manifest = yaml.safe_load(b)
    inp, probs = gather(a.repo, a.sha, manifest)
    hard = [p for p in probs if not p.startswith("article PDF")]
    for p in probs:
        print("note: " + p, file=sys.stderr)
    original = a.original or json.dumps(manifest.get("original") or {})
    if a.dry_run or hard:
        chars = sum(len(v) for v in inp["files"].values()) + len(inp["expected"])
        print("inputs: %d article files, %d characters of text, PDF %s; prompt version %s; model %s"
              % (len(inp["files"]), chars, "%d kB" % (len(inp["pdf"]) // 1024) if inp["pdf"] else "none", prompt_version(), MODEL))
        for p in inp["files"]:
            print("  " + p)
        return 2 if hard else 0
    if a.post_issue and already_reviewed(a.journal, a.post_issue, a.sha):
        print("already reviewed at %s with prompt %s; nothing to do" % (a.sha[:12], prompt_version()))
        return 0
    try:
        review, meta = call_claude(build_messages(inp, original))
    except Budget as e:
        print("budget: %s" % e, file=sys.stderr)
        if a.post_issue:
            post(a.journal, a.post_issue, "<!-- still-runs-review queued -->\n**AI review queued:** %s. "
                 "It runs automatically when budget is available; nothing for the authors to do." % e,
                 "queued: review budget", marker="<!-- still-runs-review queued -->")
        return 3
    except NoReview as e:
        print("no review: %s" % e, file=sys.stderr)
        if a.post_issue:
            post(a.journal, a.post_issue, "<!-- still-runs-review failed -->\n**AI review failed:** %s. An editor will look." % e,
                 "attention", marker="<!-- still-runs-review failed -->")
        return 4
    if a.json:
        with open(a.json, "w") as f:
            json.dump({"review": review, "meta": meta, "repo": a.repo, "sha": a.sha}, f, indent=1)
    md = markdown(review, meta, a.repo, a.sha)
    print(md)
    if a.post_issue:
        post(a.journal, a.post_issue, md, "human-review")
    return 0


STAGES = ["triage", "needs-fix", "attention", "gate", "ai-review", "human-review", "queued: review budget"]


def already_reviewed(journal, n, sha):
    from checks import api
    mark = "<!-- still-runs-review sha=%s prompt=%s -->" % (sha, prompt_version())
    return any(mark in (c.get("body") or "") for c in api("GET", "repos/%s/issues/%d/comments?per_page=100" % (journal, n)))


def post(journal, n, body, stage, marker=None):
    """A new comment per review (reviews are a record); swap the stage label."""
    from checks import api
    api("POST", "repos/%s/issues/%d/comments" % (journal, n), {"body": body})
    issue = api("GET", "repos/%s/issues/%d" % (journal, n))
    labels = [l["name"] for l in issue.get("labels", []) if l["name"] not in STAGES] + [stage]
    api("PUT", "repos/%s/issues/%d/labels" % (journal, n), {"labels": labels})


if __name__ == "__main__":
    sys.exit(main())
