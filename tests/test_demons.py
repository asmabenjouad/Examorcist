from app.render.demons import demon_svg


def test_no_demon_at_level_zero():
    assert demon_svg("Demon", 0) == ""


def test_each_species_renders_svg_with_label():
    for name in ("Spectre", "Phantom", "Ghoul", "Demon"):
        svg = str(demon_svg(name, 3))
        assert svg.startswith("<svg") and f"{name}, level 3" in svg


def test_level_is_capped_at_five():
    assert "level 5" in str(demon_svg("Demon", 9))


def test_unknown_species_falls_back():
    assert "<svg" in str(demon_svg("???", 2))
