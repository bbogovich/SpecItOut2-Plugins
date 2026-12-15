"""lifecycle_sources — `sio source add|ingest` (P44, P65): verbatim source records, text extraction from Markdown, docx,
pptx, xlsx and iWork files. Split out of lifecycle.py, which re-exports every name here."""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

from lifecycle import env, find_project  # the helpers stay in lifecycle.py


# ---------------------------------------------------------------------------
# sources (P44, P65)
# ---------------------------------------------------------------------------

def next_n(d: Path, prefix: str) -> int:
    return 1 + max([int(m.group(1)) for p in d.glob(f"{prefix}-*") if (m := re.match(rf"{prefix}-(\d+)", p.name))] or [0])


def write_source(d: Path, title: str, text: str, extra: str = "") -> tuple[str, Path]:
    n = next_n(d, "SRC")
    p = d / f"SRC-{n}.md"
    p.write_text(f"---\nid: SRC-{n}\ntitle: {json.dumps(title)}\nrecorded: {dt.date.today().isoformat()}\n{extra}---\n\n"
                 + "\n".join("> " + ln if ln.strip() else ">" for ln in text.strip().splitlines()) + "\n")
    return f"SRC-{n}", p


IMAGE_EXT = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".heic", ".tif", ".tiff", ".bmp")
IWORK_EXT = (".pages", ".key", ".numbers")
IWORK_APP = {".pages": "Pages", ".key": "Keynote", ".numbers": "Numbers"}


def _xml_paras(xml: str, tag: str) -> list[str]:
    import html
    out = []
    for p in re.findall(rf"<{tag}:p[ >].*?</{tag}:p>", xml, re.S):
        txt = "".join(re.findall(rf"<{tag}:t[^>]*>([^<]*)</{tag}:t>", p))
        if txt.strip():
            head = re.search(r'<w:pStyle w:val="(?:Heading|Title)(\d?)"', p) if tag == "w" else None
            out.append(("#" * (int(head.group(1) or 1) + 1) + " " if head else "") + html.unescape(txt))
    return out


def _xlsx(z) -> str:
    """Each sheet as a Markdown table (shared strings resolved, formulas' cached values)."""
    import html
    shared = []
    if "xl/sharedStrings.xml" in z.namelist():
        for si in re.findall(r"<si>(.*?)</si>", z.read("xl/sharedStrings.xml").decode(), re.S):
            shared.append(html.unescape("".join(re.findall(r"<t[^>]*>([^<]*)</t>", si))))
    attrs = lambda tag: dict(re.findall(r'([\w:]+)="([^"]*)"', tag))
    sheets = [attrs(t) for t in re.findall(r"<sheet\b[^>]*>", z.read("xl/workbook.xml").decode())]
    names = {x.get("name"): x.get("r:id") for x in sheets}
    rels = {x.get("Id"): x.get("Target", "") for x in map(attrs, re.findall(r"<Relationship\b[^>]*>", z.read("xl/_rels/workbook.xml.rels").decode()))}
    out = []
    for name, rid in names.items():
        target = rels.get(rid, "")
        path = "xl/" + target.lstrip("/").removeprefix("xl/")
        if path not in z.namelist():
            continue
        rows = []
        for row in re.findall(r"<row[^>]*>(.*?)</row>", z.read(path).decode(), re.S):
            cells = []
            for attrs, body in re.findall(r"<c([^>]*)>(.*?)</c>", row, re.S):
                v = re.search(r"<v>([^<]*)</v>", body) or re.search(r"<t[^>]*>([^<]*)</t>", body)
                val = html.unescape(v.group(1)) if v else ""
                if 't="s"' in attrs and val.isdigit() and int(val) < len(shared):
                    val = shared[int(val)]
                cells.append(val.replace("|", "\\|").replace("\n", " "))
            if any(c.strip() for c in cells):
                rows.append(cells)
        if rows:
            w = max(len(r) for r in rows)
            rows = [r + [""] * (w - len(r)) for r in rows]
            out.append(f"## Sheet {name}\n\n| " + " | ".join(rows[0]) + " |\n|" + "---|" * w + "\n"
                       + "\n".join("| " + " | ".join(r) + " |" for r in rows[1:]))
    return "\n\n".join(out)


def extract(f: Path) -> str | None:
    """Text of a document, standard library only: Markdown, text and HTML; DOCX paragraphs (headings kept);
    PPTX slide by slide with speaker notes; XLSX sheets as tables; SVG text. None for what an agent reads
    itself (PDF, images) and for Apple iWork files: those are kept as assets."""
    import html
    import zipfile
    ext = f.suffix.lower()
    if ext in (".md", ".markdown", ".txt"):
        return f.read_text()
    if ext in (".html", ".htm"):
        t = re.sub(r"<(script|style)\b.*?</\1>", "", f.read_text(errors="replace"), flags=re.S | re.I)
        t = re.sub(r"</(p|div|li|h\d|tr|br)\s*>|<br\s*/?>", "\n", t, flags=re.I)
        return html.unescape(re.sub(r"[ \t]+", " ", re.sub(r"<[^>]+>", "", t))).strip()
    if ext == ".svg":
        t = f.read_text(errors="replace")
        bits = [html.unescape(re.sub(r"<[^>]+>", "", x)).strip()
                for x in re.findall(r"<(?:title|desc|text)\b[^>]*>(.*?)</(?:title|desc|text)>", t, re.S)]
        return "SVG text (the drawing itself is the asset):\n\n" + "\n".join(b for b in bits if b) if any(bits) else None
    if ext not in (".docx", ".pptx", ".xlsx"):
        return None
    with zipfile.ZipFile(f) as z:
        if ext == ".docx":
            return "\n\n".join(_xml_paras(z.read("word/document.xml").decode(), "w"))
        if ext == ".xlsx":
            return _xlsx(z)
        names = sorted((n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)), key=lambda n: int(re.findall(r"\d+", n)[-1]))
        parts = []
        for n in names:
            k = re.findall(r"\d+", n)[-1]
            parts.append(f"## Slide {k}\n\n" + "\n".join(_xml_paras(z.read(n).decode(), "a")))
            rel = f"ppt/slides/_rels/slide{k}.xml.rels"
            if rel in z.namelist():
                media = re.findall(r'Target="\.\./media/([^"]+)"', z.read(rel).decode())
                if media:
                    parts.append("Images: " + ", ".join(media))
            note = f"ppt/notesSlides/notesSlide{k}.xml"
            if note in z.namelist():
                parts.append("Notes: " + " ".join(_xml_paras(z.read(note).decode(), "a")))
        return "\n\n".join(parts)


def office_media(f: Path, dest: Path) -> list[str]:
    """Images embedded in a DOCX, PPTX or XLSX (a brief's mockups and screenshots), copied out for the agent."""
    import zipfile
    if f.suffix.lower() not in (".docx", ".pptx", ".xlsx"):
        return []
    out = []
    with zipfile.ZipFile(f) as z:
        for n in z.namelist():
            if re.match(r"(word|ppt|xl)/media/[^/]+$", n) and n.lower().endswith(IMAGE_EXT + (".svg", ".emf", ".wmf")):
                dest.mkdir(parents=True, exist_ok=True)
                (dest / Path(n).name).write_bytes(z.read(n))
                out.append(Path(n).name)
    return sorted(out)


def iwork_assets(f: Path, d: Path, n: int, convert: bool) -> tuple[str, list[str]]:
    """An Apple Pages, Keynote or Numbers document (a package folder or a zip). Its body is not readable without
    the app, so keep what is: the embedded preview PDF or images; with --convert, ask the app (macOS) to export a PDF."""
    import zipfile
    kept = []
    out = d / "assets" / f"SRC-{n}"
    out.mkdir(parents=True, exist_ok=True)
    if convert and sys.platform == "darwin":
        pdf = out / f"{f.stem}.pdf"
        app = IWORK_APP[f.suffix.lower()]
        script = (f'tell application "{app}"\nset d to open POSIX file "{f}"\n'
                  f'export d to POSIX file "{pdf}" as PDF\nclose d saving no\nend tell')
        r = subprocess.run(["osascript", "-e", script], capture_output=True, text=True, timeout=300)
        if r.returncode == 0 and pdf.exists():
            kept.append(pdf.name)
    if not kept:
        entries = {}
        if f.is_dir():
            entries = {p.relative_to(f).as_posix(): p.read_bytes() for p in f.rglob("*")
                       if p.is_file() and re.search(r"(?i)(preview[^/]*\.(pdf|jpe?g|png)|QuickLook/[^/]+\.(pdf|jpe?g|png))$", p.as_posix())}
        elif zipfile.is_zipfile(f):
            with zipfile.ZipFile(f) as z:
                entries = {k: z.read(k) for k in z.namelist()
                           if re.search(r"(?i)(preview[^/]*\.(pdf|jpe?g|png)|QuickLook/[^/]+\.(pdf|jpe?g|png))$", k)}
        for k, data in sorted(entries.items()):
            (out / Path(k).name).write_bytes(data)
            kept.append(Path(k).name)
    note = (f"Apple {IWORK_APP[f.suffix.lower()]} document {f.name}. Kept in assets/SRC-{n}/: {', '.join(kept) or 'nothing readable'}. "
            + ("" if any(k.endswith(".pdf") for k in kept) and len(kept) == 1 else
               "Its text is not readable without the app: read the preview, and ask for a PDF or DOCX export (or rerun with --convert) "
               "when the preview does not show everything."))
    return note, kept


def source_dir(proj: Path, tier: str | None) -> Path:
    """Where this repository keeps its sources: the named tier's, else the definition's, else the first tier held here."""
    here = {proj.resolve()}
    wt = (json.loads((proj / ".specitout" / "sdd.json").read_text()).get("docs") or {}).get("worktree")
    if wt:                             # a prototype keeps its document tiers on the docs worktree (VibeItOut)
        here.add((proj / wt).resolve())
    tiers = {k: v for k, v in env(proj)["tiers"].items() if v.get("source") and Path(v["repository"]).resolve() in here}
    if tier and tier not in tiers:
        raise SystemExit(f"--tier {tier}: this repository holds {', '.join(tiers) or 'no document tier'}")
    if not tiers:
        raise SystemExit("this repository holds no document tier; ingest in the definition or design repository")
    t = tiers.get(tier or "definition") or next(iter(tiers.values()))
    return Path(t["repository"]) / (t.get("source") or "definition/") / "sources"


def cmd_source(a) -> None:
    proj = find_project()
    d = source_dir(proj, a.tier)
    d.mkdir(parents=True, exist_ok=True)
    if a.op == "add":
        if not a.title:
            raise SystemExit("source add needs --title")
        sid, p = write_source(d, a.title, a.text if a.text is not None else Path(a.file[0]).read_text())
        print(json.dumps({"source": sid, "path": str(p)}))
        return
    files = [Path(f).expanduser().resolve() for f in a.file or []]
    if not files or any(not (f.is_file() or (f.is_dir() and f.suffix.lower() in IWORK_EXT)) for f in files):
        raise SystemExit("source ingest needs --file for each document, and each must exist")
    made = []
    for f in files:
        n = next_n(d, "SRC")
        ext = f.suffix.lower()
        extra = []
        if ext in IWORK_EXT:
            text, extra = iwork_assets(f, d, n, a.convert)
        else:
            text = extract(f)
            if text is None or ext == ".svg":     # kept as an asset; cited by page or slide (SRC-n#p4)
                (d / "assets").mkdir(exist_ok=True)
                shutil.copy2(f, d / "assets" / f"SRC-{n}{ext}")
                kind = "image" if ext in IMAGE_EXT + (".svg",) else "document"
                note = (f"Asset: assets/SRC-{n}{ext} (from {f.name}), an {kind}. Read it directly; cite "
                        + ("regions as SRC-{n}#<what it shows>" if kind == "image" else f"pages as SRC-{n}#p<n>") + ".")
                text = note if text is None else note + "\n\n" + text
            extra = office_media(f, d / "assets" / f"SRC-{n}")
            if extra:
                text += f"\n\nEmbedded images (assets/SRC-{n}/): " + ", ".join(extra)
        sid, p = write_source(d, f.stem if len(files) > 1 or not a.title else a.title, text, f"file: {json.dumps(f.name)}\n")
        made.append({"source": sid, "path": str(p), "text": not text.startswith(("Asset:", "Apple ")), "images": extra})
    n = next_n(d, "ING")
    ing = d / f"ING-{n}.md"
    ing.write_text(f"---\nid: ING-{n}\ntitle: {json.dumps(a.title or files[0].stem)}\nrecorded: {dt.date.today().isoformat()}\n"
                   f"sources: [{', '.join(m['source'] for m in made)}]\nstatus: pending\n"
                   + (f"issue: {a.issue}\n" if a.issue else "") + "---\n\n"
                   "Candidates (features, change requests, use cases, design items and changes to existing ones, questions) "
                   "are proposed by `ingest-analyst` on the batch's issue; the owner accepts or rejects each definition "
                   "candidate and the designer each design candidate.\n")
    print(json.dumps({"batch": f"ING-{n}", "path": str(ing), "sources": made}, indent=1))
