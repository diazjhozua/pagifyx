import pytest

from pagifyx.core.grounding import check_grounding, unsupported_details, unsupported_wording
from pagifyx.core.models import BrandText, Design, FoldType, Overview, Panel, PanelSection, Preset

SOURCE = ["Acme builds widgets for busy teams."]


def plan_with(
    body: str, *, generated: bool = False, headline: str = "Acme builds widgets"
) -> Overview:
    return Overview(
        fold=FoldType.HALF,
        design=Design(preset=Preset.PAPER, primary="#1F4E79"),
        panels=[
            Panel(
                section=PanelSection.WHO_WE_ARE,
                headline=headline,
                body=body,
                generated=generated,
            )
        ],
    )


def test_numbers_on_the_website_pass_even_with_different_separators() -> None:
    plan = plan_with("Trusted by 1,000 teams and 4.5 stars.")
    assert unsupported_details(plan, BrandText(), ["Used by 1000 teams, rated 4.5 stars"]) == []


def test_a_number_missing_from_every_source_is_reported() -> None:
    plan = plan_with("Save 40% today.")
    assert unsupported_details(plan, BrandText(), ["Simple budgeting for families"]) == ["40"]


def test_decimal_numbers_do_not_match_by_digits_alone() -> None:
    plan = plan_with("We rate 3.5 stars.")
    assert unsupported_details(plan, BrandText(), ["Rated 35 times"]) == ["3.5"]


def test_an_email_must_appear_in_a_source() -> None:
    plan = plan_with("Write to hello@example.com.")
    assert unsupported_details(plan, BrandText(), ["Contact: hello@example.com"]) == []
    assert unsupported_details(plan, BrandText(), ["Contact us online"]) == ["hello@example.com"]


def test_check_grounding_raises_with_the_details_listed() -> None:
    with pytest.raises(ValueError, match="not on the website or in the form: 499"):
        check_grounding(plan_with("Only £499 this month."), BrandText(), ["Budgeting for families"])


def test_text_without_numbers_or_long_words_always_passes() -> None:
    check_grounding(plan_with("Go on.", headline="Go on."), BrandText(), [])


def test_invented_wording_needs_the_generated_flag() -> None:
    with pytest.raises(ValueError, match='Set "generated" to true'):
        check_grounding(plan_with("Our award winning team serves clients."), BrandText(), SOURCE)
    check_grounding(
        plan_with("Our award winning team serves clients.", generated=True), BrandText(), SOURCE
    )


def test_a_paraphrase_of_the_website_wording_passes() -> None:
    check_grounding(plan_with("Widgets built for busy teams."), BrandText(), SOURCE)


def test_unsupported_words_are_listed() -> None:
    plan = plan_with("", headline="Acme sells rockets")
    assert unsupported_wording(plan, BrandText(), SOURCE) == ["sells", "rockets"]


def test_an_invented_sentence_is_not_hidden_by_supported_ones() -> None:
    body = "Acme builds widgets for busy teams. Our award winning team serves clients."
    with pytest.raises(ValueError, match="award"):
        check_grounding(plan_with(body), BrandText(), SOURCE)


def test_brand_name_must_appear_on_the_website() -> None:
    plan = plan_with("Acme builds widgets.", generated=True)
    with pytest.raises(ValueError, match="Zenith"):
        check_grounding(plan, BrandText(name="Zenith Holdings"), SOURCE)


def test_a_form_typed_brand_name_counts_as_a_source() -> None:
    plan = plan_with("Acme builds widgets.", generated=True)
    check_grounding(plan, BrandText(name="Zenith Holdings"), [*SOURCE, "Zenith Holdings"])


def test_a_tagline_marked_generated_skips_the_wording_check() -> None:
    plan = plan_with("Acme builds widgets.", generated=True)
    tagline = "Invented promise for everyone"
    with pytest.raises(ValueError, match='Set "generated" to true'):
        check_grounding(plan, BrandText(tagline=tagline), SOURCE)
    check_grounding(plan, BrandText(tagline=tagline, generated=True), SOURCE)
