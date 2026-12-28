# DocuSign NG

A small tool that verifies a document's authenticity by hash and
registry lookup — before an employer hires, a school enrols, or
anyone pays on the strength of it.

> **DocuSign NG is unrelated to DocuSign, Inc.** The name here is
> a local document-verification concept for this portfolio project.
> It uses no DocuSign, Inc. branding, software or service.

## The problem

Letters, IDs and certificates are faked with a printer. A forged
document can look convincing: the right paper, the right seal, a
plausible reference number. The check that catches a forgery is
not the look of the paper — it is whether the document matches
what the issuer recorded when it was issued. If the issuer kept a
hash of the document's content and a registry of what it issued,
then any change to the content — a name, a date, a single letter —
produces a different hash, and the forgery is caught.

This tool demonstrates exactly that: recompute the SHA-256 hash of
the document content supplied, look the document ID up in a
registry, compare the hashes, and check the registry status.

## What it checks

| Check | Why it matters |
| --- | --- |
| Document ID format | Must match the documented shape `DSNG-TYPE-YYYY-NNNN` — TYPE is CRT (certificate), LTR (letter) or IDC (ID card), then a 4-digit year and 4-digit serial (e.g. `DSNG-CRT-2023-0001`) |
| DEMO registry lookup | Looks the ID up in a small built-in list of fictional issued documents |
| SHA-256 hash comparison | Recomputes the hash of the content supplied and compares it with the hash recorded in the registry |
| Registry status | A document whose hash matches but whose status is REVOKED must not be trusted |

Verdicts: **VERIFIED** (hash matches, status VALID), **TAMPERED**
(hash does not match — the content was changed after issue),
**REVOKED** (hash matches, status REVOKED — do not trust it),
**NOT FOUND** (ID not in the registry, or no content supplied to
hash — unverifiable here). Scores run 0–100 alongside the verdict;
the verdict, not the score, is the result that matters.

## Install

No dependencies — Python 3.10+ standard library only.

```bash
git clone https://github.com/CyberObiX/docusign-ng.git
cd docusign-ng
```

## Run

**Command line — the built-in DEMO examples (verified, tampered,
revoked, not found):**

```bash
python cli.py --example
```

**Command line — verify your own document:**

```bash
python cli.py --id DSNG-CRT-2023-0001 --content-file examples/doc1.txt
```

**Command line — list the DEMO registry:**

```bash
python cli.py --list
```

**Command line — register a DEMO document (session-only, not
persisted, not real):**

```bash
python cli.py --register --id DSNG-LTR-2025-0011 --issuer "Greenfield College of Technology (DEMO)" --holder "Adaeze Okafor" --date 2025-01-10
```

**Command line — interactive (prompts for everything):**

```bash
python cli.py
```

**Command line — JSON output:**

```bash
python cli.py --example --json
```

**Web UI:**

```bash
python app.py
# open http://127.0.0.1:8027
```

## Example

```bash
$ python cli.py --example

DEMO DATA: every issuer, holder and document below is fictional,
for demonstration only.

--- Verified DEMO example ---

Trust score: 100/100 — VERIFIED
====================================================
Document ID: DSNG-CRT-2023-0001
DEMO registry match (fictional data):
  Type: certificate
  Issuer: Greenfield College of Technology (DEMO)
  Holder: Adaeze Okafor
  Issue date: 2023-06-15
  Status: VALID
  Registered hash: 66f5803aab09e9c69e2ef8e88c8b5ecad1e0b3c47166ca4609caa84810da8b6b
Supplied content hash: 66f5803aab09e9c69e2ef8e88c8b5ecad1e0b3c47166ca4609caa84810da8b6b
[ +5 pts] id_format
         'DSNG-CRT-2023-0001' matches the documented document-ID
         shape (DSNG-TYPE-YYYY-NNNN). Format alone does not prove
         the document was issued.
[+10 pts] registry_hit
         Document DSNG-CRT-2023-0001 is in the DEMO registry: a
         certificate issued by Greenfield College of Technology
         (DEMO) to Adaeze Okafor on 2023-06-15, status VALID.
[+30 pts] hash_match
         The SHA-256 hash of the content supplied matches the hash
         recorded in the DEMO registry. The content is unchanged
         since it was registered — in this demo.
[+10 pts] status_valid
         The registry status is VALID: the issuing organisation
         (fictional, DEMO data) has not revoked this document.

What to do:
  - The hash matches and the registry status is VALID, but the data
    is fictional — confirm the document with the issuing
    organisation before relying on it.
  - A result here is a DEMO only — this tool has no access to any
    real organisation's records. Real verification must come from
    the issuing organisation itself: ask it to confirm the document
    ID, holder and issue date in writing.
  - Do not hire, enrol or pay on the strength of this result alone.
```

Change one letter in the content and the verdict flips:

```bash
--- Tampered DEMO example (one name changed) ---

Trust score: 15/100 — TAMPERED
====================================================
Document ID: DSNG-CRT-2023-0001
[+5 pts] id_format
         'DSNG-CRT-2023-0001' matches the documented document-ID
         shape (DSNG-TYPE-YYYY-NNNN).
[+10 pts] registry_hit
         Document DSNG-CRT-2023-0001 is in the DEMO registry…
[-50 pts] hash_mismatch
         The SHA-256 hash of the content supplied does NOT match
         the hash recorded in the DEMO registry. The content was
         changed after the document was registered — a name, a
         date, or even a single letter. Treat this document as
         TAMPERED.

What to do:
  - Do NOT accept this document. Its content does not match what
    was registered — it was altered after issue, or the content
    supplied was typed in wrong.
```

All issuer names, holder names, document IDs, dates and hashes in
the examples are fictional DEMO data. No real school, employer,
government body, person or organisation is named anywhere in this
project.

## The DEMO data

Ten fictional documents in the DEMO registry (all issuers labelled
DEMO), covering the three document types:

| Document ID | Type | Issuer | Holder | Issued | Status |
| --- | --- | --- | --- | --- | --- |
| DSNG-CRT-2023-0001 | certificate | Greenfield College of Technology (DEMO) | Adaeze Okafor | 2023-06-15 | VALID |
| DSNG-CRT-2022-0002 | certificate | Northbridge Institute of Business (DEMO) | Emeka Eze | 2022-11-20 | VALID |
| DSNG-LTR-2024-0003 | letter | Riverbank Health Foundation (DEMO) | Fatima Bello | 2024-02-08 | VALID |
| DSNG-IDC-2024-0004 | id card | Westfield College of Computing (DEMO) | Tunde Adeyemi | 2024-01-12 | VALID |
| DSNG-CRT-2021-0005 | certificate | Crownfield Vocational Academy (DEMO) | Ngozi Obi | 2021-09-30 | VALID |
| DSNG-LTR-2023-0006 | letter | Greenfield College of Technology (DEMO) | Ibrahim Musa | 2023-05-17 | VALID |
| DSNG-IDC-2023-0007 | id card | Riverbank Health Foundation (DEMO) | Chiamaka Nwosu | 2023-03-22 | VALID |
| DSNG-CRT-2024-0008 | certificate | Northbridge Institute of Business (DEMO) | Daniel Cole | 2024-08-05 | VALID |
| DSNG-LTR-2022-0009 | letter | Westfield College of Computing (DEMO) | Amina Yusuf | 2022-12-01 | REVOKED |
| DSNG-IDC-2024-0010 | id card | Crownfield Vocational Academy (DEMO) | Olumide Bakare | 2024-04-19 | VALID |

A document ID not in this list is reported as "not found —
unverifiable here": the list holds only ten fictional entries, and
no real organisation's records are consulted.

The hash is computed over the canonical content of a document:
one line per field, in a fixed order (document ID, type, issuer,
holder, issue date). Any change to any field produces a
completely different SHA-256 hash, which is what makes tampering
detectable.

## Project structure

```
docusign-ng/
├── checker.py             # checks engine (all logic lives here)
├── cli.py                 # command-line interface
├── app.py                 # web UI (stdlib http.server, port 8027)
├── tests/
│   └── test_checker.py
├── requirements.txt       # empty — standard library only
├── LICENSE
└── README.md
```

## Tests

```bash
python -m unittest discover -s tests -v
```

49 tests, covering ID format (valid/invalid), SHA-256 hashing
(known values, one-letter changes), registry lookup, verification
(verified, tampered, revoked, not found, no content, empty input),
session-only registration (including duplicate, bad ID, wrong
type and bad status rejections), and advice always being present.

## What this cannot do

- **It does not query any real organisation's records.** There is
  no public API for verifying a document against a school,
  employer or government body's records, so this tool cannot
  confirm that an organisation actually issued a document. It only
  checks the document against a small fictional list held inside
  the project.
- **All issuers, holders and documents are fictional DEMO data.**
  The four issuers and ten documents were invented for this
  project so the hash-and-registry logic can be demonstrated and
  tested. A document not being in this list proves nothing — the
  list holds only ten fictional entries — and a document that *is*
  in the list is a fictional record, not a real one.
- **A "verified" result here is a demo only.** A matching hash and
  a VALID status only prove the content supplied is consistent
  with the fictional demo data. A VALID verdict here proves
  nothing about a real document. Real verification must come from
  the issuing organisation itself.
- **It cannot check the physical document.** Only the issuer can
  confirm the paper, seal, signature and security features. A
  document that verifies here can still be a forgery — a
  counterfeiter who copies a real document's content byte for byte
  produces the same hash — and one that fails here can still be
  genuine with a typo in the content supplied.
- **Registrations are session-only, not real.** A document
  registered through the CLI or the web UI lives only in memory
  while that session runs. It is not saved, it is not sent
  anywhere, and it is not a registration with any organisation.
- **It names no real organisation.** No real school, employer,
  government body, person or organisation is named anywhere in
  this project, and no real entity is accused of issuing fake
  documents. This project is unrelated to DocuSign, Inc.

## Notes and limits

- The document-ID shape validated here (`DSNG-TYPE-YYYY-NNNN`) is
  a documented shape invented for this demo scheme. Real
  organisations use many different numbering schemes, so an ID
  that fails this pattern is "unrecognised format for this
  scheme", not "definitely fake".
- The trust score starts at 50 (neutral — nothing proven either
  way) and each finding moves it up or down: valid format +5,
  registry hit +10, hash match +30, valid status +10; invalid
  format −25, not in registry −10, hash mismatch −50, revoked
  status −60, no content −40. The score is capped at 0–100. The
  verdict follows directly from the hash comparison and the
  registry status, not from the score.
- The registry stores only the SHA-256 hash of a document's
  canonical content, never the full document text — the same
  approach a real registry would use, so the content itself never
  has to be stored or shared.
- Everything runs locally. Nothing you enter is sent anywhere.

## License

MIT — see [LICENSE](LICENSE).
