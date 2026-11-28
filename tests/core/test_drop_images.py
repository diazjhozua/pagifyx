import pytest

from pagifyx.core.folds import check_plan, drop_unknown_images, get_fold_spec
from pagifyx.core.models import Design, FoldType, Overview, Panel, PanelSection, Preset


def plan_with_images(*image_ids: str | None) -> Overview:
    panels = [
        Panel(section=PanelSection.WHO_WE_ARE, headline="Acme builds widgets", image_id=image_id)
        for image_id in image_ids
    ]
    return Overview(
        fold=FoldType.HALF,
        design=Design(preset=Preset.PAPER, primary="#1F4E79"),
        panels=panels,
    )


def test_unknown_image_ids_are_cleared_and_known_ones_kept() -> None:
    plan = plan_with_images("photo-1", "logo", None)
    cleaned = drop_unknown_images(plan, {"photo-1"})
    assert [panel.image_id for panel in cleaned.panels] == ["photo-1", None, None]


def test_dropping_an_image_keeps_the_rest_of_the_panel() -> None:
    plan = plan_with_images("logo")
    cleaned = drop_unknown_images(plan, set())
    assert cleaned.panels[0].headline == "Acme builds widgets"
    assert cleaned.panels[0].section is PanelSection.WHO_WE_ARE


def test_the_original_plan_is_not_changed() -> None:
    plan = plan_with_images("logo")
    drop_unknown_images(plan, set())
    assert plan.panels[0].image_id == "logo"


def test_check_plan_still_rejects_an_unknown_image_when_called_directly() -> None:
    plan = Overview(
        fold=FoldType.HALF,
        design=Design(preset=Preset.PAPER, primary="#1F4E79"),
        panels=[
            Panel(section=PanelSection.WHO_WE_ARE, headline="Acme builds widgets"),
            Panel(section=PanelSection.COVER, headline="Acme builds widgets"),
            Panel(
                section=PanelSection.CALL_TO_ACTION, headline="Acme builds widgets", image_id="logo"
            ),
            Panel(section=PanelSection.HIGHLIGHTS, headline="Acme builds widgets"),
        ],
    )
    with pytest.raises(ValueError, match="unknown image 'logo'"):
        check_plan(plan, get_fold_spec(FoldType.HALF), set(), contact_available=False)
