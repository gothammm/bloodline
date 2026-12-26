#!/usr/bin/env python3
"""Build the documentation: docs/pages/*.md -> docs/site/. Standard library only.

Pass a prefix when the site does not live at the root of its host: docs/build.py /bloodline

A code fence that names a region is filled from tested code:

    ```blood hello
    ```                      copies `// docs: hello` ... `// docs: end` from examples/guide or examples/api
    ```blood @path/file.blood
    ```                      copies a whole file
"""
import html
import json
import re
import shutil
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent
ROOT = DOCS.parent
SITE = DOCS / "site"
SAMPLES = ["guide", "api"]
PREFIX = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else ""
REPO = "https://github.com/gothammm/bloodline"

NAV = [
    ("Learn", ["start", "api", "routing", "handlers", "layers"]),
    ("Build", ["sessions", "files", "live", "typescript", "testing"]),
    ("Run", ["settings", "database", "processes", "workers", "operations", "limits", "upgrading"]),
    ("Example", ["tasks"]),
]
ORDER = [slug for _, slugs in NAV for slug in slugs]


# ── tested code ──

def load_regions():
    regions = {}
    for path in sorted(p for d in SAMPLES for p in (ROOT / "examples" / d).glob("*.blood")):
        name, lines = None, []
        for line in path.read_text().splitlines():
            marker = re.fullmatch(r"\s*// docs: (\S+)", line)
            if not marker:
                lines.append(line)
            elif marker[1] == "end":
                regions[name] = ("\n".join(lines).strip("\n"), path.relative_to(ROOT))
                name = None
            else:
                if name or marker[1] in regions:
                    sys.exit(f"{path}: region {marker[1]!r} is nested or repeated")
                name, lines = marker[1], []
        if name:
            sys.exit(f"{path}: region {name!r} has no end")
    return regions


REGIONS = load_regions()
USED = set()


def fill(source):
    if source.startswith("@"):
        path = ROOT / source[1:]
        return path.read_text().strip("\n"), source[1:]
    if source not in REGIONS:
        sys.exit(f"no region named {source!r} in examples/")
    USED.add(source)
    code, path = REGIONS[source]
    return code, str(path)


# ── highlighting ──

WORDS = {
    "blood": "namespace pub priv fn struct enum service layer bundle const let if else match for in while loop return "
             "fail catch try move mut view provide needs fails test assert defer fork scope is from true false break continue",
    "ts": "export function return const async await if throw new true false undefined",
    "js": "await const return true false",
    "sh": "export curl blood",
}
TOKEN = {
    "blood": r'(?P<c>//[^\n]*)|(?P<s>"(?:\\.|[^"\\])*")|(?P<a>@[\w.]+)|(?P<n>\b\d[\d_]*\b)|(?P<t>\b[A-Z]\w*)|(?P<w>(?<!\.)\b[a-z_]\w*\b)',
    "ts": r'(?P<c>//[^\n]*)|(?P<s>"[^"\n]*"|`[^`]*`)|(?P<n>\b\d+\b)|(?P<w>\b[a-zA-Z_]\w*\b)',
    "sh": r"(?P<c>(?m:^#[^\n]*))|(?P<s>\"[^\"]*\"|'[^']*')|(?P<w>\b[a-z]+\b)",
    "json": r'(?P<s>"(?:\\.|[^"\\])*")|(?P<n>\b\d+\b)',
}
TOKEN["js"] = TOKEN["ts"]


def highlight(code, lang):
    if lang not in TOKEN:
        return html.escape(code)
    words, out, at = set(WORDS.get(lang, "").split()), [], 0
    for m in re.finditer(TOKEN[lang], code):
        kind, text = m.lastgroup, html.escape(m[0])
        out.append(html.escape(code[at:m.start()]))
        if kind == "w":
            out.append(f'<span class="k">{text}</span>' if m[0] in words else text)
        else:
            out.append(f'<span class="{kind}">{text}</span>')
        at = m.end()
    return "".join(out) + html.escape(code[at:])


# ── markdown ──

def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", re.sub(r"[`*]", "", text).lower()).strip("-")


def inline(text):
    parts = re.split(r"(`[^`]+`)", text)
    for i, part in enumerate(parts):
        if i % 2:
            # Short names stay on one line; long ones may wrap.
            short = ' class="short"' if len(part) <= 20 else ""
            parts[i] = f"<code{short}>{html.escape(part[1:-1])}</code>"
            continue
        part = html.escape(part, quote=False)
        part = re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", part)
        parts[i] = part
    joined = "".join(parts)
    joined = re.sub(r"\[(.+?)\]\(([^)\s]+)\)", lambda m: f'<a href="{link(m[2])}">{m[1]}</a>', joined)
    return re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", joined)


LINKS = []


def link(target):
    if re.match(r"https?:", target):
        return target
    LINKS.append(target.removeprefix("/") or "index")
    return target


def code_block(info, body):
    lang, _, source = info.partition(" ")
    caption = source
    if lang == "blood" and source:
        body, caption = fill(source)
    if caption.endswith(".blood"):
        lang = "blood"
    head = f'<figcaption>{html.escape(caption)}</figcaption>' if caption else ""
    return f'<figure class="code">{head}<pre tabindex="0"><code>{highlight(body, lang)}</code></pre></figure>'


def cells(row):
    return [c.strip() for c in row.strip().strip("|").split("|")]


def render(text):
    lines, out, toc, anchors, i = text.splitlines(), [], [], [], 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            i += 1
        elif line.startswith("```"):
            end = lines.index("```", i + 1)
            out.append(code_block(line[3:].strip(), "\n".join(lines[i + 1:end])))
            i = end + 1
        elif line.startswith("## "):
            title, anchor = line[3:], slugify(line[3:])
            toc.append((anchor, title))
            out.append(f'<h2 id="{anchor}"><a href="#{anchor}">{inline(title)}</a></h2>')
            i += 1
        elif line.startswith("### "):
            title = line[4:]
            out.append(f'<h3 id="{slugify(title)}">{inline(title)}</h3>')
            anchors.append(slugify(title))
            i += 1
        elif line.startswith("|"):
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(cells(lines[i]))
                i += 1
            head = "".join(f'<th scope="col">{inline(c)}</th>' for c in rows[0])
            body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows[2:])
            out.append(f'<div class="table" tabindex="0"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>')
        elif line.startswith("- "):
            items = []
            while i < len(lines) and lines[i].startswith("- "):
                items.append(f"<li>{inline(lines[i][2:])}</li>")
                i += 1
            out.append(f"<ul>{''.join(items)}</ul>")
        elif line.startswith("1. "):
            items = []
            while i < len(lines) and re.match(r"\d+\. ", lines[i]):
                items.append(f"<li>{inline(lines[i].partition(' ')[2])}</li>")
                i += 1
            out.append(f"<ol>{''.join(items)}</ol>")
        elif re.match(r"#|\* |\d+\. |\s", line):
            sys.exit(f"no support for this line in a page: {line!r}")
        elif line.startswith("> "):
            out.append(f'<p class="note">{inline(line[2:])}</p>')
            i += 1
        else:
            block = []
            while i < len(lines) and lines[i].strip():
                block.append(lines[i])
                i += 1
            joined = "\n".join(block)
            out.append(joined if joined.startswith("<") else f"<p>{inline(joined)}</p>")
    return "\n".join(out), toc, anchors


# ── pages ──

def load(slug):
    head, _, body = (DOCS / "pages" / f"{slug}.md").read_text().partition("\n\n")
    meta = dict(line.split(": ", 1) for line in head.splitlines())
    return meta["title"], meta["lead"], body


def nav(current):
    # Links start with / because the 404 page is served at any depth.
    out = []
    for group, slugs in NAV:
        items = []
        for slug in slugs:
            name = load(slug)[0].removeprefix(f"{group}: ")
            here = ' aria-current="page"' if slug == current else ""
            items.append(f'<li><a href="/{slug}"{here}>{html.escape(name[0].upper() + name[1:])}</a></li>')
        out.append(f'<p>{group}</p><ul aria-label="{group}">{"".join(items)}</ul>')
    out.append(f'<p>Project</p><ul aria-label="Project"><li><a href="{REPO}">Source on GitHub</a></li></ul>')
    return "".join(out)


def pager(slug):
    if slug not in ORDER:
        return ""
    i, out = ORDER.index(slug), []
    if i > 0:
        out.append(f'<a rel="prev" href="/{ORDER[i - 1]}"><span>Previous</span>{html.escape(load(ORDER[i - 1])[0])}</a>')
    if i + 1 < len(ORDER):
        out.append(f'<a rel="next" href="/{ORDER[i + 1]}"><span>Next</span>{html.escape(load(ORDER[i + 1])[0])}</a>')
    return f'<nav class="pager" aria-label="More pages">{"".join(out)}</nav>'


def page(slug, title, lead, body, toc):
    name = "Bloodline" if slug == "index" else f"{title} · Bloodline"
    aside = ""
    if len(toc) > 1 and slug != "index":
        items = "".join(f'<li><a href="#{a}">{inline(t)}</a></li>' for a, t in toc)
        aside = f'<nav class="toc" aria-label="On this page"><p>On this page</p><ul>{items}</ul></nav>'
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(name)}</title>
<meta name="description" content="{html.escape(lead)}">
<link rel="icon" href="/icon.svg" type="image/svg+xml">
<link rel="stylesheet" href="/style.css">
<script src="/site.js"></script>
</head>
<body class="{'home' if slug == 'index' else 'doc'}">
<a class="skip" href="#main">Skip to content</a>
<header class="bar">
<a class="brand" href="/"><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M5 3v9a7 7 0 0 0 14 0V3"/><circle cx="12" cy="19" r="2.5"/></svg>Bloodline</a>
<div class="search"><input id="search" type="search" placeholder="Search" aria-label="Search the docs" aria-keyshortcuts="/" autocomplete="off"><ol id="results" hidden></ol></div>
<button id="theme" type="button">Theme</button>
<button id="menu" type="button" popovertarget="nav">Menu</button>
</header>
<div class="frame">
<nav class="side" id="nav" popover aria-label="Documentation">{nav(slug)}</nav>
<main id="main">
<h1>{html.escape(title)}</h1>
<p class="lead">{inline(lead)}</p>
{body}
{pager(slug)}
</main>
{aside}
</div>
</body>
</html>
"""


def at_prefix(text):
    """Root-relative links, moved under the prefix. Code samples escape their quotes, so none match."""
    return re.sub(r'\b(href|src)="/', rf'\1="{PREFIX}/', text)


def count_tests():
    sources = [p for d in ["packages/core", "packages/server", "packages/settings", "packages/db", "examples", "tests", "docs"] for p in (ROOT / d).rglob("*.blood")
               if p.is_file() and ".blood" not in p.parts]  # `.blood` folders are the compiler's cache
    return sum(len(re.findall(r'^test "', p.read_text(), flags=re.M)) for p in sources)


def main():
    shutil.rmtree(SITE, ignore_errors=True)
    SITE.mkdir()
    index, anchors = [], {}
    for slug in ["index", *ORDER, "404"]:
        if slug == "404":
            title, lead, source = "Page not found", "There is nothing at this address.", "Go to the [home page](/) or [Getting started](/start)."
        else:
            title, lead, source = load(slug)
        body, toc, deeper = render(source)
        anchors[slug] = {a for a, _ in toc} | set(deeper)
        (SITE / f"{slug}.html").write_text(at_prefix(page(slug, title, lead, body, toc)))
        if slug in ORDER:
            index.append({"t": title, "u": slug, "x": lead})
            for part in re.split(r"^## ", re.sub(r"```.*?```", "", source, flags=re.S), flags=re.M)[1:]:
                heading, _, rest = part.partition("\n")
                plain = re.sub(r"\[(.+?)\]\(\S+?\)", r"\1", rest)
                plain = re.sub(r"^(- |> |\|[-|]+$)|[`*|]", "", plain, flags=re.M)
                index.append({"t": heading, "p": title, "u": f"{slug}#{slugify(heading)}", "x": plain.split("\n\n")[0:3]})
    for entry in index:
        if isinstance(entry["x"], list):
            entry["x"] = " ".join(" ".join(entry["x"]).split())
    (SITE / "search.json").write_text(json.dumps(index))
    # Read by the badge in README.md, through shields.io.
    badge = {"schemaVersion": 1, "label": "tests", "message": str(count_tests()), "color": "blue"}
    (SITE / "tests.json").write_text(json.dumps(badge))
    for name in ["style.css", "site.js", "icon.svg"]:
        shutil.copy(DOCS / "theme" / name, SITE / name)

    problems = [f"broken link: {t}" for t in LINKS
                if t.partition("#")[0] not in anchors or (("#" in t) and t.partition("#")[2] not in anchors[t.partition("#")[0]])]
    problems += [f"unused region: {r}" for r in sorted(set(REGIONS) - USED)]
    if problems:
        sys.exit("\n".join(problems))
    print(f"built {len(anchors)} pages in {SITE.relative_to(ROOT)}, {len(USED)} tested samples")


if __name__ == "__main__":
    main()
