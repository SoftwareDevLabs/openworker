"""Select independent CI suites from the whole PR merge diff."""

import os
import subprocess

ALL = frozenset({"python", "gui"})


def changed_paths(event: str) -> list[str]:
    if event != "pull_request":
        return []
    try:
        # HEAD^1 is the PR base only when this is GitHub's merge commit.
        subprocess.check_output(["git", "rev-parse", "--verify", "HEAD^2"])
        paths = subprocess.check_output(
            ["git", "diff", "--no-renames", "--name-only", "-z", "HEAD^1", "HEAD"]
        )
    except (OSError, subprocess.CalledProcessError):
        return []
    return [os.fsdecode(p) for p in paths.split(b"\0") if p]


def select(paths: list[str]) -> set[str]:
    if not paths:
        return set(ALL)
    suites = set()
    for path in paths:
        if path.startswith("surfaces/gui/src/gallery/"):
            # Python's test_gallery_contract reads the GUI fixture.
            return set(ALL)
        if path.startswith("surfaces/gui/"):
            suites.add("gui")
        elif path.startswith(("coworker/", "tests/")) or path == "pyproject.toml":
            suites.add("python")
        elif path == "README.md" or (path.startswith("docs/") and path.endswith(".md")):
            continue
        else:
            return set(ALL)
    return suites


if __name__ == "__main__":
    selected = select(changed_paths(os.environ["GITHUB_EVENT_NAME"]))
    for suite in sorted(ALL):
        print(f"{suite}={str(suite in selected).lower()}")
