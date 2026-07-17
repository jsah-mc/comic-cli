from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Dict, Tuple

from comic_cli.utils.material import generate_material_palette
from comic_cli.utils.themes import PRESET_THEMES

try:
    from materialyoucolor.palettes.core_palette import CorePalette
    from materialyoucolor.palettes.tonal_palette import TonalPalette
except ImportError:  # pragma: no cover - fallback for older/newer package layouts
    CorePalette = None


class ColorGen:
    """Generate a simple color palette from a seed color."""

    def __init__(self, hex_color: str):
        self.hex_color = hex_color.lstrip("#")
        self.source_rgb = self._hex_to_rgb(self.hex_color)

    def _hex_to_rgb(self, hex_color: str) -> Tuple[int, int, int]:
        hex_color = hex_color if len(hex_color) == 6 else f"{hex_color:0>6}"
        return tuple(int(hex_color[i : i + 2], 16) for i in (0, 2, 4))

    def _rgb_to_hex(self, rgb: Tuple[int, int, int]) -> str:
        return "#{:02x}{:02x}{:02x}".format(*rgb)

    def _mix(self, color: Tuple[int, int, int], amount: float) -> Tuple[int, int, int]:
        return tuple(int(max(0, min(255, round(channel + (255 - channel) * amount)))) for channel in color)

    def _shade(self, color: Tuple[int, int, int], amount: float) -> Tuple[int, int, int]:
        return tuple(int(max(0, min(255, round(channel * (1 - amount))))) for channel in color)

    def _normalize_hex(self, color: str) -> str:
        color = color.lstrip("#")
        return color if len(color) == 6 else f"{color:0>6}"

    def _format_hex(self, color: str, include_hash: bool) -> str:
        return f"{'#' if include_hash else ''}{self._normalize_hex(color)}"

    def _lighten_hex(self, color: str, amount: float = 0.70) -> str:
        color = self._normalize_hex(color)
        rgb = tuple(int(color[i : i + 2], 16) for i in (0, 2, 4))
        lightened = tuple(int(max(0, min(255, round(channel + (255 - channel) * amount)))) for channel in rgb)
        return self._rgb_to_hex(lightened)

    def _contrast_text_color(self, color: str) -> str:
        color = self._normalize_hex(color)
        rgb = tuple(int(color[i : i + 2], 16) for i in (0, 2, 4))
        luminance = (0.2126 * rgb[0] + 0.7152 * rgb[1] + 0.0722 * rgb[2]) / 255.0
        return "#000000" if luminance > 0.5 else "#ffffff"

    def _add_md3_tokens(self, palette: Dict[str, str], is_dark: bool, include_hash: bool) -> Dict[str, str]:
        primary = palette.get("accent") or palette.get("base13") or "#000000"
        secondary = palette.get("base12") or "#3b82f6"
        tertiary = palette.get("base14") or "#a855f7"
        background = palette.get("background") or palette.get("base00") or "#000000"
        surface = palette.get("base01") or background
        surface_variant = palette.get("base02") or surface
        outline = palette.get("base04") or "#8a8a8a"
        outline_variant = palette.get("base03") or "#c4c4c4"

        primary_container = self._lighten_hex(primary, amount=0.20 if is_dark else 0.45)
        on_primary_container = self._contrast_text_color(primary_container)
        inverse_primary = self._lighten_hex(primary, amount=0.35 if is_dark else 0.10)
        secondary_container = self._lighten_hex(secondary, amount=0.20 if is_dark else 0.45)
        tertiary_container = self._lighten_hex(tertiary, amount=0.20 if is_dark else 0.45)
        surface = self._lighten_hex(surface, amount=0.10) if is_dark else surface

        md3_tokens = {
            "primary": primary,
            "on_primary": self._contrast_text_color(primary),
            "primary_container": primary_container,
            "on_primary_container": on_primary_container,
            "inverse_primary": inverse_primary,
            "secondary": secondary,
            "on_secondary": self._contrast_text_color(secondary),
            "secondary_container": secondary_container,
            "on_secondary_container": self._contrast_text_color(secondary_container),
            "tertiary": tertiary,
            "on_tertiary": self._contrast_text_color(tertiary),
            "tertiary_container": tertiary_container,
            "on_tertiary_container": self._contrast_text_color(tertiary_container),
            "error": palette.get("error") or "#ff0000",
            "on_error": self._contrast_text_color(palette.get("error") or "#ff0000"),
            "surface": surface,
            "on_surface": self._contrast_text_color(surface),
            "surface_variant": surface_variant,
            "on_surface_variant": self._contrast_text_color(surface_variant),
            "outline": outline,
            "outline_variant": outline_variant,
            "surface_tint": primary,
            "background": background,
            "on_background": self._contrast_text_color(background),
            "shadow": "#000000",
            "scrim": "#000000",
        }

        return {key: self._format_hex(value, include_hash) for key, value in md3_tokens.items()}

    @staticmethod
    def _snake_case(name: str) -> str:
        return "".join(f"_{character.lower()}" if character.isupper() else character for character in name)

    def _material_roles(
        self,
        is_dark: bool,
        include_hash: bool,
        scheme: str,
        flavour: str,
    ) -> Dict[str, str]:
        return generate_material_palette(
            self.hex_color,
            scheme,
            is_dark,
            flavour=flavour,
            include_hash=include_hash,
        )

    def _preset_palette(self, name: str, include_hash: bool) -> Dict[str, str]:
        theme = PRESET_THEMES[name]

        def value(role: str) -> str:
            return self._format_hex(theme[role], include_hash)

        def contrast(role: str) -> str:
            return self._format_hex(self._contrast_text_color(theme[role]), include_hash)

        roles = {
            "background": value("background"),
            "background_variant": value("surface"),
            "foreground": value("foreground"),
            "on_background": value("foreground"),
            "surface": value("background"),
            "on_surface": value("foreground"),
            "surface_dim": value("background"),
            "surface_bright": value("overlay"),
            "surface_variant": value("overlay"),
            "on_surface_variant": value("foreground"),
            "surface_container_lowest": value("background"),
            "surface_container_low": value("surface"),
            "surface_container": value("surface"),
            "surface_container_high": value("overlay"),
            "surface_container_highest": value("overlay"),
            "outline": value("muted"),
            "outline_variant": value("overlay"),
            "primary": value("primary"),
            "on_primary": contrast("primary"),
            "primary_container": value("overlay"),
            "on_primary_container": value("foreground"),
            "primary_fixed": value("primary"),
            "primary_fixed_dim": value("primary"),
            "on_primary_fixed": contrast("primary"),
            "on_primary_fixed_variant": value("foreground"),
            "secondary": value("secondary"),
            "on_secondary": contrast("secondary"),
            "secondary_container": value("overlay"),
            "on_secondary_container": value("foreground"),
            "secondary_fixed": value("secondary"),
            "secondary_fixed_dim": value("secondary"),
            "on_secondary_fixed": contrast("secondary"),
            "on_secondary_fixed_variant": value("foreground"),
            "tertiary": value("tertiary"),
            "on_tertiary": contrast("tertiary"),
            "tertiary_container": value("overlay"),
            "on_tertiary_container": value("foreground"),
            "tertiary_fixed": value("tertiary"),
            "tertiary_fixed_dim": value("tertiary"),
            "on_tertiary_fixed": contrast("tertiary"),
            "on_tertiary_fixed_variant": value("foreground"),
            "error": value("error"),
            "on_error": contrast("error"),
            "error_container": value("overlay"),
            "on_error_container": value("foreground"),
            "surface_tint": value("primary"),
            "source_color": value("primary"),
            "inverse_surface": value("foreground"),
            "inverse_on_surface": value("background"),
            "inverse_primary": value("primary"),
            "shadow": self._format_hex("#000000", include_hash),
            "scrim": self._format_hex("#000000", include_hash),
            "accent": value("primary"),
            "warning": value("warning"),
            "success": value("success"),
        }
        terminal = (
            "background", "error", "success", "warning", "primary", "secondary", "tertiary", "foreground",
            "muted", "error", "success", "warning", "primary", "secondary", "tertiary", "foreground",
        )
        roles.update({f"base{index:02x}": value(role) for index, role in enumerate(terminal)})
        tones = (0, 5, 10, 15, 20, 25, 30, 35, 40, 50, 60, 70, 80, 90, 95, 98, 99, 100)
        tonal_sources = {
            "error": theme["error"],
            "neutral": theme["background"],
            "neutral_variant": theme["surface"],
            "primary": theme["primary"],
            "secondary": theme["secondary"],
            "tertiary": theme["tertiary"],
        }
        for palette_name, source in tonal_sources.items():
            tonal_palette = TonalPalette.from_int(int(f"FF{source.lstrip('#')}", 16))
            for tone in tones:
                roles[f"palette_{palette_name}{tone}"] = self._format_hex(
                    f"{tonal_palette.tone(tone) & 0xFFFFFF:06x}",
                    include_hash,
                )
        return roles

    def generate(
        self,
        is_dark: bool = True,
        include_hash: bool = True,
        scheme: str = "content",
        flavour: str = "normal",
    ) -> Dict[str, str]:
        normalized_scheme = scheme.removeprefix("scheme-")
        if normalized_scheme in PRESET_THEMES:
            return self._preset_palette(normalized_scheme, include_hash)
        if CorePalette is not None:
            source_argb = int(f"FF{self.hex_color}", 16)
            palette = CorePalette.of(source_argb)
            tones = {
                "base00": palette.n1.tone(6),
                "base01": palette.n1.tone(12),
                "base02": palette.n2.tone(20),
                "base03": palette.n2.tone(40),
                "base04": palette.n2.tone(70),
                "base05": palette.n1.tone(85),
                "base06": palette.n1.tone(94),
                "base07": palette.n1.tone(99),
                "base08": palette.a1.tone(70),
                "base09": palette.a3.tone(60),
                "base10": palette.a2.tone(70),
                "base11": palette.a1.tone(80),
                "base12": palette.a2.tone(80),
                "base13": palette.a1.tone(60),
                "base14": palette.a3.tone(70),
                "base15": palette.a3.tone(80),
            }
            result = {}
            for key, argb in tones.items():
                value = argb & 0xFFFFFF
                result[key] = f"{'#' if include_hash else ''}{value:06x}"
            return {**result, **self._material_roles(is_dark, include_hash, scheme, flavour)}

        base = self.source_rgb
        if is_dark:
            palette = {
                "base00": self._shade(base, 0.75),
                "base01": self._shade(base, 0.60),
                "base02": self._shade(base, 0.45),
                "base03": self._shade(base, 0.30),
                "base04": self._shade(base, 0.15),
                "base05": self._mix(base, 0.20),
                "base06": self._mix(base, 0.40),
                "base07": self._mix(base, 0.70),
                "base08": self._shade((255, 0, 0), 0.10),
                "base09": self._shade((255, 165, 0), 0.10),
                "base10": self._shade((255, 255, 0), 0.10),
                "base11": self._shade((0, 200, 0), 0.05),
                "base12": self._shade((0, 180, 255), 0.10),
                "base13": self._shade((0, 120, 255), 0.10),
                "base14": self._shade((200, 0, 200), 0.10),
                "base15": self._shade((255, 255, 255), 0.20),
            }
        else:
            palette = {
                "base00": self._mix(base, 0.90),
                "base01": self._mix(base, 0.75),
                "base02": self._mix(base, 0.60),
                "base03": self._mix(base, 0.40),
                "base04": self._mix(base, 0.25),
                "base05": self._shade(base, 0.25),
                "base06": self._shade(base, 0.40),
                "base07": self._shade(base, 0.55),
                "base08": (220, 80, 80),
                "base09": (220, 150, 80),
                "base10": (220, 200, 80),
                "base11": (80, 190, 80),
                "base12": (80, 180, 220),
                "base13": (80, 120, 220),
                "base14": (200, 100, 200),
                "base15": (70, 70, 70),
            }

        formatted = {}
        for key, rgb in palette.items():
            formatted[key] = f"{'#' if include_hash else ''}{self._rgb_to_hex(rgb)[1:]}"
        formatted["background"] = formatted["base00"]
        formatted["background_variant"] = formatted["base01"]
        formatted["foreground"] = formatted["base05"]
        if is_dark:
            formatted["error"] = self._lighten_hex(formatted["base08"])
            formatted["accent"] = self._lighten_hex(formatted["base13"])
            formatted["warning"] = self._lighten_hex(formatted["base10"])
            formatted["success"] = self._lighten_hex(formatted["base11"])
        else:
            formatted["error"] = formatted["base08"]
            formatted["accent"] = formatted["base13"]
            formatted["warning"] = formatted["base10"]
            formatted["success"] = formatted["base11"]
        return {**formatted, **self._add_md3_tokens(formatted, is_dark, include_hash)}

    def generate_to_file(
        self,
        output_path: str | Path,
        is_dark: bool = True,
        include_hash: bool = True,
        scheme: str = "content",
        flavour: str = "normal",
        settings_path: str | Path | None = None,
    ) -> Dict[str, str]:
        if settings_path and Path(settings_path).exists():
            settings = json.loads(Path(settings_path).read_text(encoding="utf-8"))
            appearance = settings.get("appearance", {})
            is_dark = appearance.get("theme", "dark") == "dark"
            scheme = appearance.get("themePreset") or appearance.get("colorScheme", scheme)
            flavour = appearance.get("themeFlavour", flavour)
        palette = self.generate(
            is_dark=is_dark,
            include_hash=include_hash,
            scheme=scheme,
            flavour=flavour,
        )
        output = Path(output_path).expanduser()
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(json.dumps(palette, indent=2), encoding="utf-8")
        return palette
