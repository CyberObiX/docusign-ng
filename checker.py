"""DocuSign NG — core logic for verifying a document's authenticity.

What this tool does:
  1. Validates the *format* of a document ID against the documented
     shape for the demo scheme (DSNG-TYPE-YYYY-NNNN).
  2. Looks the document ID up in a built-in DEMO registry of
     fictional issued documents (letters, ID cards, certificates).
  3. Recomputes the SHA-256 hash of the document content supplied
     and compares it with the hash recorded in the registry.
  4. Reports the registry status of the document (VALID or REVOKED).

How a verdict is reached:
  * hash matches + status VALID   -> VERIFIED
  * hash does NOT match           -> TAMPERED (the content was changed
                                     after the document was registered)
  * hash matches + status REVOKED -> REVOKED (do not trust it)
  * ID not in the registry        -> NOT FOUND (unverifiable here)

What it does NOT do: it never contacts any real school, employer,
government body or registry — there is no public API for that — and
every issuer, holder and document below is fictional DEMO data. A
"verified" result here is a demo only. Real verification must come
from the issuing organisation itself.
"""

from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass, field

# ---------------------------------------------------------------------------
# Data model
# ---------------------------------------------------------------------------


@dataclass
class Finding:
    """One check result (a pass, a warning, or a red flag)."""

    check: str
    points: int
    detail: str


@dataclass
class Document:
    """One fictional issued document in the DEMO registry."""

    doc_id: str  # canonical form, e.g. "DSNG-CRT-2023-0001"
    doc_type: str  # "letter" | "id card" | "certificate"
    issuer: str  # fictional issuer name (DEMO data)
    holder: str  # fictional holder name (DEMO data)
    issue_date: str  # ISO date, e.g. "2023-06-15"
    content_hash: str  # SHA-256 hex of the canonical document content
    status: str  # "VALID" | "REVOKED"


@dataclass
class Report:
    """The full result of verifying one document."""

    score: int  # 0-100, higher = more trustworthy
    verdict: str  # VERIFIED / TAMPERED / REVOKED / NOT FOUND
    doc_id: str  # canonical form of the supplied ID ("" if none)
    id_valid: bool | None  # None = not supplied
    registry_entry: Document | None
    supplied_hash: str  # SHA-256 hex of the content supplied ("" if none)
    findings: list[Finding] = field(default_factory=list)
    advice: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# 1. Document ID format
# ---------------------------------------------------------------------------
# Documented shape for the demo scheme (FORMAT-ONLY check):
#
#     DSNG-TYPE-YYYY-NNNN
#
#   DSNG      - fixed scheme prefix
#   TYPE      - CRT (certificate), LTR (letter) or IDC (ID card)
#   YYYY      - 4-digit year the document was issued
#   NNNN      - 4-digit serial number
#
# Example of a correctly shaped ID: "DSNG-CRT-2023-0001".
#
# Spaces are stripped and letters upper-cased before checking.
# This pattern only checks the SHAPE of the string. An ID that
# matches can still be fake, copied from a real document, or
# invented. Confirm a document with the issuing organisation
# itself — never from the ID alone.

DOC_ID_PATTERN = re.compile(r"^DSNG(CRT|LTR|IDC)\d{4}\d{4}$")

DOC_ID_FORMAT_HELP = (
    "Expected shape: DSNG-TYPE-YYYY-NNNN — TYPE is CRT (certificate), "
    "LTR (letter) or IDC (ID card), then a 4-digit year and a 4-digit "
    "serial (e.g. DSNG-CRT-2023-0001). This is a format-only check; "
    "it does not confirm the document exists or is genuine."
)

DOC_TYPES = {
    "CRT": "certificate",
    "LTR": "letter",
    "IDC": "id card",
}


def normalise_id(value: str | None) -> str:
    """Upper-case and strip hyphens, spaces and surrounding whitespace."""
    return re.sub(r"[\s-]+", "", str(value or "").strip().upper())


def canonical_id(value: str | None) -> str:
    """Return the ID in canonical DSNG-TYPE-YYYY-NNNN form, or "".

    IDs that do not match the documented shape are returned
    upper-cased and stripped, but not reformatted.
    """
    cleaned = normalise_id(value)
    if DOC_ID_PATTERN.match(cleaned):
        return f"{cleaned[:4]}-{cleaned[4:7]}-{cleaned[7:11]}-{cleaned[11:]}"
    return cleaned


def validate_id(value: str | None) -> tuple[bool, str]:
    """Check a document ID against the documented format.

    Returns (is_valid, detail). A blank ID is invalid with a note
    saying none was supplied. This is format-only: a match says
    nothing about whether the document is real.
    """
    cleaned = normalise_id(value)
    if not cleaned:
        return False, "No document ID was supplied."
    if DOC_ID_PATTERN.match(cleaned):
        return True, (
            f"'{canonical_id(value)}' matches the documented "
            "document-ID shape (DSNG-TYPE-YYYY-NNNN). Format alone "
            "does not prove the document was issued."
        )
    return False, (
        f"'{cleaned}' does not match the documented shape. "
        + DOC_ID_FORMAT_HELP
    )


def id_parts(value: str | None) -> tuple[str, int, str] | None:
    """Split a valid-shaped ID into (type code, year, serial).

    Returns None when the ID does not match the documented shape.
    """
    cleaned = normalise_id(value)
    if not DOC_ID_PATTERN.match(cleaned):
        return None
    return cleaned[4:7], int(cleaned[7:11]), cleaned[11:]


# ---------------------------------------------------------------------------
# 2. Hashing
# ---------------------------------------------------------------------------
# The hash is computed over the canonical content of a document:
# one line per field, in a fixed order. Any change to any field —
# a name, a date, a single letter — produces a completely different
# hash, which is exactly what makes tampering detectable. The
# registry stores only the hash, never the full document text.


def canonical_content(doc_id: str, doc_type: str, issuer: str,
                      holder: str, issue_date: str) -> str:
    """Build the canonical content string a hash is computed from."""
    return "\n".join([
        f"Document ID: {canonical_id(doc_id)}",
        f"Type: {doc_type}",
        f"Issuer: {issuer}",
        f"Holder: {holder}",
        f"Issue date: {issue_date}",
    ])


def compute_hash(content: str | None) -> str:
    """Return the SHA-256 hex digest of the supplied content.

    A blank content hashes as the empty string's digest — the
    caller decides whether that is meaningful, not this function.
    """
    return hashlib.sha256((content or "").encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# 3. DEMO document registry (fictional issued documents)
# ---------------------------------------------------------------------------
# *** DEMO DATA — fictional documents for demonstration only. ***
# These documents, issuers and holders do not exist. They were
# invented so the hash-and-registry lookup logic can be
# demonstrated and tested without naming any real school, employer,
# government body or person, and without claiming access to any
# real organisation's records.

def _demo_document(doc_id: str, doc_type: str, issuer: str, holder: str,
                   issue_date: str, status: str = "VALID") -> Document:
    content = canonical_content(doc_id, doc_type, issuer, holder,
                                issue_date)
    return Document(
        doc_id=canonical_id(doc_id),
        doc_type=doc_type,
        issuer=issuer,
        holder=holder,
        issue_date=issue_date,
        content_hash=compute_hash(content),
        status=status,
    )


DEMO_DOCUMENTS: list[Document] = [
    _demo_document(
        "DSNG-CRT-2023-0001", "certificate",
        "Greenfield College of Technology (DEMO)",
        "Adaeze Okafor", "2023-06-15"),
    _demo_document(
        "DSNG-CRT-2022-0002", "certificate",
        "Northbridge Institute of Business (DEMO)",
        "Emeka Eze", "2022-11-20"),
    _demo_document(
        "DSNG-LTR-2024-0003", "letter",
        "Riverbank Health Foundation (DEMO)",
        "Fatima Bello", "2024-02-08"),
    _demo_document(
        "DSNG-IDC-2024-0004", "id card",
        "Westfield College of Computing (DEMO)",
        "Tunde Adeyemi", "2024-01-12"),
    _demo_document(
        "DSNG-CRT-2021-0005", "certificate",
        "Crownfield Vocational Academy (DEMO)",
        "Ngozi Obi", "2021-09-30"),
    _demo_document(
        "DSNG-LTR-2023-0006", "letter",
        "Greenfield College of Technology (DEMO)",
        "Ibrahim Musa", "2023-05-17"),
    _demo_document(
        "DSNG-IDC-2023-0007", "id card",
        "Riverbank Health Foundation (DEMO)",
        "Chiamaka Nwosu", "2023-03-22"),
    _demo_document(
        "DSNG-CRT-2024-0008", "certificate",
        "Northbridge Institute of Business (DEMO)",
        "Daniel Cole", "2024-08-05"),
    _demo_document(
        "DSNG-LTR-2022-0009", "letter",
        "Westfield College of Computing (DEMO)",
        "Amina Yusuf", "2022-12-01", status="REVOKED"),
    _demo_document(
        "DSNG-IDC-2024-0010", "id card",
        "Crownfield Vocational Academy (DEMO)",
        "Olumide Bakare", "2024-04-19"),
]

# The working registry: a copy of the DEMO registry that a session
# can add to. Registrations made here live only in memory for this
# session — they are NOT persisted and they are NOT real.
REGISTRY: dict[str, Document] = {
    normalise_id(doc.doc_id): doc for doc in DEMO_DOCUMENTS
}


def reset_registry() -> None:
    """Restore the registry to the built-in DEMO documents only.

    Used by the test suite so a registration in one test does not
    leak into another.
    """
    REGISTRY.clear()
    REGISTRY.update(
        {normalise_id(doc.doc_id): doc for doc in DEMO_DOCUMENTS})


def list_documents() -> list[Document]:
    """Return every document in the working registry, in ID order."""
    return sorted(REGISTRY.values(), key=lambda doc: doc.doc_id)


def lookup_document(doc_id: str | None) -> Document | None:
    """Find a document in the registry by ID, or None.

    A miss means "not in this small DEMO registry" — it is not
    evidence the document is fake, because no real organisation's
    records are consulted and this demo list holds only ten
    fictional documents.
    """
    cleaned = normalise_id(doc_id)
    if not cleaned:
        return None
    return REGISTRY.get(cleaned)


def register_document(doc_id: str, doc_type: str, issuer: str,
                      holder: str, issue_date: str,
                      status: str = "VALID") -> Document:
    """Register a DEMO document in the session-only registry.

    The hash is computed from the canonical content built from the
    supplied fields. The document is stored in memory only — it is
    NOT persisted to disk and it is NOT a real registration with
    any organisation. Returns the registered Document.

    Raises ValueError for a badly shaped ID, an unknown document
    type, an unknown status, or an ID that is already registered.
    """
    valid, detail = validate_id(doc_id)
    if not valid:
        raise ValueError(detail)
    type_code = id_parts(doc_id)[0]
    expected_type = DOC_TYPES[type_code]
    if doc_type.strip().lower() != expected_type:
        raise ValueError(
            f"Document type '{doc_type}' does not match the type in "
            f"the ID ({type_code} = {expected_type}).")
    if status.strip().upper() not in ("VALID", "REVOKED"):
        raise ValueError(
            f"Status must be VALID or REVOKED, not '{status}'.")
    key = normalise_id(doc_id)
    if key in REGISTRY:
        raise ValueError(
            f"Document {canonical_id(doc_id)} is already in the "
            "registry.")
    content = canonical_content(doc_id, expected_type, issuer, holder,
                                issue_date)
    doc = Document(
        doc_id=canonical_id(doc_id),
        doc_type=expected_type,
        issuer=issuer,
        holder=holder,
        issue_date=issue_date,
        content_hash=compute_hash(content),
        status=status.strip().upper(),
    )
    REGISTRY[key] = doc
    return doc


def demo_content(doc_id: str | None) -> str | None:
    """Return the canonical content of a DEMO registry document.

    Handy for demonstrating verification: paste this content back
    in and the hash matches. Returns None when the ID is not in
    the registry.
    """
    entry = lookup_document(doc_id)
    if entry is None:
        return None
    return canonical_content(entry.doc_id, entry.doc_type, entry.issuer,
                             entry.holder, entry.issue_date)


# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------
# The trust score starts at 50 (neutral — nothing proven either way)
# and each finding moves it up or down. It is capped at 0-100. The
# VERDICT, not the score, is the result that matters: it follows
# directly from the hash comparison and the registry status.
BASE_SCORE = 50

FORMAT_VALID_POINTS = 5
FORMAT_INVALID_POINTS = -25
NO_ID_POINTS = -50
REGISTRY_HIT_POINTS = 10
REGISTRY_MISS_POINTS = -10
HASH_MATCH_POINTS = 30
HASH_MISMATCH_POINTS = -50
STATUS_VALID_POINTS = 10
STATUS_REVOKED_POINTS = -60
NO_CONTENT_POINTS = -40


def verify_document(doc_id: str | None = None,
                    content: str | None = None) -> Report:
    """Verify one document and return a scored Report.

    The document ID is required. The content is the text of the
    document as presented — its SHA-256 hash is recomputed and
    compared with the hash recorded in the DEMO registry. A result
    of VERIFIED here is a demo only — real verification must come
    from the issuing organisation itself.
    """
    findings: list[Finding] = []
    score = BASE_SCORE

    def add(check: str, points: int, detail: str) -> None:
        nonlocal score
        score += points
        findings.append(Finding(check, points, detail))

    supplied_hash = compute_hash(content) if content else ""

    # --- 1. Document ID format --------------------------------------
    id_valid: bool | None = None
    if doc_id and str(doc_id).strip():
        id_valid, detail = validate_id(doc_id)
        if id_valid:
            add("id_format", FORMAT_VALID_POINTS, detail)
        else:
            add("id_format", FORMAT_INVALID_POINTS, detail)
    else:
        add("no_id", NO_ID_POINTS,
            "No document ID was supplied, so nothing can be looked "
            "up. A document with no ID cannot be checked at all — "
            "ask the issuing organisation for the ID.")

    # --- 2. Registry lookup ------------------------------------------
    entry = lookup_document(doc_id) if doc_id else None
    if entry is not None:
        add("registry_hit", REGISTRY_HIT_POINTS,
            f"Document {entry.doc_id} is in the DEMO registry: a "
            f"{entry.doc_type} issued by {entry.issuer} to "
            f"{entry.holder} on {entry.issue_date}, status "
            f"{entry.status}. This is a fictional demo record, not "
            "a real organisation's record.")
    elif doc_id and str(doc_id).strip():
        add("registry_miss", REGISTRY_MISS_POINTS,
            "Not found in the small DEMO registry. That proves "
            "nothing on its own — no real organisation's records "
            "are consulted and this demo list holds only ten "
            "fictional documents. The issuing organisation itself "
            "must confirm it.")

    # --- 3. Hash comparison ------------------------------------------
    verdict = "NOT FOUND"
    if entry is None:
        verdict = "NOT FOUND"
        if content:
            findings.append(Finding(
                "hash_unchecked", 0,
                "The content hash could not be compared with "
                "anything, because the document ID is not in the "
                "DEMO registry. No hash is recorded for it here."))
        else:
            findings.append(Finding(
                "no_content", 0,
                "No document content was supplied, so no hash could "
                "be computed or compared."))
    elif not content:
        add("no_content", NO_CONTENT_POINTS,
            "No document content was supplied, so the hash could "
            "not be recomputed or compared with the registry hash. "
            "Without content, a document cannot be verified — only "
            "looked up.")
        verdict = "NOT FOUND"
    elif supplied_hash == entry.content_hash:
        add("hash_match", HASH_MATCH_POINTS,
            f"The SHA-256 hash of the content supplied "
            f"({supplied_hash[:16]}…) matches the hash recorded in "
            "the DEMO registry. The content is unchanged since it "
            "was registered — in this demo.")
        if entry.status == "VALID":
            add("status_valid", STATUS_VALID_POINTS,
                "The registry status is VALID: the issuing "
                "organisation (fictional, DEMO data) has not revoked "
                "this document.")
            verdict = "VERIFIED"
        else:
            add("status_revoked", STATUS_REVOKED_POINTS,
                "The registry status is REVOKED: the issuing "
                "organisation (fictional, DEMO data) has withdrawn "
                "this document. Do NOT trust it, even though the "
                "content is unchanged.")
            verdict = "REVOKED"
    else:
        add("hash_mismatch", HASH_MISMATCH_POINTS,
            f"The SHA-256 hash of the content supplied "
            f"({supplied_hash[:16]}…) does NOT match the hash "
            f"recorded in the DEMO registry "
            f"({entry.content_hash[:16]}…). The content was changed "
            "after the document was registered — a name, a date, or "
            "even a single letter. Treat this document as TAMPERED.")
        verdict = "TAMPERED"

    score = max(0, min(100, score))
    return Report(
        score=score,
        verdict=verdict,
        doc_id=canonical_id(doc_id),
        id_valid=id_valid,
        registry_entry=entry,
        supplied_hash=supplied_hash,
        findings=findings,
        advice=_advice(verdict),
    )


def _advice(verdict: str) -> list[str]:
    base = [
        "A result here is a DEMO only — this tool has no access to "
        "any real organisation's records. Real verification must "
        "come from the issuing organisation itself: ask it to confirm "
        "the document ID, holder and issue date in writing.",
        "Do not hire, enrol or pay on the strength of this result "
        "alone.",
    ]
    if verdict == "VERIFIED":
        return [
            "The hash matches and the registry status is VALID, but "
            "the data is fictional — confirm the document with the "
            "issuing organisation before relying on it.",
        ] + base
    if verdict == "TAMPERED":
        return [
            "Do NOT accept this document. Its content does not match "
            "what was registered — it was altered after issue, or "
            "the content supplied was typed in wrong. Re-check the "
            "text you pasted, then ask the issuing organisation "
            "whether it issued this document ID.",
            "Keep a copy of the document if you report it.",
        ] + base
    if verdict == "REVOKED":
        return [
            "Do NOT accept this document. It was withdrawn by the "
            "issuing organisation (fictional, DEMO data). Ask the "
            "issuing organisation why it was revoked.",
        ] + base
    return [
        "This document cannot be verified here. It is not in the "
        "small DEMO registry — that proves nothing on its own. Ask "
        "the issuing organisation to confirm it directly, and check "
        "the document ID for typos.",
    ] + base
