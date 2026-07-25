from __future__ import annotations

NEUTRAL_COLOURS = {"black", "white", "ivory", "beige", "grey", "navy"}
COLOUR_FAMILY_BY_COLOUR = {
    "black": "black",
    "white": "white",
    "ivory": "white",
    "navy": "blue",
    "blue": "blue",
    "teal": "blue",
    "pink": "pink",
    "blush pink": "pink",
    "pastel pink": "pink",
    "red": "red",
    "wine": "red",
    "maroon": "red",
    "green": "green",
    "olive": "green",
    "yellow": "yellow",
    "mustard": "yellow",
    "beige": "neutrals",
    "brown": "earthy",
    "purple": "purple",
    "lavender": "purple",
    "orange": "warm",
    "coral": "warm",
    "gold": "metallic",
    "silver": "metallic",
    "grey": "grey",
}
HARMONY_BY_FAMILY = {
    "pink": {"red", "purple", "white", "neutrals", "metallic"},
    "red": {"pink", "black", "white", "metallic", "neutrals"},
    "blue": {"white", "black", "grey", "neutrals", "green"},
    "green": {"earthy", "yellow", "white", "neutrals", "blue"},
    "yellow": {"green", "earthy", "white", "neutrals", "metallic"},
    "purple": {"pink", "white", "black", "metallic"},
    "warm": {"pink", "red", "yellow", "earthy", "neutrals"},
    "earthy": {"green", "yellow", "warm", "neutrals"},
    "metallic": {"pink", "red", "black", "white", "purple"},
}


def colour_family(colour: str | None, explicit_family: str | None = None) -> str:
    if explicit_family:
        return explicit_family.strip().lower().replace(" ", "-")
    return COLOUR_FAMILY_BY_COLOUR.get((colour or "").strip().lower(), "")


def harmonises_with_preference(
    colour: str | None,
    family: str | None,
    preferred_colours: list[str],
) -> bool:
    item_family = colour_family(colour, family)
    for preference in preferred_colours:
        preferred_family = colour_family(preference)
        if item_family in HARMONY_BY_FAMILY.get(preferred_family, set()):
            return True
    return False


def is_neutral_colour(colour: str | None, family: str | None = None) -> bool:
    normalized = (colour or "").strip().lower()
    return normalized in NEUTRAL_COLOURS or colour_family(colour, family) in {
        "black",
        "white",
        "grey",
        "neutrals",
    }
