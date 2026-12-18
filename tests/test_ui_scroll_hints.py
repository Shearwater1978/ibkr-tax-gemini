"""Static checks of the ticker table's scroll hints (gui/ui/index.html)."""

from pathlib import Path

HTML = (Path(__file__).resolve().parents[1] / "gui" / "ui" / "index.html").read_text(
    encoding="utf-8"
)


def test_ticker_table_has_pills_for_rows_below_and_above():
    assert 'id="tickerMore"' in HTML and 'onclick="scrollTickerTable()"' in HTML
    assert 'id="tickerAbove"' in HTML and 'onclick="scrollTickerTable(-1)"' in HTML
    assert "${above} above" in HTML


def test_top_fade_keeps_the_sticky_header_visible():
    assert ".table-scroll.more-above {" in HTML
    assert "#000 var(--head-h), transparent var(--head-h)" in HTML
    assert "style.setProperty('--head-h'" in HTML
