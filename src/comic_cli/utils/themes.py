from __future__ import annotations

import json
from pathlib import Path
from typing import Final, TypeAlias


SCHEMES_DIR: Final = Path(__file__).resolve().parent / "schemes"
ThemeData: TypeAlias = dict[str, str | bool]


def _load_themes() -> dict[str, ThemeData]:
    themes: dict[str, ThemeData] = {}
    for scheme_path in sorted(SCHEMES_DIR.glob("*.json")):
        theme = json.loads(scheme_path.read_text(encoding="utf-8"))
        if not isinstance(theme.get("dark"), bool):
            raise ValueError(f"Theme {scheme_path.stem!r} must define a boolean 'dark' value")
        themes[scheme_path.stem] = theme
    return themes


PRESET_THEMES: Final = _load_themes()

MATERIAL_YOU_VARIANTS: Final = (
    "content",
    "expressive",
    "fidelity",
    "fruit-salad",
    "monochrome",
    "neutral",
    "rainbow",
    "tonal-spot",
    "vibrant",
)

THEME_FAMILIES: Final[dict[str, tuple[str, ...]]] = {
    "material-you": MATERIAL_YOU_VARIANTS,
    "catppuccin": ("latte", "frappe", "macchiato", "mocha"),
    "tokyonight": ("day", "night", "moon", "storm"),
    "rose-pine": ("main", "dawn", "moon"),
    "gruvbox": ("dark", "light"),
}


def theme_names() -> tuple[str, ...]:
    return tuple(PRESET_THEMES)


def resolve_theme(family: str, variant: str | None = None) -> str:
    if family == "material-you":
        if variant not in MATERIAL_YOU_VARIANTS:
            raise ValueError(f"Unknown Material You variant: {variant}")
        return f"scheme-{variant}"
    if family in THEME_FAMILIES:
        if variant not in THEME_FAMILIES[family]:
            raise ValueError(f"Unknown {family} variant: {variant}")
        if family == "rose-pine" and variant == "main":
            return "rose-pine"
        return f"{family}-{variant}"
    if family in PRESET_THEMES and variant is None:
        return family
    raise ValueError(f"Unknown theme: {family}")
