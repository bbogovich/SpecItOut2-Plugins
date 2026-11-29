"""EPUB reader: metadata, the NCX (or EPUB 3 nav) table of contents, and each ToC entry's own text.

Standard library only. The spine documents are read in order into one text stream; every element id is
recorded at its offset, so a ToC entry `file.html#anchor` maps to a position and an entry's own text runs
from its position to the next entry's. Entries whose anchor is missing start at their file.
"""
from __future__ import annotations

import bisect
import posixpath
import re
import zipfile
from html.parser import HTMLParser
from urllib.parse import unquote
from xml.etree import ElementTree as ET

BLOCK = {"p", "div", "br", "li", "tr", "h1", "h2", "h3", "h4", "h5", "h6", "pre", "blockquote",
         "section", "article", "table", "dd", "dt", "figcaption", "header", "footer", "aside"}
SKIP = {"script", "style", "head", "title"}


class _Text(HTMLParser):
    """Collects text and the offset of every id; `base` is the offset of this document in the stream."""

    def __init__(self, base: int):
        super().__init__(convert_charrefs=True)
        self.base, self.parts, self.size, self.ids, self.skip, self.pre = base, [], 0, {}, 0, 0

    def handle_starttag(self, tag, attrs):
        for k, v in attrs:
            if k in ("id", "name") and v and v not in self.ids:
                self.ids[v] = self.base + self.size
        if tag in SKIP:
            self.skip += 1
        if tag == "pre":
            self.pre += 1
        if tag in BLOCK:
            self._add("\n")

    def handle_endtag(self, tag):
        if tag in SKIP and self.skip:
            self.skip -= 1
        if tag == "pre" and self.pre:
            self.pre -= 1
        if tag in BLOCK:
            self._add("\n")

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag in SKIP and self.skip:
            self.skip -= 1

    def handle_data(self, data):
        if self.skip:
            return
        self._add(data if self.pre else re.sub(r"\s+", " ", data))

    def _add(self, s):
        if s:
            self.parts.append(s)
            self.size += len(s)


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def _read_xml(z: zipfile.ZipFile, name: str):
    return ET.fromstring(z.read(name))


def read_epub(path: str) -> dict:
    """{title, author, entries: [{title, depth, text}]} in ToC order; raises on an unreadable file."""
    with zipfile.ZipFile(path) as z:
        names = set(z.namelist())
        if "META-INF/encryption.xml" in names:
            raise ValueError("encrypted (META-INF/encryption.xml)")
        container = _read_xml(z, "META-INF/container.xml")
        opf_path = next(el.get("full-path") for el in container.iter() if _local(el.tag) == "rootfile")
        opf_dir = posixpath.dirname(opf_path)
        opf = _read_xml(z, opf_path)
        meta = {"title": "", "author": ""}
        manifest, spine, ncx_id, nav_href = {}, [], None, None
        for el in opf.iter():
            t = _local(el.tag)
            if t == "title" and not meta["title"]:
                meta["title"] = " ".join((el.text or "").split())
            elif t == "creator" and not meta["author"]:
                meta["author"] = " ".join((el.text or "").split())
            elif t == "item":
                href = posixpath.normpath(posixpath.join(opf_dir, unquote(el.get("href", ""))))
                manifest[el.get("id")] = href
                if "nav" in (el.get("properties") or "").split():
                    nav_href = href
            elif t == "spine":
                ncx_id = el.get("toc")
            elif t == "itemref":
                spine.append(el.get("idref"))
        # text stream over the spine
        offsets, ids, parts, size = {}, {}, [], 0
        for idref in spine:
            href = manifest.get(idref)
            if not href or href not in names or href in offsets:
                continue
            offsets[href] = size
            p = _Text(size)
            try:
                p.feed(z.read(href).decode("utf-8", "replace"))
                p.close()
            except Exception:
                pass
            for k, v in p.ids.items():
                ids[(href, k)] = v
            parts.extend(p.parts)
            size += p.size
            parts.append("\n\n")
            size += 2
        stream = "".join(parts)
        # table of contents
        flat = []
        ncx = manifest.get(ncx_id) if ncx_id else next((h for h in manifest.values() if h.endswith(".ncx")), None)
        if ncx and ncx in names:
            root = _read_xml(z, ncx)
            base = posixpath.dirname(ncx)

            def walk(el, depth):
                for np in el:
                    if _local(np.tag) != "navPoint":
                        continue
                    label = src = ""
                    for c in np:
                        if _local(c.tag) == "navLabel":
                            label = " ".join("".join(c.itertext()).split())
                        elif _local(c.tag) == "content":
                            src = c.get("src", "")
                    flat.append((label, depth, base, src))
                    walk(np, depth + 1)

            for el in root.iter():
                if _local(el.tag) == "navMap":
                    walk(el, 0)
                    break
        elif nav_href and nav_href in names:
            root = _read_xml(z, nav_href)
            base = posixpath.dirname(nav_href)

            def walk_ol(ol, depth):
                for li in ol:
                    if _local(li.tag) != "li":
                        continue
                    a = next((c for c in li.iter() if _local(c.tag) in ("a", "span")), None)
                    if a is not None:
                        flat.append((" ".join("".join(a.itertext()).split()), depth, base, a.get("href", "")))
                    for c in li:
                        if _local(c.tag) == "ol":
                            walk_ol(c, depth + 1)

            for nav in root.iter():
                if _local(nav.tag) == "nav" and "toc" in (nav.get("{http://www.idpf.org/2007/ops}type") or "toc"):
                    for c in nav:
                        if _local(c.tag) == "ol":
                            walk_ol(c, 0)
                    break
        # positions
        located = []
        for label, depth, base, src in flat:
            file, _, frag = unquote(src).partition("#")
            href = posixpath.normpath(posixpath.join(base, file)) if file else None
            pos = ids.get((href, frag)) if frag else None
            if pos is None:
                pos = offsets.get(href)
            located.append({"title": label or "(untitled)", "depth": depth, "pos": pos})
        if not located:
            located = [{"title": meta["title"] or posixpath.basename(path), "depth": 0, "pos": 0}]
        known = sorted({e["pos"] for e in located if e["pos"] is not None} | {len(stream)})
        owner = {}                      # entries sharing a position: the last one (usually the deepest) owns the text
        for i, e in enumerate(located):
            if e["pos"] is not None:
                owner[e["pos"]] = i
        for i, e in enumerate(located):
            if e["pos"] is None or owner[e["pos"]] != i:
                e["text"] = ""
                continue
            nxt = known[bisect.bisect_right(known, e["pos"])] if e["pos"] < len(stream) else len(stream)
            e["text"] = _clean(stream[e["pos"]:nxt])
        # text before the first entry (cover, front matter) is dropped; nothing references it
        return {"title": meta["title"], "author": meta["author"], "entries": located}


def _clean(s: str) -> str:
    s = re.sub(r"[ \t ]+", " ", s)
    s = re.sub(r" *\n *", "\n", s)
    return re.sub(r"\n{3,}", "\n\n", s).strip()
