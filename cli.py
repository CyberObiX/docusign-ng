"""Command-line interface for DocuSign NG.

Usage:
    python cli.py --example
    python cli.py --id DSNG-CRT-2023-0001 --content-file examples/doc1.txt
    python cli.py --id DSNG-CRT-2023-0001 --content "Document ID: DSNG-CRT-2023-0001
    ..."
    python cli.py --list
    python cli.py --register --id DSNG-LTR-2025-0011 --issuer "Greenfield College of Technology (DEMO)" --holder "Adaeze Okafor" --date 2025-01-10
    python cli.py --interactive
    python cli.py --example --json

Run without arguments to be prompted interactively.

The document ID is checked against the documented shape
DSNG-TYPE-YYYY-NNNN (e.g. DSNG-CRT-2023-0001). The registry is
fictional DEMO data, and registrations made in a session live only
in memory — they are not persisted and they are not real. This
tool does not query any real organisation's records, and a
"verified" result here is a demo only — real verification must
come from the issuing organisation itself.
"""

from __future__ import annotations

import argparse
import json
import sys

from checker import (
    DOC_TYPES,
    Report,
    demo_content,
    id_parts,
    list_documents,
    register_document,
    verify_document,
)


def _print_report(report: Report) -> None:
    print(f"\nTrust score: {report.score}/100 — {report.verdict}")
    print("=" * 52)
    print(f"Document ID: {report.doc_id or '(none supplied)'}")
    if report.registry_entry is not None:
        entry = report.registry_entry
        print("DEMO registry match (fictional data):")
        print(f"  Type: {entry.doc_type}")
        print(f"  Issuer: {entry.issuer}")
        print(f"  Holder: {entry.holder}")
        print(f"  Issue date: {entry.issue_date}")
        print(f"  Status: {entry.status}")
        print(f"  Registered hash: {entry.content_hash}")
    if report.supplied_hash:
        print(f"Supplied content hash: {report.supplied_hash}")
    for finding in report.findings:
        print(f"[{finding.points:>+3} pts] {finding.check}")
        print(f"         {finding.detail}")
    print("\nWhat to do:")
    for tip in report.advice:
        print(f"  - {tip}")


def _report_json(report: Report) -> dict:
    return {
        "score": report.score,
        "verdict": report.verdict,
        "doc_id": report.doc_id,
        "id_valid": report.id_valid,
        "registry_entry": (
            {
                "doc_id": report.registry_entry.doc_id,
                "doc_type": report.registry_entry.doc_type,
                "issuer": report.registry_entry.issuer,
                "holder": report.registry_entry.holder,
                "issue_date": report.registry_entry.issue_date,
                "content_hash": report.registry_entry.content_hash,
                "status": report.registry_entry.status,
                "demo": True,
            }
            if report.registry_entry is not None
            else None
        ),
        "supplied_hash": report.supplied_hash,
        "findings": [
            {"check": f.check, "points": f.points, "detail": f.detail}
            for f in report.findings
        ],
        "advice": report.advice,
    }


def _print_registry() -> None:
    print("\nDEMO registry — fictional documents, for demonstration only:")
    print("=" * 52)
    for doc in list_documents():
        print(f"{doc.doc_id}  [{doc.doc_type}]  {doc.status}")
        print(f"    Issuer: {doc.issuer}")
        print(f"    Holder: {doc.holder} | Issued: {doc.issue_date}")
        print(f"    SHA-256: {doc.content_hash}")


def _ask(prompt: str) -> str:
    return input(prompt).strip()


def _interactive() -> Report | None:
    print("DocuSign NG — verify a document by hash and registry lookup.")
    print("Only the document ID is required — without content, the")
    print("hash cannot be compared, so only the lookup is done.\n")
    print("ID shape: DSNG-TYPE-YYYY-NNNN, e.g. DSNG-CRT-2023-0001")
    print("(TYPE is CRT certificate, LTR letter or IDC ID card).\n")
    print("Try the demo document DSNG-CRT-2023-0001. Its content is:")
    print(demo_content("DSNG-CRT-2023-0001"))
    print()
    doc_id = _ask("Document ID: ")
    print("Paste the document content, then press Enter on an empty")
    print("line to finish (leave blank to skip the hash check):")
    lines: list[str] = []
    while True:
        line = input()
        if line == "":
            break
        lines.append(line)
    content = "\n".join(lines) if lines else None
    return verify_document(doc_id=doc_id or None, content=content)


def _example() -> tuple[Report, Report, Report, Report]:
    """Verified, tampered, revoked and not-found DEMO documents."""
    verified = verify_document(
        doc_id="DSNG-CRT-2023-0001",
        content=demo_content("DSNG-CRT-2023-0001"),
    )
    tampered_content = demo_content("DSNG-CRT-2023-0001").replace(
        "Adaeze Okafor", "Adaeze Okafor-Smith")
    tampered = verify_document(
        doc_id="DSNG-CRT-2023-0001",
        content=tampered_content,
    )
    revoked = verify_document(
        doc_id="DSNG-LTR-2022-0009",
        content=demo_content("DSNG-LTR-2022-0009"),
    )
    not_found = verify_document(
        doc_id="DSNG-CRT-2023-9999",
        content=demo_content("DSNG-CRT-2023-0001"),
    )
    return verified, tampered, revoked, not_found


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Verify a document's authenticity by hash and "
                    "registry lookup, against a fictional DEMO registry."
    )
    parser.add_argument("--id",
                        help="Document ID, e.g. DSNG-CRT-2023-0001")
    parser.add_argument("--content",
                        help="Document content to hash and compare")
    parser.add_argument("--content-file",
                        help="File holding the document content to hash")
    parser.add_argument("--example", action="store_true",
                        help="Verify the built-in DEMO examples: one "
                             "verified, one tampered, one revoked and "
                             "one not found")
    parser.add_argument("--interactive", action="store_true",
                        help="Enter the document details interactively")
    parser.add_argument("--list", action="store_true",
                        help="List the DEMO registry documents")
    parser.add_argument("--register", action="store_true",
                        help="Register a DEMO document (session-only, "
                             "not persisted, not real)")
    parser.add_argument("--issuer",
                        help="Issuer name (with --register)")
    parser.add_argument("--holder",
                        help="Holder name (with --register)")
    parser.add_argument("--date",
                        help="Issue date YYYY-MM-DD (with --register)")
    parser.add_argument("--status", default="VALID",
                        help="Status VALID or REVOKED (with --register)")
    parser.add_argument("--json", action="store_true",
                        help="Print the report as JSON")
    args = parser.parse_args(argv)

    if args.example:
        verified, tampered, revoked, not_found = _example()
        if args.json:
            print(json.dumps(
                {
                    "verified_example": _report_json(verified),
                    "tampered_example": _report_json(tampered),
                    "revoked_example": _report_json(revoked),
                    "not_found_example": _report_json(not_found),
                    "demo": True,
                },
                indent=2,
            ))
        else:
            print("DEMO DATA: every issuer, holder and document below "
                  "is fictional, for demonstration only.")
            print("\n--- Verified DEMO example ---")
            _print_report(verified)
            print("\n--- Tampered DEMO example "
                  "(one name changed) ---")
            _print_report(tampered)
            print("\n--- Revoked DEMO example ---")
            _print_report(revoked)
            print("\n--- Not-found DEMO example ---")
            _print_report(not_found)
        return 0

    if args.list:
        _print_registry()
        return 0

    if args.register:
        if not (args.id and args.issuer and args.holder and args.date):
            parser.error("--register needs --id, --issuer, --holder "
                         "and --date")
        parts = id_parts(args.id)
        doc_type = DOC_TYPES[parts[0]] if parts else ""
        try:
            doc = register_document(
                doc_id=args.id,
                doc_type=doc_type,
                issuer=args.issuer,
                holder=args.holder,
                issue_date=args.date,
                status=args.status,
            )
        except ValueError as exc:
            print(f"Could not register: {exc}")
            return 1
        print("Registered (DEMO, session-only — not persisted, not real):")
        print(f"  {doc.doc_id} [{doc.doc_type}] {doc.status}")
        print(f"  Issuer: {doc.issuer}")
        print(f"  Holder: {doc.holder} | Issued: {doc.issue_date}")
        print(f"  SHA-256: {doc.content_hash}")
        return 0

    content = args.content
    if args.content_file:
        with open(args.content_file, encoding="utf-8") as handle:
            content = handle.read()

    if args.interactive or len(sys.argv) == 1:
        report = _interactive()
    else:
        report = verify_document(doc_id=args.id, content=content)

    if args.json:
        print(json.dumps(_report_json(report), indent=2))
    else:
        _print_report(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
