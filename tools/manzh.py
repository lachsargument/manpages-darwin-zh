# SPDX-License-Identifier: BSD-2-Clause
# /// script
# requires-python = ">=3.11"
# ///
"""Fetch, translate and check the Chinese man pages listed in pages.txt."""

import argparse
import datetime
import os
import re
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.request
from collections import Counter
from pathlib import Path
from typing import NamedTuple

ROOT = Path(__file__).resolve().parent.parent
MODEL = "gemini-4-hydrogen-high"
ATTEMPTS = 3
WIDTH = 80
NOTICE = '.\\" Simplified Chinese translation'

PROMPT = """\
Translate the body of this mdoc(7) manual page into Simplified Chinese.
Output only the complete mdoc source: no code fence, no commentary. Do not use any tools.

- Keep every .Sh line exactly as is, in English. Translate .Ss titles and the .Nd text.
- Copy the whole SYNOPSIS section and every .Bd literal block exactly, code comments included.
- Keep comment lines, macros, function names, constants, types, paths and numbers unchanged.
  Every macro line of the original must appear once in the translation. You may move macro lines
  within their paragraph to suit Chinese word order, and may drop or move trailing punctuation
  arguments such as "." or ",". Never leave a sentence cut off by such punctuation.
- Exception: drop English word parts glued to a name, such as ".Nm Ns 's", ".Em n Ns th",
  ".Ql X Ns s", ".Bx Ns -style" and ".Pf non- Dv NULL". Keep only the name and write the rest in
  Chinese: ".Nm" then "的", "第" then ".Em n" then "行", "不为" then ".Dv NULL".
- Exception: replace .Rv and .Ex lines, which print English, with the same text in Chinese.
- Copy every ".It Er" and ".It Bq Er" line exactly: programs print those messages in English.
- Never turn plain text into a macro line or the other way round.
- mandoc breaks lines only at spaces, so put each clause on its own source line, breaking after a
  comma, semicolon or full stop. Keep clauses under 30 Chinese characters by rephrasing. Never
  add a comma that the sentence does not need just to break a line, and never break inside a word.
- Use full-width Chinese punctuation in prose. Never start a source line with punctuation.
- Be exact about return values, error conditions and the difference between may, should and must.
- Terms: stream 流, buffer 缓冲区, null-terminated 以空字符结尾, file descriptor 文件描述符,
  undefined behavior 未定义行为, locale 区域设置, conversion specifier 转换说明符,
  deprecated 已弃用, thread-safe 线程安全, object 对象, caller 调用方.
"""

IGNORED_LINT = (
    # mandoc mistakes the last CJK character of a title for a delimiter.
    "trailing delimiter",
    # Cross references depend on what this machine has installed.
    "referenced manual",
    # Counted in bytes, so 27 Chinese characters already trip it.
    "input text line longer than 80 bytes",
)

# English word parts glued to a name, such as "Ns 's", "Ns th" or "Ns -style",
# make no sense inside Chinese text.
ENGLISH_PART = re.compile(r" Ns (?:'?(?:s|th|nd|rd|st)|\\?-[a-z]+)$")
NON_PREFIX = re.compile(r"^\.Pf non- ")
# These expand to whole English sentences, so the translation spells them out.
ENGLISH_MACROS = {"Rv", "Ex"}
# Upstream typos that run English prose into macro arguments. The
# translation fixes them, so they are compared in their fixed form.
SOURCE_FIXES = {
    ".Dv SIGTTIN signal, or if the process group of the reading": ".Dv SIGTTIN",
    ".Va errno set to": ".Va errno",
    ".Dv EOT NS 's": ".Dv EOT",
}

# Their arguments are prose, so only the number of uses can be compared.
# Sx names a subsection, and subsection titles are translated.
PROSE = set("Nd Ss Sx It Em Sy Dq Sq Pq Qq Do Dc So Sc Po Pc Qo Qc No Ns D1 Dl An Bq Li Ql".split())
STRUCTURE = set("Sh Ss Bl El It Bd Ed Pp".split())


class Page(NamedTuple):
    name: str
    project: str
    tag: str
    path: str


def load_pages(names: list[str]) -> list[Page]:
    rows = (line.split() for line in (ROOT / "pages.txt").read_text().splitlines())
    pages = [Page(*row) for row in rows if row and row[0] != "#"]
    unknown = set(names) - {page.name for page in pages}
    if unknown:
        sys.exit(f"not in pages.txt: {', '.join(sorted(unknown))}")
    return [page for page in pages if not names or page.name in names]


def split_page(text: str) -> tuple[str, str]:
    """Split a page into the license preamble and the part from .Dd on."""
    start = re.search(r"^\.Dd", text, re.M)
    if not start:
        raise ValueError("not an mdoc page")
    return text[: start.start()], text[start.start() :]


def macro_lines(body: str) -> tuple[Counter[str], list[str]]:
    """Count normalized macro lines and list the structural ones in order."""
    counts: Counter[str] = Counter()
    order = []
    for line in body.splitlines():
        if not line.startswith("."):
            continue
        line = NON_PREFIX.sub(".", ENGLISH_PART.sub("", line.rstrip()))
        words = line[1:].split()
        if not words or words[0] in ENGLISH_MACROS:
            continue
        if words[0] in STRUCTURE:
            order.append(words[0])
        # malloc.3 runs the next sentence into a macro line: ".Fa ptr . If".
        if "." in words[1:]:
            words = words[: words.index(".", 1)]
        # Word order differs in Chinese, so trailing punctuation may move.
        while len(words) > 1 and re.fullmatch(r"[.,:;()\[\]?!。，：；（）、]+", words[-1]):
            words.pop()
        words[-1] = words[-1].rstrip(".") or words[-1]
        counts[words[0] if words[0] in PROSE else " ".join(words)] += 1
    return counts, order


def synopsis(body: str) -> str:
    found = re.search(r"^\.Sh SYNOPSIS\n.*?(?=^\.Sh )", body, re.M | re.S)
    return found.group() if found else ""


def literal_blocks(body: str) -> list[str]:
    return re.findall(r"^\.Bd [^\n]*-(?:literal|unfilled).*?^\.Ed", body, re.M | re.S)


def render(text: str, *options: str) -> str:
    command = ["mandoc", *options]
    env = {**os.environ, "LC_ALL": "en_US.UTF-8"}
    done = subprocess.run(command, input=text, text=True, capture_output=True, env=env)
    return done.stdout


def lint(text: str) -> Counter[str]:
    kinds: Counter[str] = Counter()
    for line in render(text, "-Tlint").splitlines():
        kind = re.sub(r"^.*?:\d+:\d+: ", "", line)
        if not any(ignored in kind for ignored in IGNORED_LINT):
            kinds[":".join(kind.split(":")[:2])] += 1
    return kinds


def columns(line: str) -> int:
    return sum(2 if unicodedata.east_asian_width(char) in "WF" else 1 for char in line)


def too_wide(text: str) -> list[str]:
    plain = re.sub(".\b", "", render(text, "-Tutf8", "-O", f"width={WIDTH}"))
    wide = []
    for line in plain.splitlines():
        # Table rows, with several wide gaps, overflow in English as well.
        is_table = len(re.findall(r"\S {3,}(?=\S)", line)) > 1
        if columns(line) > WIDTH and not is_table and re.search(r"[\u4e00-\u9fff]", line):
            wide.append(line.strip())
    return wide


def check(english: str, chinese: str) -> list[str]:
    """List every way the translation breaks the rules."""
    old_head, old = split_page(english)
    new_head, new = split_page(chinese)
    problems = []
    kept = "".join(x for x in new_head.splitlines(True) if not x.startswith(NOTICE))
    if kept != old_head:
        problems.append("license preamble changed")
    if re.findall(r"^\.Sh .*", old, re.M) != re.findall(r"^\.Sh .*", new, re.M):
        problems.append("section titles changed")
    if synopsis(old) != synopsis(new):
        problems.append("SYNOPSIS changed")
    errors = r"^\.It (?:Bq )?Er .*"
    if re.findall(errors, old, re.M) != re.findall(errors, new, re.M):
        problems.append("a .It Er line changed; keep its English message")
    if literal_blocks(old) != literal_blocks(new):
        problems.append("literal blocks changed")
    fixed = "\n".join(SOURCE_FIXES.get(x, x) for x in old.splitlines())
    old_macros, old_order = macro_lines(fixed)
    new_macros, new_order = macro_lines(new)
    problems += [f"missing macro line: .{line}" for line in (old_macros - new_macros)]
    problems += [f"unexpected macro line: .{line}" for line in (new_macros - old_macros)]
    problems += [
        f"leftover English, write it in Chinese: {line}"
        for line in new.splitlines()
        if line.startswith(".")
        and (ENGLISH_PART.search(line) or NON_PREFIX.search(line) or line[1:3] in ENGLISH_MACROS)
    ]
    if old_order != new_order:
        problems.append("order of sections, lists or paragraphs changed")
    problems += [f"new mandoc warning: {kind}" for kind in lint(chinese) - lint(english)]
    problems += [f"wider than {WIDTH} columns: {line}" for line in too_wide(chinese)]
    return problems


def ask_model(prompt: str) -> str:
    # An empty directory keeps the agent from reading or editing this repo.
    with tempfile.TemporaryDirectory() as empty:
        done = subprocess.run(
            ["agy", "--model", MODEL, "--sandbox", "--print-timeout", "900s", "-p", prompt],
            cwd=empty,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
    if done.returncode:
        raise RuntimeError(done.stderr.strip()[-300:] or f"agy exited {done.returncode}")
    start = re.search(r"^\.Dd", done.stdout, re.M)
    if not start:
        raise RuntimeError(f"no mdoc in reply: {done.stdout[:200]!r}")
    return re.sub(r"\n```\s*$", "", done.stdout[start.start() :]).rstrip() + "\n"


def translate(page: Page) -> list[str]:
    english = (ROOT / "en" / page.name).read_text()
    head, body = split_page(english)
    # The APSL asks for a dated change notice in every modified file.
    notice = (
        f"{NOTICE} of {page.project}/{page.path}\n"
        f"{NOTICE} made from tag {page.tag} on {datetime.date.today()}\n"
    )
    prompt = f"{PROMPT}\n{body}"
    problems: list[str] = []
    for attempt in range(1, ATTEMPTS + 1):
        print(f"     attempt {attempt}/{ATTEMPTS} ...", end=" ", flush=True)
        began = time.monotonic()
        try:
            reply = ask_model(prompt)
        except RuntimeError as error:
            # Retrying at once could hammer a service that is refusing us.
            print("agy failed", flush=True)
            return [str(error)]
        chinese = head + notice + reply
        problems = check(english, chinese)
        print(f"{time.monotonic() - began:.0f}s, {len(problems)} problems", flush=True)
        target = ROOT / ("rejected" if problems else "") / page.name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(chinese)
        if not problems:
            (ROOT / "rejected" / page.name).unlink(missing_ok=True)
            return []
        faults = "\n".join(f"- {problem}" for problem in problems)
        prompt = (
            f"{PROMPT}\n{body}\n\nYour previous translation:\n{reply}\n\n"
            f"It broke these rules. Return the whole page with them fixed:\n{faults}\n"
        )
    return problems


def fetch(page: Page) -> list[str]:
    url = f"https://raw.githubusercontent.com/apple-oss-distributions/{page.project}"
    with urllib.request.urlopen(f"{url}/{page.tag}/{page.path}") as reply:
        target = ROOT / "en" / page.name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(reply.read())
    return []


def recheck(page: Page) -> list[str]:
    chinese = ROOT / page.name
    if not chinese.exists():
        return ["not translated"]
    return check((ROOT / "en" / page.name).read_text(), chinese.read_text())


def link(page: Page) -> list[str]:
    """Give a translated page the same aliases the macOS SDK gives it."""
    if not (ROOT / page.name).exists():
        return ["not translated"]
    sdk = subprocess.check_output(["xcrun", "--show-sdk-path"], text=True).strip()
    manual = Path(sdk, "usr/share/man")
    section, name = page.name.split("/")
    for alias in (manual / section).iterdir():
        stub = alias.stat().st_size < 100 and alias.read_text().strip() == f".so {page.name}"
        if alias.name != name and (stub or (alias.is_symlink() and alias.resolve().name == name)):
            target = ROOT / section / alias.name
            if not target.exists():
                target.symlink_to(name)
    return []


def to_half_width(text: str) -> str:
    """Replace full-width commas and full stops outside comments and literal blocks."""
    head, body = split_page(text)
    lines = []
    literal = False
    for line in body.splitlines():
        literal = literal or bool(re.match(r"\.Bd .*-(?:literal|unfilled)", line))
        if not literal and not line.startswith('.\\"'):
            line = re.sub(r"，(?=.)", ", ", line).replace("，", ",")
            # mandoc spaces sentences evenly only when each starts a new line,
            # which a macro line cannot do.
            gap = " " if line.startswith(".") else "\n"
            line = re.sub(r"。(?=[^）)”’」])", f".{gap}", line).replace("。", ".")
        lines.append(line)
        literal = literal and not line.startswith(".Ed")
    return head + "\n".join(lines) + "\n"


def half(page: Page) -> list[str]:
    """Generate the half-width edition of a page and its aliases under half/.

    The full-width page stays the only source: a half-width comma or full stop
    cannot be told apart from one that belongs to code, so there is no way back.
    """
    source = ROOT / page.name
    if not source.exists():
        return ["not translated"]
    target = ROOT / "half" / page.name
    target.parent.mkdir(parents=True, exist_ok=True)
    text = to_half_width(source.read_text())
    target.write_text(text)
    for alias in source.parent.iterdir():
        copy = target.parent / alias.name
        if alias.is_symlink() and alias.resolve() == source and not copy.is_symlink():
            copy.symlink_to(target.name)
    return check((ROOT / "en" / page.name).read_text(), text)


def main() -> None:
    commands = {
        "fetch": fetch,
        "translate": translate,
        "check": recheck,
        "link": link,
        "half": half,
    }
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=commands)
    parser.add_argument("pages", nargs="*", help="such as man3/getline.3; default: all")
    options = parser.parse_args()
    pages = load_pages(options.pages)
    if options.command == "translate" and not options.pages:
        pages = [page for page in pages if not (ROOT / page.name).exists()]
    failed = 0
    # One page at a time keeps the load on the model service low.
    for number, page in enumerate(pages, 1):
        print(f"[{number}/{len(pages)}] {page.name}", flush=True)
        problems = commands[options.command](page)
        failed += bool(problems)
        print(f"     {'FAIL' if problems else 'ok'}", flush=True)
        for problem in problems:
            print(f"     - {problem}", flush=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
