from __future__ import annotations

from materialyoucolor.blend import Blend
from materialyoucolor.dynamiccolor.material_dynamic_colors import MaterialDynamicColors
from materialyoucolor.hct import Hct
from materialyoucolor.scheme.scheme_content import SchemeContent
from materialyoucolor.scheme.scheme_expressive import SchemeExpressive
from materialyoucolor.scheme.scheme_fidelity import SchemeFidelity
from materialyoucolor.scheme.scheme_fruit_salad import SchemeFruitSalad
from materialyoucolor.scheme.scheme_monochrome import SchemeMonochrome
from materialyoucolor.scheme.scheme_neutral import SchemeNeutral
from materialyoucolor.scheme.scheme_rainbow import SchemeRainbow
from materialyoucolor.scheme.scheme_tonal_spot import SchemeTonalSpot
from materialyoucolor.scheme.scheme_vibrant import SchemeVibrant
from materialyoucolor.utils.math_utils import difference_degrees, rotation_direction, sanitize_degrees_double


LIGHT_TERMINAL = (
    "FDF9F3", "FF6188", "A9DC76", "FC9867", "FFD866", "F47FD4", "78DCE8", "333034",
    "121212", "FF6188", "A9DC76", "FC9867", "FFD866", "F47FD4", "78DCE8", "333034",
)
DARK_TERMINAL = (
    "282828", "CC241D", "98971A", "D79921", "458588", "B16286", "689D6A", "A89984",
    "928374", "FB4934", "B8BB26", "FABD2F", "83A598", "D3869B", "8EC07C", "EBDBB2",
)
LIGHT_NAMED = (
    "DC8A78", "DD7878", "EA76CB", "8839EF", "D20F39", "E64553", "FE640B",
    "DF8E1D", "40A02B", "179299", "04A5E5", "209FB5", "1E66F5", "7287FD",
)
DARK_NAMED = (
    "F5E0DC", "F2CDCD", "F5C2E7", "CBA6F7", "F38BA8", "EBA0AC", "FAB387",
    "F9E2AF", "A6E3A1", "94E2D5", "89DCEB", "74C7EC", "89B4FA", "B4BEFE",
)
NAMED_ROLES = (
    "rosewater", "flamingo", "pink", "mauve", "red", "maroon", "peach",
    "yellow", "green", "teal", "sky", "sapphire", "blue", "lavender",
)
KDE_ROLES = {
    "klink": "2980B9",
    "kvisited": "9B59B6",
    "knegative": "DA4453",
    "kneutral": "F67400",
    "kpositive": "27AE60",
}
SCHEME_TYPES = {
    "content": SchemeContent,
    "expressive": SchemeExpressive,
    "fidelity": SchemeFidelity,
    "fruit-salad": SchemeFruitSalad,
    "fruitsalad": SchemeFruitSalad,
    "monochrome": SchemeMonochrome,
    "neutral": SchemeNeutral,
    "rainbow": SchemeRainbow,
    "tonal-spot": SchemeTonalSpot,
    "tonalspot": SchemeTonalSpot,
    "vibrant": SchemeVibrant,
}


def _hct(value: str) -> Hct:
    return Hct.from_int(int(f"FF{value.lstrip('#')}", 16))


def _snake_case(name: str) -> str:
    return "".join(f"_{character.lower()}" if character.isupper() else character for character in name)


def _grayscale(colour: Hct, light: bool) -> Hct:
    result = _darken(colour, 0.35) if light else _lighten(colour, 0.65)
    result.chroma = 0
    return result


def _mix(first: Hct, second: Hct, weight: float) -> Hct:
    return Hct.from_int(Blend.cam16_ucs(first.to_int(), second.to_int(), weight))


def _harmonize(source: Hct, target: Hct, tone_boost: float) -> Hct:
    difference = difference_degrees(source.hue, target.hue)
    rotation = min(difference * 0.8, 100)
    hue = sanitize_degrees_double(source.hue + rotation * rotation_direction(source.hue, target.hue))
    return Hct.from_hct(hue, source.chroma, source.tone * (1 + tone_boost))


def _lighten(colour: Hct, amount: float) -> Hct:
    difference = (100 - colour.tone) * amount
    return Hct.from_hct(colour.hue, colour.chroma + difference / 5, colour.tone + difference)


def _darken(colour: Hct, amount: float) -> Hct:
    difference = colour.tone * amount
    return Hct.from_hct(colour.hue, colour.chroma - difference / 5, colour.tone - difference)


def generate_material_palette(
    seed: str,
    variant: str,
    is_dark: bool,
    flavour: str = "normal",
    include_hash: bool = True,
) -> dict[str, str]:
    normalized_variant = variant.removeprefix("scheme-")
    scheme_type = SCHEME_TYPES.get(normalized_variant, SchemeVibrant)
    scheme = scheme_type(source_color_hct=_hct(seed), is_dark=is_dark, contrast_level=0.0)
    material = MaterialDynamicColors()
    colours: dict[str, Hct] = {colour.name: colour.get_hct(scheme) for colour in material.all_colors}
    colours["sourceColor"] = _hct(seed)

    primary_key = colours.get("primaryPaletteKeyColor", colours["primary"])
    for index, value in enumerate(LIGHT_TERMINAL if not is_dark else DARK_TERMINAL):
        terminal = _hct(value)
        colours[f"term{index}"] = (
            _grayscale(terminal, not is_dark)
            if normalized_variant == "monochrome"
            else _harmonize(terminal, primary_key, (0.35 if index < 8 else 0.2) * (1 if is_dark else -1))
        )

    for name, value in zip(NAMED_ROLES, LIGHT_NAMED if not is_dark else DARK_NAMED):
        named = _hct(value)
        colours[name] = (
            _grayscale(named, not is_dark)
            if normalized_variant == "monochrome"
            else _harmonize(named, primary_key, 0.05 if is_dark else -0.2)
        )

    for name, value in KDE_ROLES.items():
        colours[name] = _harmonize(_hct(value), colours["primary"], 0.1)
        colours[f"{name}Selection"] = _harmonize(_hct(value), colours["onPrimaryFixedVariant"], 0.1)
        if normalized_variant == "monochrome":
            colours[name] = _grayscale(colours[name], not is_dark)
            colours[f"{name}Selection"] = _grayscale(colours[f"{name}Selection"], not is_dark)

    if normalized_variant == "neutral":
        for colour in colours.values():
            colour.chroma = max(0, colour.chroma - 15)

    if flavour == "hard":
        for name in ("background", *(key for key in colours if key.startswith("surface"))):
            colours[name] = _darken(colours[name], 0.8) if is_dark else _lighten(colours[name], 0.4)
        colours["term0"] = _darken(colours["term0"], 0.9) if is_dark else _lighten(colours["term0"], 0.4)

    colours["text"] = colours["onBackground"]
    colours["subtext1"] = colours["onSurfaceVariant"]
    colours["subtext0"] = colours["outline"]
    for index, weight in enumerate((0.57, 0.71, 0.86)):
        colours[f"overlay{index}"] = _mix(colours["surface"], colours["outline"], weight)
    for index, weight in enumerate((0.14, 0.29, 0.43)):
        colours[f"surface{index}"] = _mix(colours["surface"], colours["outline"], weight)
    colours["base"] = colours["surface"]
    colours["mantle"] = _darken(colours["surface"], 0.03)
    colours["crust"] = _darken(colours["surface"], 0.05)

    if flavour == "hard":
        for name in ("base", "mantle", "crust"):
            colours[name] = _darken(colours[name], 0.9) if is_dark else _lighten(colours[name], 0.4)
        for index in range(3):
            colours[f"overlay{index}"] = _darken(colours[f"overlay{index}"], 0.8) if is_dark else _lighten(colours[f"overlay{index}"], 0.4)
            colours[f"surface{index}"] = _darken(colours[f"surface{index}"], 0.8) if is_dark else _lighten(colours[f"surface{index}"], 0.4)

    success = {
        "success": "B5CCBA" if is_dark else "4F6354",
        "onSuccess": "213528" if is_dark else "FFFFFF",
        "successContainer": "374B3E" if is_dark else "D1E8D5",
        "onSuccessContainer": "D1E9D6" if is_dark else "0C1F13",
    }
    colours.update({name: _hct(value) for name, value in success.items()})

    prefix = "#" if include_hash else ""
    result = {_snake_case(name): f"{prefix}{colour.to_int() & 0xFFFFFF:06x}" for name, colour in colours.items()}
    tones = (0, 5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 70, 80, 90, 95, 98, 99, 100)
    tonal_palettes = {
        "error": scheme.error_palette,
        "neutral": scheme.neutral_palette,
        "neutral_variant": scheme.neutral_variant_palette,
        "primary": scheme.primary_palette,
        "secondary": scheme.secondary_palette,
        "tertiary": scheme.tertiary_palette,
    }
    for palette_name, tonal_palette in tonal_palettes.items():
        for tone in tones:
            result[f"palette_{palette_name}{tone}"] = f"{prefix}{tonal_palette.tone(tone) & 0xFFFFFF:06x}"
    result.update({f"base{index:02x}": result[f"term{index}"] for index in range(16)})
    result["foreground"] = result["on_background"]
    result["accent"] = result["primary"]
    result["warning"] = result["yellow"]
    result["background_variant"] = result["surface_container_low"]
    return result
