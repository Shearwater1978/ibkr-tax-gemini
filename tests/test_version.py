"""The version in src/version.py is the one shown everywhere else."""

import json
import re
from pathlib import Path

from src.report_pdf import APP_VERSION
from src.version import __version__

ROOT = Path(__file__).resolve().parents[1]


def _read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def test_version_is_semver():
    assert re.fullmatch(r"\d+\.\d+\.\d+", __version__)


def test_pdf_footer_uses_the_version():
    assert APP_VERSION == f"v{__version__}"


def test_docs_show_the_version():
    readme = _read("README.md")
    assert f"(PIT-38 Poland) v{__version__}" in readme
    assert f"badge/Release-v{__version__}-" in readme
    spec = _read("SPECIFICATION.md")
    assert f"IBKR Tax Assistant (v{__version__})" in spec
    assert f"## 2. Key Modules (v{__version__})" in spec
    assert f"**Current release: v{__version__}**" in _read("WIKI_CONTENT.md")


def test_no_other_version_left_in_the_docs():
    for name in ("README.md", "SPECIFICATION.md", "WIKI_CONTENT.md"):
        versions = set(re.findall(r"\bv(\d+\.\d+\.\d+)\b", _read(name)))
        assert versions <= {__version__}, (name, versions)


def test_desktop_package_uses_the_version():
    assert json.loads(_read("gui/package.json"))["version"] == __version__
    lock = json.loads(_read("gui/package-lock.json"))
    assert lock["version"] == __version__
    assert lock["packages"][""]["version"] == __version__


def test_portal_title_carries_no_version():
    html = _read("gui/ui/index.html")
    assert "<title>IBKR Tax Architect</title>" in html
