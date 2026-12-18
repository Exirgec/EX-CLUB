"""EXIR-EXCLUB-VALUES-001 v0.1.3: structural receipt checker only.
No authorization, no network, no verification of evidence authenticity.
Run: python standards/check_values.py --self-test
     python standards/check_values.py receipt.json
"""
import json
import sys
import unittest

IDS = {f"V{i:02}" for i in range(1, 10)}
FIELDS = ("method", "observed", "evidence_ref", "reviewer", "date")

def check(receipt):
    if not isinstance(receipt, dict) or not all(isinstance(receipt.get(k), str) and receipt[k].strip() for k in ("product", "version", "artifact")):
        return "HOLD"
    if receipt.get("standard") != "EXIR-EXCLUB-VALUES-001@0.1.3":
        return "HOLD"
    rows = receipt.get("criteria")
    if not isinstance(rows, list) or any(not isinstance(r, dict) for r in rows):
        return "HOLD"
    ids = [r.get("id") for r in rows]
    if any(not isinstance(i, str) for i in ids) or len(ids) != 9 or set(ids) != IDS:
        return "HOLD"
    if any(r.get("result") == "FAIL" for r in rows):
        return "FAIL"
    if any(r.get("result") != "PASS" or not all(isinstance(r.get(k), str) and r[k].strip() for k in FIELDS) for r in rows):
        return "HOLD"
    return "STRUCTURE_COMPLETE_REVIEW_REQUIRED"

def fixture():
    return {"product": "synthetic-demo", "version": "0.0.0", "artifact": "synthetic-only",
            "standard": "EXIR-EXCLUB-VALUES-001@0.1.3",
            "criteria": [{"id": i, "result": "PASS", "method": "synthetic", "observed": "synthetic",
                          "evidence_ref": "synthetic", "reviewer": "synthetic", "date": "2026-12-18"} for i in sorted(IDS)]}

class ReceiptTests(unittest.TestCase):
    def test_complete_never_authorizes(self):
        self.assertEqual(check(fixture()), "STRUCTURE_COMPLETE_REVIEW_REQUIRED")
    def test_missing(self):
        r = fixture(); r["criteria"].pop()
        self.assertEqual(check(r), "HOLD")
    def test_duplicate(self):
        r = fixture(); r["criteria"][1]["id"] = "V01"
        self.assertEqual(check(r), "HOLD")
    def test_fail(self):
        r = fixture(); r["criteria"][0]["result"] = "FAIL"
        self.assertEqual(check(r), "FAIL")
    def test_empty_evidence(self):
        r = fixture(); r["criteria"][0]["evidence_ref"] = ""
        self.assertEqual(check(r), "HOLD")
    def test_explicit_hold(self):
        r = fixture(); r["criteria"][0]["result"] = "HOLD"
        self.assertEqual(check(r), "HOLD")
    def test_wrong_version(self):
        r = fixture(); r["standard"] = "old"
        self.assertEqual(check(r), "HOLD")
    def test_malformed(self):
        r = fixture(); r["criteria"][0]["id"] = []
        self.assertEqual(check(r), "HOLD")

if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        unittest.main(argv=[sys.argv[0]])
    elif len(sys.argv) == 2:
        try:
            with open(sys.argv[1], encoding="utf-8") as file:
                result = check(json.load(file))
        except (OSError, ValueError):
            result = "HOLD"
        print(result)
        sys.exit(0 if result == "STRUCTURE_COMPLETE_REVIEW_REQUIRED" else 1)
    else:
        sys.exit("Usage: check_values.py --self-test | receipt.json")
