#!/usr/bin/env python3
"""Measure comments in the tracked source files of a Git repository."""

import argparse
import os
import re
import subprocess
import sys
from functools import cache
from pathlib import Path

from tree_sitter_language_pack import get_parser

LANGUAGES = {
    extension: language
    for language, extensions in {
        "bash": "sh bash",
        "c": "c h",
        "cpp": "cc cpp cxx hpp",
        "css": "css",
        "elixir": "ex exs",
        "erlang": "erl hrl",
        "go": "go",
        "haskell": "hs",
        "html": "html",
        "java": "java",
        "javascript": "js jsx mjs cjs",
        "lua": "lua",
        "ocaml": "ml",
        "ocaml_interface": "mli",
        "python": "py pyi",
        "ruby": "rb",
        "rust": "rs",
        "scheme": "scm",
        "toml": "toml",
        "tsx": "tsx",
        "typescript": "ts mts cts",
        "yaml": "yaml yml",
    }.items()
    for extension in extensions.split()
}
SKIP_PARTS = {".git", ".yarn", "build", "coverage", "dist", "node_modules", "vendor"}
SKIP_FILE = re.compile(r"(?:\.generated|\.bundle|\.min)\.[^.]+$", re.I)
GENERATED = (
    r"(?:auto(?:matically |[- ]?))?@?generated"
    r"(?: (?:file|code|by|from|automatically)\b|[.,;:!]|\W*$)"
)
GENERATED_HEADER = re.compile(
    r"^[^\w@]*@generated\b"
    rf"|^[^\w@]*(?:code |file |this is an? )?{GENERATED}"
    rf"|(?:^|[-.,;:!(])[^\w@]*this (?:file|code|module) (?:is|was|has been) {GENERATED}"
    r"|(?:^|[-.,;:!(])[^\w@]*(?:please )?do not (?:edit|modify)"
    r"(?: (?:this file|directly|manually|by hand))*\W*$",
    re.I,
)
IMPORT_CALL = re.compile(rb"""import\s*\(\s*(?:"[^"\r\n]*"|'[^'\r\n]*')\s*\)""")
ISSUE_URL = r"(?<![\w/=])(?i:https?://github\.com)/[\w.-]+/[\w.-]+/(?:issues|pull)/[0-9]+\b"
ISSUE_SHORTHAND = r"(?<![\w./#-])(?:(?:[\w.-]+/)?[\w.-]+)?#[0-9]+\b"
ISSUE_REFERENCE = re.compile(rf"{ISSUE_URL}|{ISSUE_SHORTHAND}")
GITHUB_ISSUE_URL = re.compile(ISSUE_URL)
TODO = re.compile(r"\bTODO\b", re.I)
TODO_TARGET = re.compile(rf"[ \t]*\([ \t]*({ISSUE_URL}|{ISSUE_SHORTHAND})[ \t]*\)")
REFERENCE_METRICS = (
    "todos_with_issue_link",
    "todos_without_issue_link",
    "other_comments_with_issue_refs",
)
parser_for = cache(get_parser)


def parse(data, language):
    root = parser_for(language).parse(data).root_node
    if not root.has_error or language not in {"typescript", "tsx"}:
        return root
    # grammar rejects import("x").T[] and import("x").T<U>, so we just retry with a placeholder of the same length
    masked = bytearray(data)
    stack = [root]
    while stack:
        node = stack.pop()
        call = IMPORT_CALL.match(data, node.start_byte) if node.type == "import" else None
        if call:
            masked[call.start():call.end()] = b"_" + re.sub(rb"[^\r\n]", b" ", call[0][1:])
        stack.extend(node.named_children)
    retry = parser_for(language).parse(bytes(masked)).root_node
    return root if retry.has_error else retry


def scan_source(source, language):
    data = source.encode("utf-8")
    root = parse(data, language)
    stack = [root]
    comments = []
    code = bytearray(data)
    comment_rows = set()
    while stack:
        node = stack.pop()
        if node.type in {"comment", "line_comment", "block_comment", "haddock", "hash_bang_line"}:
            start, end = node.start_byte, node.end_byte
            raw = data[start:end]
            code[start:end] = re.sub(rb"[^\r\n]", b" ", raw)
            if start == 0 and raw.startswith(b"#!"):
                continue
            comment = raw.decode("utf-8")
            comments.append(comment)
            comment_rows.update(
                node.start_point.row + offset
                for offset, line in enumerate(comment.split("\n"))
                if line.strip()
            )
        else:
            stack.extend(reversed(node.named_children))
    return comments, code.decode("utf-8"), len(comment_rows), root.has_error


def has_generated_header(source, code):
    for line, code_line in zip(source.split("\n", 5)[:5], code.split("\n", 5)):
        if code_line.strip():
            return False
        if GENERATED_HEADER.search(line):
            return True
    return False


def reference_stats(comments):
    linked = unlinked = other = 0
    for comment in comments:
        has_other_reference = False
        for line in comment.split("\n"):
            references = list(ISSUE_REFERENCE.finditer(line))
            todos = [
                match for match in TODO.finditer(line)
                if not any(ref.start() <= match.start() < ref.end() for ref in references)
            ]
            targets = set()
            for index, todo in enumerate(todos):
                end = todos[index + 1].start() if index + 1 < len(todos) else len(line)
                target = TODO_TARGET.match(line, todo.end(), end)
                if target:
                    targets.add(target.span(1))
                else:
                    url = GITHUB_ISSUE_URL.search(line, todo.end(), end)
                    if not url:
                        unlinked += 1
                        continue
                    targets.add(url.span())
                linked += 1
            has_other_reference |= any(ref.span() not in targets for ref in references)
        other += has_other_reference
    return dict(zip(REFERENCE_METRICS, (linked, unlinked, other)))


def tracked_files(root):
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        check=True,
        capture_output=True,
    )
    return sorted({Path(os.fsdecode(item)) for item in result.stdout.split(b"\0") if item})


def generated_by_attribute(root, paths):
    if not paths:
        return set()
    result = subprocess.run(
        ["git", "-C", str(root), "check-attr", "-z", "--stdin", "linguist-generated"],
        input=b"".join(os.fsencode(path) + b"\0" for path in paths),
        check=True,
        capture_output=True,
    )
    fields = iter(result.stdout.removesuffix(b"\0").split(b"\0"))
    return {
        Path(os.fsdecode(path))
        for path, _, value in zip(fields, fields, fields)
        if value in {b"set", b"true"}
    }


def measure(root):
    totals = {
        "files": 0,
        "code_lines": 0,
        "comment_lines": 0,
        **dict.fromkeys(REFERENCE_METRICS, 0),
        "parse_errors": 0,
    }
    files = []
    paths = tracked_files(root)
    attributed = generated_by_attribute(root, paths)
    for relative in paths:
        language = LANGUAGES.get(relative.suffix.lower().lstrip("."))
        if (
            language is None
            or relative in attributed
            or SKIP_FILE.search(relative.name)
            or SKIP_PARTS.intersection(relative.parts)
        ):
            continue
        full_path = root / relative
        if full_path.is_symlink() or not full_path.is_file():
            continue
        try:
            content = full_path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeError):
            continue
        comments, code, comment_count, has_error = scan_source(content, language)
        if has_generated_header(content, code):
            continue
        totals["parse_errors"] += has_error
        code_lines = sum(bool(line.strip()) for line in code.split("\n"))
        stats = {
            "path": relative.as_posix(),
            "code_lines": code_lines,
            "comment_lines": comment_count,
            **reference_stats(comments),
        }
        files.append(stats)
        totals["files"] += 1
        for key in ("code_lines", "comment_lines", *REFERENCE_METRICS):
            totals[key] += stats[key]
    return totals, sorted(files, key=lambda item: (-item["comment_lines"], item["path"]))


def _percent(comments, code):
    return comments * 100 / code if code else 0.0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", nargs="?", default=".", help="Git checkout to measure (default: current directory)")
    parser.add_argument("--top", type=int, default=10, help="number of files to show (default: 10)")
    args = parser.parse_args(argv)
    root = Path(args.repository).resolve()
    try:
        result = subprocess.run(
            ["git", "-C", str(root), "rev-parse", "--show-toplevel"], check=True, capture_output=True
        )
        root = Path(os.fsdecode(result.stdout.removesuffix(b"\n")))
    except (OSError, subprocess.CalledProcessError):
        parser.error(f"not a Git checkout: {root}")
    try:
        totals, files = measure(root)
    except subprocess.CalledProcessError as error:
        print(error.stderr.decode("utf-8", "replace"), file=sys.stderr)
        return 1
    print(f"Repository: {root}")
    print(
        "Files | Code lines | Comment lines | Comments per 100 code lines | "
        "TODOs with an issue link | TODOs without a link | Other comments citing issues/PRs"
    )
    print(
        f"{totals['files']} | {totals['code_lines']} | {totals['comment_lines']} | "
        f"{_percent(totals['comment_lines'], totals['code_lines']):.1f} | "
        f"{totals['todos_with_issue_link']} | {totals['todos_without_issue_link']} | "
        f"{totals['other_comments_with_issue_refs']}"
    )
    if totals["parse_errors"]:
        print(f"Files with parser errors (counts may be incomplete): {totals['parse_errors']}")
    print("\nMost commented files")
    for item in files[: max(0, args.top)]:
        print(
            f"{item['path']} | {item['comment_lines']} comment lines | {item['code_lines']} code lines | "
            f"{_percent(item['comment_lines'], item['code_lines']):.1f} per 100"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
