"""PDF reader through the `ref-pdf` helper (PDFKit): outline entries and their page-range text.

An outline entry's own text runs from its page to the page before the next entry's (an entry that shares
its start page with the next one gets that page too, since PDF outlines resolve only to pages). A PDF
without an outline is split into fixed page windows, titled by page range.
"""
from __future__ import annotations

import json
import os
import subprocess

WINDOW = 8          # pages per section when the PDF has no outline


def helper_path() -> str:
    return os.environ.get("SIO_REF_PDF") or os.path.expanduser("~/.specitout/bin/ref-pdf")


def read_pdf(path: str, timeout: int = 300) -> dict:
    exe = helper_path()
    if not os.path.exists(exe):
        raise RuntimeError(f"PDF helper not installed ({exe}); run SIO-Vault/scripts/setup_ref.sh")
    p = subprocess.run([exe, path], capture_output=True, timeout=timeout)
    try:
        data = json.loads(p.stdout or b"{}")
    except ValueError:
        raise RuntimeError(f"ref-pdf: unreadable output (status {p.returncode})")
    if data.get("error"):
        raise RuntimeError(data["error"])
    return entries_from(data)


def entries_from(data: dict) -> dict:
    pages = [t or "" for t in data.get("text") or []]
    n = len(pages)
    if not any(t.strip() for t in pages):
        raise RuntimeError("no text layer (needs OCR)")
    outline = [o for o in data.get("outline") or [] if 0 <= o.get("page", -1) < n]
    entries = []
    if outline:
        starts = [o["page"] for o in outline]
        for i, o in enumerate(outline):
            nxt = next((s for s in starts[i + 1:] if s > o["page"]), None)
            same_next = i + 1 < len(starts) and starts[i + 1] == o["page"]
            end = o["page"] if same_next else (nxt - 1 if nxt is not None else n - 1)
            text = "" if same_next else "\n".join(pages[o["page"]:end + 1])
            entries.append({"title": " ".join((o.get("title") or "").split()) or "(untitled)",
                            "depth": int(o.get("depth") or 0), "page": o["page"] + 1, "text": text.strip()})
        if starts[0] > 0:            # front matter before the first entry
            entries.insert(0, {"title": "Front matter", "depth": 0, "page": 1,
                               "text": "\n".join(pages[:starts[0]]).strip()})
    else:
        for a in range(0, n, WINDOW):
            b = min(n, a + WINDOW)
            entries.append({"title": f"Pages {a + 1}-{b}", "depth": 0, "page": a + 1,
                            "text": "\n".join(pages[a:b]).strip()})
    return {"title": "", "author": "", "entries": entries, "pages": n, "outline": bool(outline)}
