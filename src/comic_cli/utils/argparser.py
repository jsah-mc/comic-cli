import argparse

from comic_cli.utils.ai import DEFAULT_SYSTEM_PROMPT
from comic_cli.utils.themes import PRESET_THEMES, THEME_FAMILIES


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Manage comic wallpaper and color generation")
    subparsers = parser.add_subparsers(dest="command")

    wallpaper_parser = subparsers.add_parser("wallpaper", help="Manage the current wallpaper")
    wallpaper_subparsers = wallpaper_parser.add_subparsers(dest="wallpaper_command")
    wallpaper_subparsers.required = True

    wallpaper_subparsers.add_parser("get", help="Print the currently stored wallpaper path")

    wallpaper_set = wallpaper_subparsers.add_parser("set", help="Store a wallpaper and generate colors")
    wallpaper_set.add_argument("image_path", help="Path to the image to use as wallpaper")

    theme_parser = subparsers.add_parser("theme", help="Manage named color themes")
    theme_subparsers = theme_parser.add_subparsers(dest="theme_command")
    theme_subparsers.required = True
    theme_subparsers.add_parser("list", help="List available named themes")
    theme_subparsers.add_parser("get", help="Print the selected theme")
    theme_variants = theme_subparsers.add_parser("variants", help="List variants for a theme family")
    theme_variants.add_argument("family", choices=sorted(THEME_FAMILIES))

    theme_set = theme_subparsers.add_parser("set", help="Select and generate a named theme")
    theme_choices = theme_set.add_subparsers(dest="theme_family")
    theme_choices.required = True
    for family, variants in THEME_FAMILIES.items():
        family_parser = theme_choices.add_parser(family)
        variant_parsers = family_parser.add_subparsers(dest="theme_variant")
        variant_parsers.required = family != "rose-pine"
        if family == "rose-pine":
            family_parser.set_defaults(theme_variant="main")
        for variant in variants:
            variant_parser = variant_parsers.add_parser(variant)
            if family == "material-you":
                variant_parser.add_argument(
                    "--flavour",
                    choices=("normal", "hard"),
                    default="normal",
                    help="Surface contrast flavour",
                )

    # Preserve `theme set catppuccin-mocha` and the other original names.
    for name in sorted(PRESET_THEMES.keys() - THEME_FAMILIES.keys()):
        theme_choices.add_parser(name)

    ai_parser = subparsers.add_parser("ai", help="Send a prompt to an AI model")
    ai_parser.add_argument("prompt", nargs="+", help="Prompt to send")
    ai_parser.add_argument(
        "--provider",
        choices=("gemini",),
        default="gemini",
        help="AI provider (default: gemini)",
    )
    ai_parser.add_argument(
        "--model",
        default="gemini-2.5-flash",
        help="Model name (default: gemini-2.5-flash)",
    )
    ai_parser.add_argument(
        "--system-prompt",
        default=DEFAULT_SYSTEM_PROMPT,
        help="Override the AI system instruction",
    )

    return parser
