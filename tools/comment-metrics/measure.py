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
GENERATED_HEADER = re.compile(
    r"\b(?:generated (?:file|by|automatically)|automatically generated|do not edit)\b", re.I
)
ISSUE_REFERENCE = re.compile(
    r"(?<![\w])(?:[\w.-]+/[\w.-]+)?#\d+\b|"
    r"https?://github\.com/[\w.-]+/[\w.-]+/(?:issues|pull)/\d+\b"
)
TODO = re.compile(r"\bTODO\b", re.I)
parser_for = cache(get_parser)


def scan_source(source, language):
    data = source.encode("utf-8")
    root = parser_for(language).parse(data).root_node
    stack = [root]
    comments = []
    code = bytearray(data)
    comment_rows = set()
    while stack:
        node = stack.pop()
        if node.type in {"comment", "line_comment", "block_comment"}:
            start, end = node.start_byte, node.end_byte
            raw = data[start:end]
            if start == 0 and raw.startswith(b"#!"):
                continue
            comments.append(raw.decode("utf-8"))
            comment_rows.update(
                node.start_point.row + offset
                for offset, line in enumerate(raw.split(b"\n"))
                if line.strip()
            )
            code[start:end] = re.sub(rb"[^\r\n]", b" ", raw)
        else:
            stack.extend(reversed(node.named_children))
    return comments, code.decode("utf-8"), len(comment_rows), root.has_error


def is_generated(path, content):
    if any(part in SKIP_PARTS for part in path.parts) or SKIP_FILE.search(path.name):
        return True
    return any(GENERATED_HEADER.search(line) for line in content.splitlines()[:5])


def tracked_files(root):
    result = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        check=True,
        capture_output=True,
    )
    return sorted({Path(os.fsdecode(item)) for item in result.stdout.split(b"\0") if item})


def measure(root):
    totals = {
        "files": 0,
        "code_lines": 0,
        "comment_lines": 0,
        "comments_with_issue_refs": 0,
        "todos": 0,
        "parse_errors": 0,
    }
    files = []
    for relative in tracked_files(root):
        language = LANGUAGES.get(relative.suffix.lower().lstrip("."))
        if language is None or any(part in SKIP_PARTS for part in relative.parts):
            continue
        full_path = root / relative
        if full_path.is_symlink():
            continue
        try:
            content = full_path.read_text(encoding="utf-8")
        except (OSError, UnicodeError):
            continue
        if is_generated(relative, content):
            continue
        comments, code, comment_count, has_error = scan_source(content, language)
        totals["parse_errors"] += has_error
        comment_lines = [line for comment in comments for line in comment.splitlines() if line.strip()]
        code_lines = sum(bool(line.strip()) for line in code.splitlines())
        stats = {
            "path": relative.as_posix(),
            "code_lines": code_lines,
            "comment_lines": comment_count,
            "comments_with_issue_refs": sum(bool(ISSUE_REFERENCE.search(comment)) for comment in comments),
            "todos": sum(len(TODO.findall(line)) for line in comment_lines),
        }
        files.append(stats)
        for key in ("files", "code_lines", "comment_lines", "comments_with_issue_refs", "todos"):
            totals[key] += 1 if key == "files" else stats[key]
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
        root = Path(os.fsdecode(result.stdout.rstrip(b"\n")))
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
        "Comments citing issues/PRs | TODOs"
    )
    print(
        f"{totals['files']} | {totals['code_lines']} | {totals['comment_lines']} | "
        f"{_percent(totals['comment_lines'], totals['code_lines']):.1f} | "
        f"{totals['comments_with_issue_refs']} | {totals['todos']}"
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
