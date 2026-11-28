import pytest
from pydantic import ValidationError

from pagifyx.core.folds import check_plan, get_fold_spec
from pagifyx.core.models import (
    Contact,
    Design,
    FoldType,
    Overview,
    Panel,
    PanelSection,
    Preset,
    SiteAnalysis,
)


def half_plan(*, headline: str = "Acme builds tools", body: str = "Acme builds tools.") -> Overview:
    panels = [
        Panel(section=PanelSection.WHO_WE_ARE, headline="Acme builds tools", body=body),
        Panel(section=PanelSection.COVER, headline="Acme builds tools"),
        Panel(section=PanelSection.CALL_TO_ACTION, headline=headline, body=body),
        Panel(section=PanelSection.HIGHLIGHTS, headline="Acme builds tools"),
    ]
    return Overview(
        fold=FoldType.HALF,
        design=Design(preset=Preset.PAPER, primary="#1F4E79"),
        panels=panels,
    )


def check(plan: Overview) -> None:
    check_plan(plan, get_fold_spec(FoldType.HALF), set(), contact_available=False)


def test_a_headline_of_six_words_passes() -> None:
    check(half_plan(headline="One two three four five six"))


def test_a_headline_over_six_words_is_rejected() -> None:
    with pytest.raises(ValueError, match="headline has more than 6 words"):
        check(half_plan(headline="One two three four five six seven"))


def test_a_body_of_forty_words_passes_and_forty_one_is_rejected() -> None:
    check(half_plan(body=" ".join(["word"] * 40)))
    with pytest.raises(ValueError, match="body has more than 40 words"):
        check(half_plan(body=" ".join(["word"] * 41)))


def test_a_control_character_in_copy_is_removed_when_parsed() -> None:
    panel = Panel(section=PanelSection.HIGHLIGHTS, headline="Acme\x01 builds", body="")
    assert panel.headline == "Acme builds"


def test_copy_over_the_character_limit_fails_validation() -> None:
    with pytest.raises(ValidationError):
        Panel(section=PanelSection.HIGHLIGHTS, headline="Acme", body="x" * 401)


def test_site_analysis_limits_who_we_are() -> None:
    with pytest.raises(ValidationError):
        SiteAnalysis.model_validate({"content": {"who_we_are": "x" * 601}})


def test_site_analysis_limits_the_number_of_phrases() -> None:
    with pytest.raises(ValidationError):
        SiteAnalysis.model_validate({"content": {"offerings": ["a phrase"] * 9}})


def test_contact_details_lose_control_characters() -> None:
    assert Contact(phone="+1\x01 555 0100").phone == "+1 555 0100"
