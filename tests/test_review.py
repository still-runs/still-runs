"""Offline tests for tools/review.py (no API calls)."""
import json, os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "tools"))
import review  # noqa: E402

REVIEW = {"summary": "s", "claims": [{"claim": "a|b", "backed_by": "lyap 0.421", "status": "contradicted", "note": "n"}],
          "original_comparison": "o", "concerns": [{"severity": "major", "issue": "i"}],
          "questions_for_authors": ["q"], "ai_statement": "missing",
          "recommendation": "revise first", "recommendation_reason": "r"}
META = {"model": "m", "prompt_version": "p", "input_tokens": 1, "output_tokens": 2}


class Review(unittest.TestCase):
    def test_schema_requires_every_field(self):
        schema = json.load(open(review.RUBRIC_PATH))
        self.assertEqual(sorted(schema["required"]), sorted(REVIEW))

    def test_markdown(self):
        md = review.markdown(REVIEW, META, "o/r", "a" * 40)
        self.assertIn("<!-- still-runs-review sha=%s prompt=p -->" % ("a" * 40), md)
        self.assertIn("| ❌ | a/b | lyap 0.421 | n |", md)
        self.assertIn("not a decision", md)

    def test_messages_put_pdf_first(self):
        m = review.build_messages({"files": {"x.md": "t"}, "expected": "e", "pdf": b"%PDF-1", "manifest": {}}, "orig")
        self.assertEqual([p["type"] for p in m[0]["content"]], ["document", "text"])

    def test_prompt_version_is_stable(self):
        self.assertEqual(review.prompt_version(), review.prompt_version())
        self.assertEqual(len(review.prompt_version()), 12)


if __name__ == "__main__":
    unittest.main()
