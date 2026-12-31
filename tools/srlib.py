"""Shared helpers for the still-runs bots: HTTP, GitHub API, DOIs, the
submission form and the still-runs.yml manifest.

Standard library plus PyYAML. A token in GH_TOKEN or GITHUB_TOKEN raises the
GitHub API rate limit; everything read is public.
"""
import hashlib, json, os, re, time, urllib.error, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor

import yaml

UA = "still-runs-bot/0.1 (+https://github.com/still-runs/still-runs)"
TOKEN = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
CACHE = os.environ.get("STILL_RUNS_CACHE")  # optional HTTP cache directory (development)

# ---------------------------------------------------------------- HTTP

def http(url, accept=None, api=False, timeout=12):
    """Return (status, body bytes). Status 0 means a network failure. Never raises."""
    key = None
    if CACHE:
        key = os.path.join(CACHE, hashlib.sha1((url + str(accept)).encode()).hexdigest())
        if os.path.exists(key):
            with open(key) as f:
                d = json.load(f)
            return d["s"], bytes.fromhex(d["b"])
    h = {"User-Agent": UA}
    if accept:
        h["Accept"] = accept
    if api and TOKEN:
        h["Authorization"] = "Bearer " + TOKEN
    s, b = 0, b""
    for attempt in range(2):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=h), timeout=timeout) as r:
                s, b = r.status, r.read()
            break
        except urllib.error.HTTPError as e:
            s, b = e.code, e.read() or b""
            if s in (429, 502, 503) and attempt == 0:
                time.sleep(3)
                continue
            break
        except Exception as e:  # DNS, timeout, TLS
            s, b = 0, str(e).encode()
            if attempt == 0:
                time.sleep(1)
    if key and s in (200, 404):
        os.makedirs(CACHE, exist_ok=True)
        with open(key, "w") as f:
            json.dump({"s": s, "b": b.hex()}, f)
    return s, b


def gh(path):
    """GET from the GitHub REST API. Returns (status, parsed JSON or None)."""
    s, b = http("https://api.github.com/" + path.lstrip("/"), accept="application/vnd.github+json", api=True)
    try:
        return s, (json.loads(b) if b else None)
    except ValueError:
        return s, None


def raw(repo, sha, path):
    """A file from a public repo at a commit. Returns (status, bytes)."""
    return http("https://raw.githubusercontent.com/%s/%s/%s" % (repo, sha, urllib.parse.quote(path)))

# ---------------------------------------------------------------- DOIs

DOI_RE = re.compile(r"\b(10\.\d{4,9}/[^\s\"<>`,;]+)", re.I)


def clean_doi(d):
    return urllib.parse.unquote(d.rstrip(".,;)]}*_"))


def find_doi(text):
    m = DOI_RE.search(text or "")
    return clean_doi(m.group(1)) if m else None


def doi_resolves(doi):
    """(True, title) if the DOI exists, (False, '') if not, (None, '') if unknown."""
    s, b = http("https://api.crossref.org/works/" + urllib.parse.quote(doi, safe="/"), accept="application/json")
    if s == 200:
        try:
            t = (json.loads(b)["message"].get("title") or [""])[0]
            return True, re.sub(r"<[^>]+>", "", t)
        except Exception:
            return True, ""
    if s == 404:  # DataCite DOIs (Zenodo, arXiv) are not in Crossref
        s2, _ = http("https://doi.org/api/handles/" + urllib.parse.quote(doi, safe="/"), accept="application/json")
        return (True if s2 == 200 else False if s2 == 404 else None), ""
    return None, ""


def bib_dois(text):
    out = set()
    for m in re.finditer(r"doi\s*=\s*[{\"]\s*(?:https?://(?:dx\.)?doi\.org/)?([^}\"]+)[}\"]", text, re.I):
        d = clean_doi(m.group(1).strip())
        if d.startswith("10."):
            out.add(d)
    return sorted(out)


def check_dois(dois, workers=6):
    """Map each DOI to doi_resolves()[0]."""
    with ThreadPoolExecutor(workers) as ex:
        return dict(zip(dois, (r[0] for r in ex.map(doi_resolves, dois))))

# ---------------------------------------------------------------- submission form

# GitHub renders an issue form as "### <label>\n\n<value>" blocks.
FORM = {
    "repo": "Repository URL",
    "sha": "Commit SHA",
    "manifest": "Manifest path",
    "original": "Original paper",
    "authors": "Authors (GitHub logins)",
    "ai": "AI assistance",
    "disclosure": "How AI was used",
    "lane": "Review lane",
}


def parse_form(body):
    blocks = {}
    for m in re.finditer(r"^###\s+(.+?)\s*$\n(.*?)(?=^###\s|\Z)", body or "", re.M | re.S):
        v = m.group(2).strip()
        blocks[m.group(1).strip()] = "" if v == "_No response_" else v
    return {k: blocks.get(label, "") for k, label in FORM.items()}


def repo_of(url):
    m = re.match(r"https?://github\.com/([A-Za-z0-9_.-]+)/([A-Za-z0-9_.-]+?)(?:\.git)?/?$", (url or "").strip())
    return (m.group(1) + "/" + m.group(2)) if m else None


def logins(text):
    return sorted({x.lower() for x in re.findall(r"@?([A-Za-z0-9](?:[A-Za-z0-9-]{0,38}))", text or "")})

# ---------------------------------------------------------------- manifest

MANIFEST_REQUIRED = {
    "reproduce": ["run", "expected", "check", "workflow"],
    "article": ["source"],
    "original": [],
    "ai": ["use"],
}
AI_USES = {"none", "code", "prose", "code+prose"}


def validate_manifest(m):
    """Return a list of problems with a parsed still-runs.yml (empty if fine)."""
    if not isinstance(m, dict):
        return ["still-runs.yml is not a YAML mapping"]
    probs = []
    if m.get("still-runs") != 1:
        probs.append("still-runs.yml must start with `still-runs: 1` (the manifest version)")
    for sec, keys in MANIFEST_REQUIRED.items():
        v = m.get(sec)
        if not isinstance(v, dict):
            probs.append("missing section `%s:`" % sec)
            continue
        probs += ["missing `%s.%s`" % (sec, k) for k in keys if not v.get(k)]
    o = m.get("original") or {}
    if isinstance(o, dict) and not (o.get("doi") or o.get("url")):
        probs.append("`original:` needs a `doi:` (or a `url:` if the original has no DOI)")
    a = m.get("ai") or {}
    if isinstance(a, dict) and a.get("use") and str(a["use"]).lower() not in AI_USES:
        probs.append("`ai.use` must be one of: " + ", ".join(sorted(AI_USES)))
    if isinstance(a, dict) and str(a.get("use", "")).lower() not in ("", "none") and not a.get("statement"):
        probs.append("`ai.statement` is required when AI was used")
    return probs


def manifest_paths(m):
    r, a = m.get("reproduce") or {}, m.get("article") or {}
    return [p for p in (r.get("run"), r.get("expected"), r.get("check"), r.get("workflow"), a.get("source")) if p]

# ---------------------------------------------------------------- workflows

def _workflow(text):
    try:
        w = yaml.safe_load(text or "")
    except yaml.YAMLError:
        return {}
    return w if isinstance(w, dict) else {}


def unpinned_images(workflow_text):
    """Images a workflow pulls (job container:, services image:, docker:// steps)
    that are not pinned by @sha256 digest. Images built inside the job are not pulled."""
    out = []
    for job in (_workflow(workflow_text).get("jobs") or {}).values():
        if not isinstance(job, dict):
            continue
        imgs = []
        c = job.get("container")
        imgs.append(c.get("image") if isinstance(c, dict) else c)
        for svc in (job.get("services") or {}).values():
            if isinstance(svc, dict):
                imgs.append(svc.get("image"))
        for st in job.get("steps") or []:
            u = st.get("uses", "") if isinstance(st, dict) else ""
            if u.startswith("docker://"):
                imgs.append(u[len("docker://"):])
        for img in imgs:
            if isinstance(img, str) and img and "${{" not in img and "@sha256:" not in img and img not in out:
                out.append(img)
    return out


def job_name(workflow_text, job_id):
    """The display name GitHub gives a job id (its name:, or the id itself)."""
    j = (_workflow(workflow_text).get("jobs") or {}).get(job_id)
    if isinstance(j, dict) and isinstance(j.get("name"), str) and "${{" not in j["name"]:
        return j["name"]
    return job_id


def unpinned_from(dockerfile_text):
    """Base images in a Dockerfile not pinned by digest (scratch and build stages ignored)."""
    stages, out = set(), []
    for line in (dockerfile_text or "").splitlines():
        m = re.match(r"^\s*FROM\s+(?:--platform=\S+\s+)?(\S+)(?:\s+AS\s+(\S+))?", line, re.I)
        if not m:
            continue
        img = m.group(1)
        if img.lower() != "scratch" and img not in stages and "@sha256:" not in img and "$" not in img:
            out.append(img)
        if m.group(2):
            stages.add(m.group(2))
    return out


def uses_unpinned_actions(workflow_text):
    """Third-party actions referenced by tag/branch rather than a full commit SHA."""
    out = []
    for m in re.finditer(r"uses:\s*([\w.-]+/[\w./-]+)@([\w.-]+)", workflow_text or ""):
        owner, ref = m.group(1), m.group(2)
        if owner.split("/")[0] in ("actions", "github"):
            continue  # GitHub's own actions: tags accepted
        if not re.fullmatch(r"[0-9a-f]{40}", ref):
            out.append("%s@%s" % (owner, ref))
    return out
