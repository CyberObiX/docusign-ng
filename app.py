"""Web UI for DocuSign NG (standard library only).

Run:
    python app.py            # serves on http://127.0.0.1:8027
    python app.py --port 8080

Everything runs locally; nothing you enter is sent anywhere. The
registry is fictional DEMO data — this tool does not query any real
organisation's records, and a "verified" result here is a demo
only. Real verification must come from the issuing organisation
itself. Documents registered here live only in memory for this
session; they are not persisted and they are not real.
"""

from __future__ import annotations

import argparse
import html
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from checker import (
    demo_content,
    list_documents,
    register_document,
    verify_document,
)

FORM_HTML = """<!DOCTYPE html>
<html lang="en">
<head><meta charset="utf-8"><title>DocuSign NG — document checker</title>
<style>
body {{ font-family: sans-serif; max-width: 760px; margin: 2em auto; padding: 0 1em; }}
label {{ display: block; margin-top: 1em; font-weight: bold; }}
input[type=text], textarea, select {{ width: 100%; padding: 0.5em; margin-top: 0.25em; }}
textarea {{ height: 7em; font-family: monospace; }}
button {{ margin-top: 1em; padding: 0.6em 1.2em; font-size: 1em; }}
.score {{ font-size: 1.4em; font-weight: bold; }}
li {{ margin-bottom: 0.5em; }}
.demo {{ background: #fff3cd; border: 1px solid #e6c200; padding: 0.75em; }}
table {{ border-collapse: collapse; width: 100%; margin-top: 1em; }}
th, td {{ border: 1px solid #ccc; padding: 0.4em; text-align: left; font-size: 0.9em; }}
</style></head>
<body>
<h1>DocuSign NG</h1>
<p>Verify a document's authenticity by hash and registry lookup: the
SHA-256 hash of the document content is recomputed and compared
with the hash recorded in the registry, and the registry status is
checked. Everything runs on this computer — nothing you enter
leaves it.</p>
<p class="demo"><b>DEMO DATA:</b> every issuer, holder and document
in the registry below is fictional, for demonstration only. This
tool does <b>not</b> query any real organisation's records, and a
"verified" result here is a demo only. Real verification must come
from the issuing organisation itself.</p>
<h2>Verify a document</h2>
<form method="post" action="/">
  <label>Document ID (required)
    <input type="text" name="doc_id" value="{doc_id}"></label>
  <p><small>Shape: DSNG-TYPE-YYYY-NNNN — TYPE is CRT (certificate),
  LTR (letter) or IDC (ID card), e.g. DSNG-CRT-2023-0001. Try the
  demo document DSNG-CRT-2023-0001 with the content shown below.
  Change one letter and watch the verdict flip to TAMPERED.</small></p>
  <label>Document content (paste the text to hash and compare)
    <textarea name="content">{content}</textarea></label>
  <button type="submit">Verify this document</button>
</form>
{result}
<h2>Register a DEMO document</h2>
<p><small>Session-only: registrations live in memory while this
server runs. They are not saved and they are not real.</small></p>
<form method="post" action="/register">
  <label>Document ID
    <input type="text" name="reg_id" value=""></label>
  <label>Issuer
    <input type="text" name="reg_issuer" value=""></label>
  <label>Holder
    <input type="text" name="reg_holder" value=""></label>
  <label>Issue date (YYYY-MM-DD)
    <input type="text" name="reg_date" value=""></label>
  <button type="submit">Register demo document</button>
</form>
{register_result}
<h2>DEMO registry</h2>
<p><small>Fictional documents, for demonstration only. Click a
document ID to load its content into the verify form.</small></p>
<table>
<tr><th>Document ID</th><th>Type</th><th>Issuer</th><th>Holder</th>
<th>Issued</th><th>Status</th></tr>
{registry_rows}
</table>
</body></html>
"""

RESULT_HTML = """<hr>
<p class="score">Trust score: {score}/100 — {verdict}</p>
{entry}
<p><small>Supplied content hash: {supplied_hash}</small></p>
<ul>{findings}</ul>
<h2>What to do</h2>
<ul>{advice}</ul>
"""

ENTRY_HTML = """<p><b>DEMO registry match (fictional data):</b> {doc_id} is a
{doc_type} issued by {issuer} to {holder} on {issue_date}, status
{status}. Registered hash: {content_hash}</p>
"""


def _render_result(report) -> str:
    entry = ""
    if report.registry_entry is not None:
        e = report.registry_entry
        entry = ENTRY_HTML.format(
            doc_id=html.escape(e.doc_id),
            doc_type=html.escape(e.doc_type),
            issuer=html.escape(e.issuer),
            holder=html.escape(e.holder),
            issue_date=html.escape(e.issue_date),
            status=html.escape(e.status),
            content_hash=html.escape(e.content_hash),
        )
    findings = "".join(
        f"<li><b>[{f.points:+d} pts] {html.escape(f.check)}</b> — "
        f"{html.escape(f.detail)}</li>"
        for f in report.findings
    )
    advice = "".join(f"<li>{html.escape(a)}</li>" for a in report.advice)
    return RESULT_HTML.format(
        score=report.score,
        verdict=html.escape(report.verdict),
        entry=entry,
        supplied_hash=html.escape(report.supplied_hash or "(none)"),
        findings=findings,
        advice=advice,
    )


def _registry_rows() -> str:
    rows = []
    for doc in list_documents():
        rows.append(
            "<tr><td><a href=\"/?doc_id={id}\">{id}</a></td>"
            "<td>{type}</td><td>{issuer}</td><td>{holder}</td>"
            "<td>{date}</td><td>{status}</td></tr>".format(
                id=html.escape(doc.doc_id),
                type=html.escape(doc.doc_type),
                issuer=html.escape(doc.issuer),
                holder=html.escape(doc.holder),
                date=html.escape(doc.issue_date),
                status=html.escape(doc.status),
            )
        )
    return "".join(rows)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _send(self, body: str) -> None:
        data = body.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _page(self, doc_id="", content="", result="",
              register_result="") -> str:
        return FORM_HTML.format(
            doc_id=html.escape(doc_id),
            content=html.escape(content),
            result=result,
            register_result=register_result,
            registry_rows=_registry_rows(),
        )

    def do_GET(self) -> None:  # noqa: N802 - http.server naming
        parsed = urllib.parse.urlparse(self.path)
        query = urllib.parse.parse_qs(parsed.query)
        doc_id = query.get("doc_id", [""])[0]
        content = demo_content(doc_id) if doc_id else ""
        self._send(self._page(doc_id=doc_id, content=content or ""))

    def do_POST(self) -> None:  # noqa: N802 - http.server naming
        length = int(self.headers.get("Content-Length", 0))
        fields = urllib.parse.parse_qs(
            self.rfile.read(length).decode("utf-8", "replace"))

        def get(name: str) -> str:
            return fields.get(name, [""])[0].strip()

        if self.path == "/register":
            from checker import DOC_TYPES, id_parts
            parts = id_parts(get("reg_id"))
            doc_type = DOC_TYPES[parts[0]] if parts else ""
            try:
                doc = register_document(
                    doc_id=get("reg_id"),
                    doc_type=doc_type,
                    issuer=get("reg_issuer"),
                    holder=get("reg_holder"),
                    issue_date=get("reg_date"),
                )
                register_result = (
                    f"<hr><p><b>Registered (DEMO, session-only):</b> "
                    f"{html.escape(doc.doc_id)} — "
                    f"{html.escape(doc.holder)}, "
                    f"{html.escape(doc.issue_date)}. SHA-256: "
                    f"{html.escape(doc.content_hash)}</p>")
            except ValueError as exc:
                register_result = (
                    f"<hr><p><b>Could not register:</b> "
                    f"{html.escape(str(exc))}</p>")
            self._send(self._page(register_result=register_result))
            return

        report = verify_document(
            doc_id=get("doc_id") or None,
            content=get("content") or None,
        )
        self._send(self._page(
            doc_id=get("doc_id"),
            content=get("content"),
            result=_render_result(report),
        ))


def main() -> None:
    parser = argparse.ArgumentParser(description="DocuSign NG web UI")
    parser.add_argument("--port", type=int, default=8027)
    parser.add_argument("--host", default="127.0.0.1")
    args = parser.parse_args()
    server = ThreadingHTTPServer((args.host, args.port), Handler)
    print(f"Serving on http://{args.host}:{args.port} — press Ctrl+C to stop")
    server.serve_forever()


if __name__ == "__main__":
    main()
