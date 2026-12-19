"""Synchronize the Rattle examples and check pick-next-task evidence."""
import argparse
import difflib
import json
from pathlib import Path
import re
import sys
import textwrap

ROOT = Path(__file__).resolve().parents[1]


def regions(text, source):
    """Return named body spans, rejecting ambiguous or broken markers."""
    prefix, suffix = ("//", "") if source else ("<!--", " -->")
    result = {}
    active = None
    offset = 0
    for number, line in enumerate(text.splitlines(keepends=True), 1):
        marker = line.strip()
        if marker.startswith(prefix + " readme:"):
            match = re.fullmatch(prefix + r" readme:(start|end) ([a-z0-9_-]+)" + suffix, marker)
            if not match:
                raise ValueError(f"Malformed marker on line {number}")
            kind, name = match.groups()
            if kind == "start" and active is None and name not in result:
                active = name
                start = offset + len(line)
            elif kind == "end" and active == name:
                result[name] = (start, offset)
                active = None
            else:
                raise ValueError(f"Unexpected marker on line {number}: {marker}")
        offset += len(line)
    if active or not result:
        raise ValueError(f"Unclosed region {active}" if active else "No README regions found")
    return result


def render(source, readme):
    snippets = regions(source, True)
    targets = regions(readme, False)
    if snippets.keys() != targets.keys():
        raise ValueError(f"Unpaired regions: {sorted(snippets.keys() ^ targets.keys())}")
    for name, (start, end) in reversed(list(targets.items())):
        left, right = snippets[name]
        code = textwrap.dedent(source[left:right])
        if not code.strip():
            raise ValueError(f"Empty source region {name}")
        readme = readme[:start] + "```rust\n" + code + "```\n" + readme[end:]
    if readme.count("```rust\n") != len(targets):
        raise ValueError("Mark every Rattle code block for generation")
    return readme


def check_evidence(issue, payload):
    current = payload["current_issue"]
    if current["number"] != issue:
        raise ValueError("Controller issue number mismatch")
    labels = [item if isinstance(item, str) else item["name"] for item in current["labels"]]
    if "task:epic" in labels:
        return
    path = ROOT / f"docs/tasks/issue-{issue}/EVIDENCE.md"
    evidence = path.read_text(encoding="utf-8")
    if not re.search(r"^README (updated|unchanged) — [^\s].*$", evidence, re.MULTILINE):
        raise ValueError(f"{path} needs a README decision and reason. See docs/task-profile.md")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    parser.add_argument("--issue", type=int)
    parser.add_argument("--status", choices=("review", "done"))
    args = parser.parse_args()
    if (args.issue is None) != (args.status is None) or (args.write and args.status):
        parser.error("Use --issue and --status together without --write")
    path = ROOT / "README.md"
    readme = path.read_text(encoding="utf-8")
    source = (ROOT / "examples/strategies/src/main.rt").read_text(encoding="utf-8")
    expected = render(source, readme)
    if expected != readme:
        if not args.write:
            sys.stderr.writelines(difflib.unified_diff(
                readme.splitlines(True), expected.splitlines(True), "README.md", "generated"))
            raise ValueError("Run python3 scripts/check_readme.py --write")
        path.write_text(expected, encoding="utf-8")
    if args.status:
        check_evidence(args.issue, json.load(sys.stdin))


if __name__ == "__main__":
    try:
        main()
    except (OSError, ValueError, KeyError) as error:
        sys.exit(str(error))
