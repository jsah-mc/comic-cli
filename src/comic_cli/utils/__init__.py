"""Utility package for comic-cli."""

from comic_cli.utils.colors import ColorGen
from comic_cli.utils.templates import TemplateGenerator, TemplateRenderer
from comic_cli.utils.themes import MATERIAL_YOU_VARIANTS, PRESET_THEMES, THEME_FAMILIES, resolve_theme, theme_names
from comic_cli.utils.wallpaper import ImageColorExtractor, WallpaperColorExtractor, WallpaperManager

__all__ = [
    "ColorGen",
    "TemplateGenerator",
    "TemplateRenderer",
    "ImageColorExtractor",
    "WallpaperColorExtractor",
    "WallpaperManager",
    "PRESET_THEMES",
    "theme_names",
    "MATERIAL_YOU_VARIANTS",
    "THEME_FAMILIES",
    "resolve_theme",
]
