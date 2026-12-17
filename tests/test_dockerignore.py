"""The Docker build context must never include personal data or secrets."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Never-commit list from AGENTS.md; each entry must stay out of the image.
NEVER_IN_IMAGE = [
    ".env",
    "data/",
    "data.bkp/",
    "db/",
    "output/",
    "*.csv",
    "*.db",
    "*.db.*",
    "snapshot_*.json",
    "manual_history.csv",
    "manual_fixes.csv",
]

ALLOWED = {
    "main.py",
    "requirements.txt",
    "requirements-lock.txt",
    "src/",
    "gui/backend/",
    "gui/ui/",
    "tools/",
}


def _rules(path):
    lines = (line.strip() for line in path.read_text(encoding="utf-8").splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def test_build_context_is_an_allow_list():
    rules = _rules(ROOT / ".dockerignore")

    assert rules[0] == "*"
    assert {rule[1:] for rule in rules if rule.startswith("!")} == ALLOWED


def test_personal_data_is_excluded_after_the_allow_list():
    rules = _rules(ROOT / ".dockerignore")
    last_allow = max(i for i, rule in enumerate(rules) if rule.startswith("!"))
    excluded = set(rules[last_allow + 1 :])

    for pattern in NEVER_IN_IMAGE:
        assert f"**/{pattern}" in excluded, pattern


def _directory_or_pattern(rule):
    # "data/*", "/data-bkp/" and "db/*" name a directory; others are patterns.
    rule = rule.lstrip("/")
    for suffix in ("/*", "/"):
        if rule.endswith(suffix):
            return rule[: -len(suffix)] + "/"
    return rule


def test_never_commit_patterns_are_git_ignored_too():
    gitignore = {_directory_or_pattern(rule) for rule in _rules(ROOT / ".gitignore")}

    for pattern in NEVER_IN_IMAGE:
        assert pattern in gitignore, pattern
