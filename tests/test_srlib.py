"""Offline unit tests for tools/srlib.py: python3 -m unittest discover -s tests"""
import os, sys, unittest
import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import srlib  # noqa: E402


def fixture(name):
    with open(os.path.join(HERE, "fixtures", name)) as f:
        return f.read()


class Form(unittest.TestCase):
    def test_good(self):
        f = srlib.parse_form(fixture("good-issue.md"))
        self.assertEqual(srlib.repo_of(f["repo"]), "martykube/tisean-archive")
        self.assertEqual(len(f["sha"]), 40)
        self.assertEqual(f["manifest"], "")  # "_No response_"
        self.assertEqual(srlib.find_doi(f["original"]), "10.1063/1.166424")
        self.assertEqual(srlib.logins(f["authors"]), ["martykube"])

    def test_broken_has_no_disclosure(self):
        self.assertEqual(srlib.parse_form(fixture("broken-issue.md"))["disclosure"], "")

    def test_repo_of(self):
        self.assertEqual(srlib.repo_of("https://github.com/a/b.git"), "a/b")
        self.assertIsNone(srlib.repo_of("https://gitlab.com/a/b"))
        self.assertIsNone(srlib.repo_of("https://github.com/a/b/tree/main"))


class Manifest(unittest.TestCase):
    def load(self, path):
        with open(os.path.join(HERE, "..", path)) as f:
            return yaml.safe_load(f)

    def test_tisean_is_valid(self):
        self.assertEqual(srlib.validate_manifest(self.load("examples/tisean-archive/still-runs.yml")), [])

    def test_broken_needs_statement(self):
        p = srlib.validate_manifest(self.load("examples/broken/still-runs.yml"))
        self.assertTrue(any("ai.statement" in x for x in p))

    def test_empty(self):
        p = srlib.validate_manifest({})
        self.assertIn("missing section `reproduce:`", p)
        self.assertTrue(any("still-runs: 1" in x for x in p))
        self.assertEqual(srlib.validate_manifest("text"), ["still-runs.yml is not a YAML mapping"])


class Workflows(unittest.TestCase):
    WF = """
jobs:
  a:
    container: ubuntu:24.04
    services:
      db: {image: "postgres@sha256:%s"}
    steps:
      - uses: docker://alpine:3
      - uses: actions/checkout@v4
      - uses: someone/thing@v1
      - uses: other/pinned@%s
  b:
    strategy: {matrix: {include: [{image: local:tag}]}}
    container: {image: "${{ matrix.image }}"}
    steps:
      - run: docker build -t local:tag .
""" % ("0" * 64, "a" * 40)

    def test_images(self):
        self.assertEqual(srlib.unpinned_images(self.WF), ["ubuntu:24.04", "alpine:3"])

    def test_actions(self):
        self.assertEqual(srlib.uses_unpinned_actions(self.WF), ["someone/thing@v1"])

    def test_dockerfile(self):
        df = "FROM debian:12 AS build\nRUN x\nFROM build\nFROM scratch\nFROM busybox@sha256:" + "1" * 64 + "\n"
        self.assertEqual(srlib.unpinned_from(df), ["debian:12"])

    def test_job_name(self):
        wf = "jobs:\n  paper:\n    name: Paper reproductions\n  other: {}\n"
        self.assertEqual(srlib.job_name(wf, "paper"), "Paper reproductions")
        self.assertEqual(srlib.job_name(wf, "other"), "other")


class Bib(unittest.TestCase):
    def test_bib_dois(self):
        t = 'doi = {10.1063/1.166424},\n DOI="https://doi.org/10.1000/X.Y",\n doi = {not-a-doi}'
        self.assertEqual(srlib.bib_dois(t), ["10.1000/X.Y", "10.1063/1.166424"])


if __name__ == "__main__":
    unittest.main()


class TypesLivingArchive(unittest.TestCase):
    BASE = {"still-runs": 1, "original": {"doi": "10.1/x"}, "ai": {"use": "none"},
            "reproduce": {"run": "r", "expected": "e", "check": "c", "workflow": "w"}, "article": {"source": "a"}}

    def m(self, **kw):
        d = dict(self.BASE); d.update(kw); return d

    def test_default_type_ok(self):
        self.assertEqual(srlib.validate_manifest(self.m()), [])

    def test_bad_type(self):
        self.assertTrue(any("`type`" in p for p in srlib.validate_manifest(self.m(type="novel"))))

    def test_retro_needs_previously(self):
        self.assertTrue(any("previously" in p for p in srlib.validate_manifest(self.m(type="retro"))))
        self.assertEqual(srlib.validate_manifest(self.m(type="retro", previously={"year": 2020, "note": "blog"})), [])

    def test_living(self):
        self.assertEqual(srlib.validate_manifest(self.m(living={"schedule": "monthly"})), [])
        self.assertTrue(srlib.validate_manifest(self.m(living={"schedule": "yearly"})))

    def test_swhid(self):
        ok = "swh:1:dir:" + "a" * 40
        self.assertEqual(srlib.validate_manifest(self.m(archive={"swhid": ok})), [])
        self.assertEqual(srlib.validate_manifest(self.m(archive={"swhid": ok + ";origin=https://github.com/a/b"})), [])
        self.assertTrue(srlib.validate_manifest(self.m(archive={"swhid": "swh:1:dir:xyz"})))

    def test_workflow_schedules(self):
        wf = 'on:\n  push:\n  schedule:\n    - cron: "17 6 1 * *"\njobs: {}\n'
        self.assertEqual(srlib.workflow_schedules(wf), ["17 6 1 * *"])
        self.assertEqual(srlib.workflow_schedules("on: [push]\njobs: {}\n"), [])


class Status(unittest.TestCase):
    def setUp(self):
        import status
        self.s = status.summarise

    def run_(self, day, concl):
        return {"status": "completed", "conclusion": concl, "run_started_at": day + "T06:17:00Z", "html_url": "u" + day}

    def test_none(self):
        self.assertEqual(self.s([])["state"], "unknown")

    def test_runs(self):
        st = self.s([self.run_("2027-03-01", "success"), self.run_("2027-02-01", "failure")])
        self.assertEqual(st["line"], "still runs as of 2027-03-01")

    def test_broke(self):
        st = self.s([self.run_("2027-03-01", "failure"), self.run_("2027-02-01", "success")])
        self.assertEqual((st["state"], st["line"]), ("broke", "broke on 2027-03-01 (last passed 2027-02-01)"))

    def test_cancelled_ignored(self):
        st = self.s([{"status": "completed", "conclusion": "cancelled"}, self.run_("2027-02-01", "success")])
        self.assertEqual(st["state"], "runs")
