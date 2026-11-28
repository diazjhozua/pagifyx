from pagifyx.core.untrusted import clean_text, clip, fence


def test_clean_text_drops_control_and_format_characters() -> None:
    assert clean_text("Acme\x01 builds​ widgets") == "Acme builds widgets"


def test_clean_text_removes_bidi_overrides() -> None:
    # U+202E can make "5501" read as "1055" on screen, so it must not survive.
    assert clean_text("Call ‮5501") == "Call 5501"


def test_clean_text_keeps_accents_and_collapses_whitespace() -> None:
    assert clean_text("  Café\n\n  au\tlait  ") == "Café au lait"


def test_clip_cleans_then_cuts() -> None:
    assert clip("abc\x01 defgh", 5) == "abc d"
    assert clip("abc defgh", 4) == "abc"


def test_fence_wraps_text_between_matching_markers() -> None:
    lines = fence("WEBSITE TEXT", "hello").split("\n")
    marker = lines[0].removeprefix("BEGIN WEBSITE TEXT ")
    assert lines[1] == "hello"
    assert lines[2] == f"END WEBSITE TEXT {marker}"


def test_each_fence_gets_a_new_marker() -> None:
    first = fence("NOTE", "a").split("\n")[0]
    second = fence("NOTE", "a").split("\n")[0]
    assert first != second
