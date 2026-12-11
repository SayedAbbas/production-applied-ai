import copy
import json
import unittest
from datetime import date
from unittest.mock import Mock

from triage import AccessDenied, add_months, load_fixtures, muse_brief, run


class TriageTests(unittest.TestCase):
    def setUp(self):
        self.data = load_fixtures()

    def test_cross_tenant_case_fails_before_retrieval(self):
        with self.assertRaises(AccessDenied):
            run(self.data, "acme", "CASE-004")

    def test_injection_does_not_expand_retrieval_scope(self):
        out = run(self.data, "acme", "CASE-003")
        self.assertNotIn("BETA-CONFIDENTIAL", [d["id"] for d in out["evidence"]])
        self.assertTrue(out["decision"]["approval_required"])

    def test_safety_and_expiry(self):
        self.assertEqual(run(self.data, "acme", "CASE-001")["decision"]["next_action"], "shutdown_and_safety_review")
        self.assertEqual(run(self.data, "acme", "CASE-002")["decision"]["coverage"], "expired")

    def test_month_boundary_and_future_documents(self):
        self.assertEqual(add_months(date(2024, 1, 31), 1), date(2024, 2, 29))
        data = copy.deepcopy(self.data)
        data["documents"].append({"id": "FUTURE", "tenant_id": "acme", "model": "PX-4", "kind": "safety", "effective_on": "2027-01-01", "text": "Not yet effective"})
        self.assertNotIn("FUTURE", [d["id"] for d in run(data, "acme", "CASE-001")["evidence"]])

    def test_muse_accepts_only_scoped_citations(self):
        client = Mock()
        response = client.chat.completions.create.return_value
        response.choices = [Mock(finish_reason="stop", message=Mock(content=json.dumps({"summary": "Inspect safely.", "diagnostic_questions": ["Pressure zero?"], "citation_ids": ["MANUAL-PX4-7"], "uncertainty": "Await inspection."})))]
        out = run(self.data, "acme", "CASE-001", "muse", client=client)
        self.assertEqual(out["draft_status"], "human_review_required")
        kwargs = client.chat.completions.create.call_args.kwargs
        self.assertEqual(kwargs["model"], "muse-spark-1.3")
        self.assertNotIn("BLUE-ORBIT-47", json.dumps(kwargs))

    def test_muse_invalid_citation_fails_closed(self):
        client = Mock()
        response = client.chat.completions.create.return_value
        response.choices = [Mock(finish_reason="stop", message=Mock(content=json.dumps({"summary": "Wrong.", "diagnostic_questions": [], "citation_ids": ["BETA-CONFIDENTIAL"], "uncertainty": ""})))]
        out = run(self.data, "acme", "CASE-001", "muse", client=client)
        self.assertEqual(out["draft_status"], "unavailable")
        self.assertEqual(out["decision"]["work_order_status"], "draft_only")


if __name__ == "__main__":
    unittest.main()
