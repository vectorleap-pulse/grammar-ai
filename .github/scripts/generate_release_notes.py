#!/usr/bin/env python3
"""Generate release notes for GitHub Actions release creation.

"What's Changed" is built from git history since the previous release tag: merged
pull requests by title, then every other commit grouped by its conventional-commit
type (feat, fix, perf, ...). Optional hand-written highlights (`--release-notes`,
or the RELEASE_NOTES env var) go first.
"""

import argparse
import os
import re
import subprocess
from pathlib import Path
from typing import Sequence

DEFAULT_TEMPLATE = """## What's Changed

{{highlights}}

{{changes}}

### Release
- Version {{version}}
- Windows x64 installer
"""

# Conventional-commit type -> section heading, in display order.
SECTIONS = {
    "feat": "Features",
    "fix": "Fixes",
    "perf": "Performance",
    "refactor": "Refactoring",
    "docs": "Documentation",
    "build": "Build",
    "ci": "CI",
}
OTHER_SECTION = "Other"

_CONVENTIONAL = re.compile(r"^(?P<type>[a-z]+)(?:\([^)]*\))?!?:\s*(?P<subject>.+)$")
_MERGE_PR = re.compile(r"^Merge pull request #(?P<number>\d+)")
_SKIP = re.compile(r"^(Bump version to |Merge )")


def _git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True, encoding="utf-8"
    ).stdout


def previous_tag(new_version: str) -> str | None:
    """The release tag before `v{new_version}`, or None for the first release."""
    tags = [t for t in _git("tag", "--list", "v*", "--sort=-v:refname").split() if t]
    new_tag = f"v{new_version}"
    older = tags[tags.index(new_tag) + 1 :] if new_tag in tags else tags
    return older[0] if older else None


def _log(rev_range: str, *args: str) -> list[tuple[str, str]]:
    """(subject, body) per commit in `rev_range`, oldest first."""
    out = _git("log", "--reverse", "--format=%s%x1f%b%x1e", *args, rev_range)
    commits = []
    for record in out.split("\x1e"):
        if record.strip():
            subject, _, body = record.strip("\n").partition("\x1f")
            commits.append((subject.strip(), body.strip()))
    return commits


def collect_changes(rev_range: str) -> str:
    """Markdown for the merged PRs and grouped commits in `rev_range`."""
    lines: list[str] = []

    pulls = []
    for subject, body in _log(rev_range, "--merges", "--first-parent"):
        match = _MERGE_PR.match(subject)
        if match:
            title = body.splitlines()[0] if body else subject
            pulls.append(f"- {title} (#{match['number']})")
    if pulls:
        lines += ["### Pull Requests", *pulls, ""]

    grouped: dict[str, list[str]] = {}
    for subject, _ in _log(rev_range, "--no-merges"):
        if _SKIP.match(subject):
            continue
        match = _CONVENTIONAL.match(subject)
        section = SECTIONS.get(match["type"], OTHER_SECTION) if match else OTHER_SECTION
        text = match["subject"] if match else subject
        grouped.setdefault(section, []).append(f"- {text[:1].upper()}{text[1:]}")
    for section in [*SECTIONS.values(), OTHER_SECTION]:
        if section in grouped:
            lines += [f"### {section}", *grouped[section], ""]

    return "\n".join(lines).strip()


def build_release_notes(
    highlights: str, changes: str, new_version: str, template_path: Path
) -> str:
    template = template_path.read_text(encoding="utf-8") if template_path.exists() else ""
    if not template.strip():
        template = DEFAULT_TEMPLATE
    notes = (
        template.replace("{{highlights}}", highlights.strip())
        .replace("{{changes}}", changes or "- Maintenance release.")
        .replace("{{version}}", f"v{new_version}")
    )
    # An empty placeholder leaves a run of blank lines behind.
    return re.sub(r"\n{3,}", "\n\n", notes).strip() + "\n"


def emit_github_output(name: str, value: str) -> None:
    github_output_path = os.environ.get("GITHUB_OUTPUT")
    if not github_output_path:
        raise RuntimeError("GITHUB_OUTPUT environment variable is not set")
    with open(github_output_path, "a", encoding="utf-8") as handle:
        handle.write(f"{name}<<EOF\n")
        handle.write(value)
        if not value.endswith("\n"):
            handle.write("\n")
        handle.write("EOF\n")


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Generate release notes for GitHub Actions")
    parser.add_argument("--new-version", required=True, help="New semantic version string")
    parser.add_argument(
        "--template-path",
        type=Path,
        default=Path("media/release-note-template.md"),
        help="Release note template path",
    )
    parser.add_argument(
        "--release-notes",
        default=os.environ.get("RELEASE_NOTES", ""),
        help="Hand-written highlights, placed above the generated changes",
    )
    parser.add_argument(
        "--print", action="store_true", help="Print the notes instead of writing GITHUB_OUTPUT"
    )
    args = parser.parse_args(argv)

    prev = previous_tag(args.new_version)
    new_tag = f"v{args.new_version}"
    head = new_tag if new_tag in _git("tag", "--list", new_tag).split() else "HEAD"
    changes = collect_changes(f"{prev}..{head}" if prev else head)
    notes = build_release_notes(args.release_notes, changes, args.new_version, args.template_path)
    if args.print:
        print(notes)
    else:
        emit_github_output("notes", notes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
