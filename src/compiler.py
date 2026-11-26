"""Compiler for init.yfb files.

Every init.yfb under start/ is read and checked when the bot starts.
The first problem found stops the bot with an English error message.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

KINDS = ("picture", "video", "voice", "pdf")
TEXT_LIMIT = 4096
INIT_FILE = "init.yfb"
BTN_FILE = "btn_name.yfb"
ESCAPES = {"n": "\n", "\\": "\\", '"': '"', "'": "'"}
CALL_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\((.*)\)$", re.DOTALL)
WORD_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
URL_RE = re.compile(r"^https?://\S+$", re.IGNORECASE)


class CompileError(Exception):
    def __init__(self, file: str, line: int, message: str):
        self.file = file
        self.line = line
        self.message = message
        super().__init__(f"Error in file {file} at line {line}: {message}")


@dataclass
class Source:
    label: str
    url: str | None = None
    local: Path | None = None


@dataclass
class Item:
    kind: str | None
    source: Source
    name: str | None


@dataclass
class Page:
    folder: Path
    label: str
    main: str | None = None
    texts: list[str] = field(default_factory=list)
    items: list[Item] = field(default_factory=list)
    children: list[Page] = field(default_factory=list)
    parent: Page | None = None

    @property
    def has_menu(self) -> bool:
        """A menu message is shown when there is main text or subpages."""
        return self.main is not None or bool(self.children)


@dataclass
class Arg:
    text: str
    quoted: bool


def natural_key(name: str):
    return [int(p) if p.isdigit() else p.lower() for p in re.split(r"(\d+)", name)]


def subfolders(folder: Path) -> list[Path]:
    try:
        dirs = [
            p for p in folder.iterdir()
            if p.is_dir() and not p.is_symlink() and not p.name.startswith(".")
        ]
    except OSError:
        return []
    return sorted(dirs, key=lambda p: natural_key(p.name))


def split_statements(text: str, file: str) -> list[tuple[int, str]]:
    """Split the file on ';' that are outside quotes. Returns (line, code) pairs."""
    statements: list[tuple[int, str]] = []
    buf: list[str] = []
    start_line: int | None = None
    line = 1
    quote: str | None = None
    quote_line = 1
    i = 0
    while i < len(text):
        ch = text[i]
        if quote:
            buf.append(ch)
            if ch == "\\" and i + 1 < len(text):
                nxt = text[i + 1]
                buf.append(nxt)
                if nxt == "\n":
                    line += 1
                i += 2
                continue
            if ch == "\n":
                line += 1
            if ch == quote:
                quote = None
        elif ch in "\"'":
            if not buf:
                start_line = line
            quote, quote_line = ch, line
            buf.append(ch)
        elif ch == ";":
            statements.append((start_line or line, "".join(buf).strip()))
            buf, start_line = [], None
        elif ch.isspace():
            if ch == "\n":
                line += 1
            if buf:
                buf.append(ch)
        else:
            if not buf:
                start_line = line
            buf.append(ch)
        i += 1
    if quote:
        raise CompileError(file, quote_line, "Unclosed string, missing the closing quote")
    if "".join(buf).strip():
        raise CompileError(file, start_line or line, "Missing ';' at the end of the line")
    return statements


def split_args(raw: str, file: str, line: int) -> list[str]:
    """Split arguments on ', ' (comma followed by exactly one space), outside quotes."""
    parts: list[str] = []
    buf: list[str] = []
    quote: str | None = None
    i = 0
    while i < len(raw):
        ch = raw[i]
        if quote:
            buf.append(ch)
            if ch == "\\" and i + 1 < len(raw):
                buf.append(raw[i + 1])
                i += 2
                continue
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
            buf.append(ch)
        elif ch == ",":
            if raw[i + 1:i + 2] != " " or raw[i + 2:i + 3] in ("", " "):
                raise CompileError(file, line, "Arguments must be separated by ', ' (comma and one space)")
            parts.append("".join(buf))
            buf = []
            i += 2
            continue
        else:
            buf.append(ch)
        i += 1
    parts.append("".join(buf))
    return parts


def parse_arg(piece: str, file: str, line: int) -> Arg:
    if not piece:
        raise CompileError(file, line, "Empty argument")
    if piece[0] in "\"'":
        q = piece[0]
        if len(piece) < 2 or piece[-1] != q:
            raise CompileError(file, line, "Invalid quoted text")
        body = piece[1:-1]
        out: list[str] = []
        i = 0
        while i < len(body):
            ch = body[i]
            if ch == "\\":
                nxt = body[i + 1:i + 2]
                if nxt not in ESCAPES:
                    raise CompileError(file, line, f"Unknown escape sequence '\\{nxt}'")
                out.append(ESCAPES[nxt])
                i += 2
                continue
            if ch == q:
                raise CompileError(file, line, "Unexpected quote inside the text, use \\ before it")
            out.append(ch)
            i += 1
        return Arg("".join(out), True)
    if any(c.isspace() for c in piece):
        raise CompileError(file, line, f"Unexpected space in '{piece}'")
    return Arg(piece, False)


def resolve_path(ref: str, folder: Path, root: Path) -> Path:
    if ref.startswith("src:"):
        return (root / ref[len("src:"):]).resolve()
    return (folder / ref).resolve()


def text_value(arg: Arg, fn: str, folder: Path, root: Path, file: str, line: int) -> str:
    if arg.quoted:
        value = arg.text
    else:
        ref = arg.text
        if not ref.lower().endswith((".md", ".txt")):
            raise CompileError(file, line, f"{fn} accepts only .md or .txt files, got '{ref}'")
        path = resolve_path(ref, folder, root)
        if not path.is_file():
            raise CompileError(file, line, f"File not found: {ref}")
        try:
            value = path.read_text(encoding="utf-8").strip()
        except UnicodeDecodeError:
            raise CompileError(file, line, f"File is not UTF-8 text: {ref}")
    if not value.strip():
        raise CompileError(file, line, f"{fn} text is empty")
    if len(value) > TEXT_LIMIT:
        raise CompileError(file, line, f"{fn} text is longer than {TEXT_LIMIT} characters")
    return value


def getfile_item(args: list[Arg], folder: Path, root: Path, file: str, line: int) -> Item:
    if not 1 <= len(args) <= 3:
        raise CompileError(file, line, "getfile takes 1 to 3 arguments")
    kind = None
    rest = args
    first = args[0]
    if len(args) >= 2 and not first.quoted and WORD_RE.match(first.text):
        if first.text not in KINDS:
            raise CompileError(
                file, line,
                f"Unknown file kind '{first.text}', use one of: {', '.join(KINDS)}",
            )
        kind, rest = first.text, args[1:]
    if len(rest) > 2:
        raise CompileError(file, line, "Too many arguments in getfile")

    src = rest[0]
    if src.quoted:
        raise CompileError(file, line, "The source of getfile must not be quoted")
    if src.text.startswith("src:"):
        path = resolve_path(src.text, folder, root)
        if not path.is_file():
            raise CompileError(file, line, f"File not found: {src.text}")
        source = Source(label=src.text, local=path)
    elif URL_RE.match(src.text):
        source = Source(label=src.text, url=src.text)
    else:
        raise CompileError(file, line, f"Invalid URL or source '{src.text}'")

    name = None
    if len(rest) == 2:
        name = rest[1].text
        if not name or "/" in name or "\\" in name:
            raise CompileError(file, line, f"Invalid file name '{name}'")
    return Item(kind=kind, source=source, name=name)


def compile_init(init_path: Path, root: Path) -> Page:
    file = init_path.relative_to(root).as_posix()
    folder = init_path.parent
    page = Page(folder=folder, label=folder.name)

    btn = folder / BTN_FILE
    if btn.is_file():
        try:
            label = btn.read_text(encoding="utf-8").strip()
        except UnicodeDecodeError:
            raise CompileError(btn.relative_to(root).as_posix(), 1, "File is not UTF-8 text")
        if label:
            page.label = label

    try:
        source = init_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        raise CompileError(file, 1, "File is not UTF-8 text")

    for line, code in split_statements(source, file):
        if not code:
            raise CompileError(file, line, "Empty statement")
        m = CALL_RE.match(code)
        if not m:
            raise CompileError(file, line, f"Invalid statement: {code}")
        fn, raw = m.group(1), m.group(2)
        if fn not in ("main", "text", "getfile"):
            raise CompileError(file, line, f"Unknown function '{fn}'")
        args = [parse_arg(p, file, line) for p in split_args(raw, file, line)]

        if fn == "getfile":
            page.items.append(getfile_item(args, folder, root, file, line))
            continue
        if len(args) != 1:
            raise CompileError(file, line, f"{fn} takes exactly 1 argument")
        value = text_value(args[0], fn, folder, root, file, line)
        if fn == "main":
            if page.main is not None:
                raise CompileError(file, line, "main can be used only once per file")
            page.main = value
        else:
            page.texts.append(value)
    return page


def compile_project(root: Path) -> Page:
    """Compile every init.yfb under root/start and return the root page."""
    start = root / "start"
    pages: dict[Path, Page] = {}
    if start.is_dir():
        for init in sorted(start.rglob(INIT_FILE)):
            pages[init.parent] = compile_init(init, root)
    root_page = pages.get(start) or Page(folder=start, label="start")
    _link(root_page, pages)
    return root_page


def _link(page: Page, pages: dict[Path, Page]) -> None:
    """Attach subpages that have init.yfb. Folders without init.yfb are hidden."""
    for sub in subfolders(page.folder):
        child = pages.get(sub)
        if child is None:
            continue
        child.parent = page
        page.children.append(child)
        _link(child, pages)
