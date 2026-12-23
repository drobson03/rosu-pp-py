#!/usr/bin/env python3
"""Update all commit SHAs and line numbers in README.md based on rosu_pp_py.pyi.

The links point to the repository of the `origin` remote, at the last commit
that changed `rosu_pp_py.pyi`. That commit needs to be pushed for the links to
work and must not be rebased or squashed afterwards.
"""

import ast
import re
import subprocess
import sys
from pathlib import Path

README = Path("README.md")
PYI = Path("rosu_pp_py.pyi")


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def get_repo() -> str:
    """Return the `owner/name` of the `origin` remote."""
    url = git("remote", "get-url", "origin")
    m = re.search(r"github\.com[:/]([^/]+/[^/]+?)(?:\.git)?/?$", url)
    if m is None:
        sys.exit(f"origin is not a GitHub repository: {url}")
    return m.group(1)


def get_latest_sha() -> str:
    """Return the last commit that changed the .pyi file."""
    if git("status", "--porcelain", "--", str(PYI)):
        sys.exit(f"{PYI} has uncommitted changes, commit them first")
    return git("log", "-1", "--format=%H", "--", str(PYI))


def get_line_ranges(pyi_path: Path) -> dict[str, tuple[int, int]]:
    """Parse the .pyi file and return {ClassName: (start_line, end_line)}."""
    source = pyi_path.read_text()
    tree = ast.parse(source)
    lines = source.splitlines()

    top_level = [
        n for n in ast.walk(tree)
        if isinstance(n, ast.ClassDef) and n.col_offset == 0
    ]

    ranges: dict[str, tuple[int, int]] = {}
    for i, node in enumerate(top_level):
        start = node.lineno
        end = top_level[i + 1].lineno - 1 if i + 1 < len(top_level) else len(lines)
        while end > start and not lines[end - 1].strip():
            end -= 1
        ranges[node.name] = (start, end)

    return ranges


def update_readme(repo: str, sha: str, ranges: dict[str, tuple[int, int]]) -> None:
    content = README.read_text()

    md_link = re.compile(
        r"\[`(\w+)`\]\("
        rf"https://github\.com/[^/]+/[^/]+/blob/[^/]+/{re.escape(PYI.name)}#[^)]+"
        r"\)"
    )

    def replace(m: re.Match) -> str:
        name = m.group(1)
        if name not in ranges:
            sys.exit(f"README.md links to `{name}` which is not in {PYI}")
        start, end = ranges[name]
        url = f"https://github.com/{repo}/blob/{sha}/{PYI.name}#L{start}-L{end}"
        return f"[`{name}`]({url})"

    updated = md_link.sub(replace, content)

    if updated == content:
        print("Nothing to update.")
        return

    README.write_text(updated)
    print(f"README updated ({repo}, SHA: {sha[:7]}).")
    for m in md_link.finditer(updated):
        name = m.group(1)
        print(f"  {name}: L{ranges[name][0]}-L{ranges[name][1]}")


if __name__ == "__main__":
    update_readme(get_repo(), get_latest_sha(), get_line_ranges(PYI))
