"""Tests for DocuSign NG."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from checker import (  # noqa: E402
    DEMO_DOCUMENTS,
    canonical_content,
    canonical_id,
    compute_hash,
    demo_content,
    id_parts,
    list_documents,
    lookup_document,
    register_document,
    reset_registry,
    validate_id,
    verify_document,
)


def verified_case(**overrides):
    """A fully matching DEMO document to build on."""
    case = {
        "doc_id": "DSNG-CRT-2023-0001",
        "content": demo_content("DSNG-CRT-2023-0001"),
    }
    case.update(overrides)
    return case


class TestIdFormat(unittest.TestCase):
    def test_valid_format_certificate(self):
        valid, _ = validate_id("DSNG-CRT-2023-0001")
        self.assertTrue(valid)

    def test_valid_format_letter(self):
        valid, _ = validate_id("DSNG-LTR-2024-0003")
        self.assertTrue(valid)

    def test_valid_format_id_card(self):
        valid, _ = validate_id("DSNG-IDC-2024-0004")
        self.assertTrue(valid)

    def test_valid_format_lowercase_is_accepted(self):
        valid, _ = validate_id("dsng-crt-2023-0001")
        self.assertTrue(valid)

    def test_valid_format_without_hyphens(self):
        valid, _ = validate_id("DSNGCRT20230001")
        self.assertTrue(valid)

    def test_valid_format_with_spaces(self):
        valid, _ = validate_id("  DSNG - CRT - 2023 - 0001  ")
        self.assertTrue(valid)

    def test_invalid_format_wrong_prefix(self):
        valid, _ = validate_id("XXXX-CRT-2023-0001")
        self.assertFalse(valid)

    def test_invalid_format_unknown_type(self):
        valid, _ = validate_id("DSNG-XYZ-2023-0001")
        self.assertFalse(valid)

    def test_invalid_format_three_digit_year(self):
        valid, _ = validate_id("DSNG-CRT-023-0001")
        self.assertFalse(valid)

    def test_invalid_format_three_digit_serial(self):
        valid, _ = validate_id("DSNG-CRT-2023-001")
        self.assertFalse(valid)

    def test_invalid_format_empty(self):
        valid, note = validate_id("")
        self.assertFalse(valid)
        self.assertIn("No document ID", note)

    def test_canonical_id(self):
        self.assertEqual(canonical_id("dsngcrt20230001"),
                         "DSNG-CRT-2023-0001")

    def test_id_parts(self):
        self.assertEqual(id_parts("DSNG-CRT-2023-0001"),
                         ("CRT", 2023, "0001"))

    def test_id_parts_invalid_returns_none(self):
        self.assertIsNone(id_parts("not-an-id"))


class TestHashing(unittest.TestCase):
    def test_compute_hash_known_value(self):
        self.assertEqual(
            compute_hash("test"),
            "9f86d081884c7d659a2feaa0c55ad015a3bf4f1b2b0b822cd15d6c15b0f00a08")

    def test_compute_hash_is_sha256_hex(self):
        digest = compute_hash("some document text")
        self.assertEqual(len(digest), 64)
        self.assertTrue(all(c in "0123456789abcdef" for c in digest))

    def test_compute_hash_empty_content(self):
        self.assertEqual(
            compute_hash(""),
            "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855")

    def test_hash_changes_with_one_letter(self):
        self.assertNotEqual(compute_hash("Adaeze Okafor"),
                            compute_hash("Adaeze Okafor-Smith"))

    def test_canonical_content_has_fixed_shape(self):
        content = canonical_content(
            "DSNG-CRT-2023-0001", "certificate",
            "Greenfield College of Technology (DEMO)",
            "Adaeze Okafor", "2023-06-15")
        self.assertIn("Document ID: DSNG-CRT-2023-0001", content)
        self.assertIn("Holder: Adaeze Okafor", content)

    def test_demo_content_hash_matches_registry(self):
        entry = lookup_document("DSNG-CRT-2023-0001")
        self.assertEqual(
            compute_hash(demo_content("DSNG-CRT-2023-0001")),
            entry.content_hash)

    def test_demo_content_unknown_id_returns_none(self):
        self.assertIsNone(demo_content("DSNG-CRT-2023-9999"))


class TestRegistryLookup(unittest.TestCase):
    def test_known_document_found(self):
        entry = lookup_document("DSNG-CRT-2023-0001")
        self.assertIsNotNone(entry)
        self.assertEqual(entry.holder, "Adaeze Okafor")
        self.assertEqual(entry.doc_type, "certificate")
        self.assertEqual(entry.status, "VALID")

    def test_lookup_ignores_case_and_hyphens(self):
        entry = lookup_document("dsngcrt20230001")
        self.assertIsNotNone(entry)
        self.assertEqual(entry.holder, "Adaeze Okafor")

    def test_unknown_document_not_found(self):
        self.assertIsNone(lookup_document("DSNG-CRT-2023-9999"))

    def test_registry_holds_ten_demo_documents(self):
        self.assertEqual(len(DEMO_DOCUMENTS), 10)

    def test_registry_covers_all_three_types(self):
        types = {doc.doc_type for doc in DEMO_DOCUMENTS}
        self.assertEqual(types, {"certificate", "letter", "id card"})

    def test_all_demo_documents_are_fictional(self):
        for doc in DEMO_DOCUMENTS:
            self.assertIn("(DEMO)", doc.issuer)

    def test_registry_has_one_revoked_document(self):
        revoked = [d for d in DEMO_DOCUMENTS if d.status == "REVOKED"]
        self.assertEqual(len(revoked), 1)
        self.assertEqual(revoked[0].doc_id, "DSNG-LTR-2022-0009")

    def test_list_documents_sorted_by_id(self):
        ids = [doc.doc_id for doc in list_documents()]
        self.assertEqual(ids, sorted(ids))


class TestRegistration(unittest.TestCase):
    def setUp(self):
        reset_registry()

    def tearDown(self):
        reset_registry()

    def test_register_new_document(self):
        doc = register_document(
            "DSNG-LTR-2025-0011", "letter",
            "Greenfield College of Technology (DEMO)",
            "Adaeze Okafor", "2025-01-10")
        self.assertEqual(doc.status, "VALID")
        self.assertEqual(doc.doc_type, "letter")
        self.assertIsNotNone(lookup_document("DSNG-LTR-2025-0011"))
        report = verify_document(
            doc_id="DSNG-LTR-2025-0011",
            content=demo_content("DSNG-LTR-2025-0011"))
        self.assertEqual(report.verdict, "VERIFIED")

    def test_registered_document_is_session_only(self):
        register_document(
            "DSNG-LTR-2025-0011", "letter",
            "Greenfield College of Technology (DEMO)",
            "Adaeze Okafor", "2025-01-10")
        self.assertEqual(len(list_documents()), 11)
        reset_registry()
        self.assertEqual(len(list_documents()), 10)
        self.assertIsNone(lookup_document("DSNG-LTR-2025-0011"))

    def test_register_duplicate_id_rejected(self):
        with self.assertRaises(ValueError):
            register_document(
                "DSNG-CRT-2023-0001", "certificate",
                "Greenfield College of Technology (DEMO)",
                "Adaeze Okafor", "2023-06-15")

    def test_register_bad_id_rejected(self):
        with self.assertRaises(ValueError):
            register_document(
                "BAD-ID", "letter",
                "Greenfield College of Technology (DEMO)",
                "Adaeze Okafor", "2025-01-10")

    def test_register_wrong_type_for_id_rejected(self):
        with self.assertRaises(ValueError):
            register_document(
                "DSNG-LTR-2025-0011", "certificate",
                "Greenfield College of Technology (DEMO)",
                "Adaeze Okafor", "2025-01-10")

    def test_register_bad_status_rejected(self):
        with self.assertRaises(ValueError):
            register_document(
                "DSNG-LTR-2025-0011", "letter",
                "Greenfield College of Technology (DEMO)",
                "Adaeze Okafor", "2025-01-10", status="PENDING")

    def test_register_revoked_document(self):
        doc = register_document(
            "DSNG-IDC-2025-0012", "id card",
            "Crownfield Vocational Academy (DEMO)",
            "Olumide Bakare", "2025-02-01", status="REVOKED")
        self.assertEqual(doc.status, "REVOKED")
        report = verify_document(
            doc_id="DSNG-IDC-2025-0012",
            content=demo_content("DSNG-IDC-2025-0012"))
        self.assertEqual(report.verdict, "REVOKED")


class TestVerification(unittest.TestCase):
    def test_verified_demo_document(self):
        report = verify_document(**verified_case())
        self.assertEqual(report.score, 100)
        self.assertEqual(report.verdict, "VERIFIED")
        self.assertTrue(report.id_valid)
        self.assertIsNotNone(report.registry_entry)
        self.assertTrue(report.supplied_hash)

    def test_tampered_demo_document(self):
        tampered = demo_content("DSNG-CRT-2023-0001").replace(
            "Adaeze Okafor", "Adaeze Okafor-Smith")
        report = verify_document(
            doc_id="DSNG-CRT-2023-0001", content=tampered)
        self.assertEqual(report.verdict, "TAMPERED")
        self.assertEqual(report.score, 15)
        checks = {f.check for f in report.findings}
        self.assertIn("hash_mismatch", checks)
        self.assertIn("registry_hit", checks)

    def test_tampered_by_single_letter(self):
        tampered = demo_content("DSNG-CRT-2023-0001").replace(
            "2023-06-15", "2023-06-16")
        report = verify_document(
            doc_id="DSNG-CRT-2023-0001", content=tampered)
        self.assertEqual(report.verdict, "TAMPERED")

    def test_revoked_demo_document(self):
        report = verify_document(
            doc_id="DSNG-LTR-2022-0009",
            content=demo_content("DSNG-LTR-2022-0009"))
        self.assertEqual(report.verdict, "REVOKED")
        self.assertEqual(report.score, 35)
        checks = {f.check for f in report.findings}
        self.assertIn("hash_match", checks)
        self.assertIn("status_revoked", checks)

    def test_not_found_demo_document(self):
        report = verify_document(
            doc_id="DSNG-CRT-2023-9999",
            content=demo_content("DSNG-CRT-2023-0001"))
        self.assertEqual(report.verdict, "NOT FOUND")
        self.assertEqual(report.score, 45)
        checks = {f.check for f in report.findings}
        self.assertIn("registry_miss", checks)
        self.assertIn("hash_unchecked", checks)

    def test_empty_input_scores_zero(self):
        report = verify_document()
        self.assertEqual(report.score, 0)
        self.assertEqual(report.verdict, "NOT FOUND")
        self.assertFalse(report.id_valid)
        checks = {f.check for f in report.findings}
        self.assertIn("no_id", checks)

    def test_no_content_only_lookup(self):
        report = verify_document(doc_id="DSNG-CRT-2023-0001")
        self.assertEqual(report.verdict, "NOT FOUND")
        self.assertEqual(report.score, 25)
        checks = {f.check for f in report.findings}
        self.assertIn("no_content", checks)
        self.assertIn("registry_hit", checks)

    def test_invalid_format_loses_points(self):
        report = verify_document(doc_id="BAD-ID", content="anything")
        checks = {f.check for f in report.findings}
        self.assertIn("id_format", checks)
        self.assertFalse(report.id_valid)
        self.assertEqual(report.verdict, "NOT FOUND")

    def test_score_never_below_zero(self):
        report = verify_document(doc_id="ZZ-2099-999999")
        self.assertGreaterEqual(report.score, 0)

    def test_score_never_above_100(self):
        report = verify_document(**verified_case())
        self.assertLessEqual(report.score, 100)

    def test_every_finding_has_a_detail(self):
        report = verify_document(**verified_case())
        for finding in report.findings:
            self.assertTrue(finding.detail)
            self.assertTrue(finding.check)

    def test_advice_always_present(self):
        for case in (verified_case(),
                     {"doc_id": "DSNG-CRT-2023-9999"},
                     {}):
            report = verify_document(**case)
            self.assertTrue(report.advice)
            self.assertTrue(any("DEMO" in tip
                                or "issuing organisation" in tip
                                for tip in report.advice))

    def test_supplied_hash_recorded_on_report(self):
        report = verify_document(**verified_case())
        self.assertEqual(
            report.supplied_hash,
            compute_hash(demo_content("DSNG-CRT-2023-0001")))


if __name__ == "__main__":
    unittest.main()
