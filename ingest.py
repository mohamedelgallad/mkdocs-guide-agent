"""Load, clean and chunk the MkDocs user guides (deliverables 1 and 2).

Run:  python ingest.py            -> writes data/chunks.json and prints statistics
"""
import json
import re
from pathlib import Path

DOCS_DIR = Path("mkdocs_src/docs/user-guide")
OUT_FILE = Path("data/chunks.json")

MAX_WORDS = 350        # a section longer than this is split into smaller chunks
OVERLAP_PARAGRAPHS = 1  # paragraphs repeated between consecutive pieces of a split section
MIN_WORDS = 8          # sections with less text than this (e.g. an empty heading) are dropped

FENCE = re.compile(r"^\s*(```|~~~)")


# ---------------------------------------------------------------- cleaning ---
def split_code(text):
    """Split markdown into [(is_code, block)] so cleaning never touches code examples."""
    parts, buf, in_code = [], [], False
    for line in text.split("\n"):
        if FENCE.match(line):
            if not in_code:                      # opening fence: flush prose
                parts.append((False, "\n".join(buf))); buf = [line]; in_code = True
            else:                                # closing fence: flush code
                buf.append(line); parts.append((True, "\n".join(buf))); buf = []; in_code = False
            continue
        buf.append(line)
    parts.append((in_code, "\n".join(buf)))
    return parts


def clean_prose(text):
    """Clean the prose (non-code) parts of a markdown file."""
    # reference-style link definitions:  [name]: https://...
    text = re.sub(r"^\s*\[[^\]]+\]:\s*\S+.*$", "", text, flags=re.M)
    # images:  ![alt](url)  ->  alt
    text = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", text)
    # inline links:  [text](url)  ->  text      reference links: [text][ref] -> text
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)
    text = re.sub(r"\[([^\]]+)\]\[[^\]]*\]", r"\1", text)
    text = re.sub(r"(?<!`)\[([^\]\[`]{1,100})\](?![(\[:])", r"\1", text)   # shortcut links: [Theme Developer Guide]
    # bare autolinks:  <https://...>  ->  removed
    text = re.sub(r"<https?://[^>]+>", "", text)
    # HTML tags outside inline code, e.g. the theme-screenshot carousel (<div>, <img>, <button>)
    segments = re.split(r"(`[^`]*`)", text)
    text = "".join(s if s.startswith("`") else re.sub(r"</?[a-zA-Z][^>]*>", "", s) for s in segments)
    # admonitions:  !!! note "Title"  /  ??? tip  ->  "Note: Title"
    text = re.sub(r'^\s*[!?]{3}\+?\s*(\w+)(?:\s+"([^"]*)")?\s*$',
                  lambda m: f"{m.group(1).capitalize()}: {m.group(2) or ''}".strip(), text, flags=re.M)
    # blockquote note markers used in these docs:  "> NOTE:" lines and leading "> "
    text = re.sub(r"^>[ \t]?", "", text, flags=re.M)
    # heading attribute lists:  ## Title { #anchor }
    text = re.sub(r"\s*\{\s*#[^}]*\}", "", text)
    # horizontal rules and repeated blank lines
    text = re.sub(r"^\s*(---+|\*\*\*+)\s*$", "", text, flags=re.M)
    text = re.sub(r"[ \t]+$", "", text, flags=re.M)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text


def clean_markdown(text):
    return "\n".join(block if is_code else clean_prose(block) for is_code, block in split_code(text)).strip()


# ---------------------------------------------------------------- chunking ---
HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


def split_sections(markdown):
    """Split a cleaned file at headings. Returns [(heading_path, body)], skipping '#' inside code."""
    sections, path, body, in_code = [], [], [], False
    for line in markdown.split("\n"):
        if FENCE.match(line):
            in_code = not in_code
        m = None if in_code else HEADING.match(line)
        if m:
            sections.append((list(path), "\n".join(body).strip()))
            level, title = len(m.group(1)), m.group(2).strip()
            path = path[: level - 1] + [title]
            body = []
        else:
            body.append(line)
    sections.append((list(path), "\n".join(body).strip()))
    return [(p, b) for p, b in sections if p or b]


def paragraphs(body):
    """Paragraphs separated by blank lines; a fenced code block always stays in one piece."""
    out, buf, in_code = [], [], False
    for line in body.split("\n"):
        if FENCE.match(line):
            in_code = not in_code
        if not line.strip() and not in_code:
            if buf: out.append("\n".join(buf)); buf = []
        else:
            buf.append(line)
    if buf: out.append("\n".join(buf))
    return out


def split_long(body):
    """Pack paragraphs into pieces of <= MAX_WORDS, repeating the last paragraph as overlap."""
    paras, pieces, cur = paragraphs(body), [], []
    for p in paras:
        if cur and sum(len(x.split()) for x in cur) + len(p.split()) > MAX_WORDS:
            pieces.append("\n\n".join(cur))
            cur = cur[-OVERLAP_PARAGRAPHS:] if OVERLAP_PARAGRAPHS else []
        cur.append(p)
    if cur: pieces.append("\n\n".join(cur))
    return pieces


def chunk_file(path):
    cleaned = clean_markdown(path.read_text(encoding="utf-8"))
    chunks = []
    for heading_path, body in split_sections(cleaned):
        if len(body.split()) < MIN_WORDS:
            continue
        breadcrumb = " > ".join(heading_path) or path.stem
        pieces = split_long(body) if len(body.split()) > MAX_WORDS else [body]
        for i, piece in enumerate(pieces):
            chunks.append({
                "id": f"{path.stem}::{breadcrumb}::{i}",
                "source": f"docs/user-guide/{path.name}",
                "section": breadcrumb,
                # the breadcrumb is part of the embedded text so short sections keep their context,
                # e.g. "Configuration > Project information > copyright"
                "text": f"{breadcrumb}\n\n{piece}",
            })
    return chunks


def build_chunks():
    files = sorted(p for p in DOCS_DIR.glob("*.md") if p.name != "README.md")
    return [c for f in files for c in chunk_file(f)]


if __name__ == "__main__":
    chunks = build_chunks()
    OUT_FILE.parent.mkdir(exist_ok=True)
    OUT_FILE.write_text(json.dumps(chunks, ensure_ascii=False, indent=1), encoding="utf-8")
    sizes = [len(c["text"].split()) for c in chunks]
    print(f"{len(chunks)} chunks from {len({c['source'] for c in chunks})} files | "
          f"words per chunk: min {min(sizes)}, median {sorted(sizes)[len(sizes)//2]}, max {max(sizes)}")
