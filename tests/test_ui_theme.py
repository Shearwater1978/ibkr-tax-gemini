"""Static checks of the portal's light/dark theme (gui/ui/index.html)."""

import re
from pathlib import Path

HTML = (Path(__file__).resolve().parents[1] / "gui" / "ui" / "index.html").read_text(
    encoding="utf-8"
)
STYLE = HTML[HTML.index("<style>") : HTML.index("</style>")]


def _block(selector):
    start = STYLE.index(selector + " {")
    return STYLE[start : STYLE.index("}", start)]


def test_light_is_the_default_palette_and_dark_overrides_it():
    light = _block(":root")
    dark = _block(':root[data-theme="dark"]')
    assert "color-scheme: light" in light
    assert "--bg: #23232f" in dark  # the original dark palette
    light_vars = set(re.findall(r"(--[\w-]+):", light))
    dark_vars = set(re.findall(r"(--[\w-]+):", dark))
    assert light_vars == dark_vars


def test_colors_come_only_from_the_theme_blocks():
    rest = STYLE.replace(_block(":root"), "").replace(
        _block(':root[data-theme="dark"]'), ""
    )
    # The fade mask uses #000 as alpha, not as a color.
    literals = [
        c
        for c in re.findall(r"#[0-9a-fA-F]{3,6}\b|rgba?\([^)]*\)", rest)
        if c != "#000"
    ]
    assert literals == []


def test_saved_theme_is_applied_before_the_body_renders():
    head = HTML[: HTML.index("<body")]
    assert "localStorage.getItem('taxTheme') === 'dark'" in head
    assert head.index("taxTheme") < head.index("<style>")


def test_top_bar_has_the_theme_switch():
    assert 'id="themeBtn"' in HTML
    assert 'onclick="toggleTheme()"' in HTML
    assert "localStorage.setItem(THEME_KEY, next)" in HTML
