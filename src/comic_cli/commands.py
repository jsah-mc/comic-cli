from __future__ import annotations

import json
import sys
from argparse import Namespace
from pathlib import Path
from typing import Any

from comic_cli.utils.ai import AI
from comic_cli.utils.colors import ColorGen
from comic_cli.utils.templates import TemplateGenerator
from comic_cli.utils.themes import PRESET_THEMES, THEME_FAMILIES, resolve_theme, theme_names
from comic_cli.utils.wallpaper import ImageColorExtractor, WallpaperManager


class Command:
    def __init__(self, args: Namespace) -> None:
        self.args = args
        self.timeout_tracker: dict[str, float] = {}
        self.window_rules = self._load_window_rules()

    def _load_window_rules(self) -> dict[str, Any]:
        return {}

    def execute(self) -> int:
        raise NotImplementedError


class WallpaperCommand(Command):
    def _config_dir(self) -> Path:
        return Path.home() / ".config" / "comic-cli"

    def _wallpaper_path(self) -> Path:
        return self._config_dir() / "wallpaper"

    def _colors_path(self) -> Path:
        return self._config_dir() / "colors.json"

    def _config_file(self) -> Path:
        return Path.home() / ".config" / "comic" / "settings.json"

    def execute(self) -> int:
        wallpaper = WallpaperManager(self._wallpaper_path(), extractor_type=ImageColorExtractor)

        if getattr(self.args, "wallpaper_command", None) == "get":
            wallpaper_path = wallpaper.read()
            if wallpaper_path is None:
                raise FileNotFoundError("No wallpaper has been set yet.")
            print(str(wallpaper_path))
            return 0

        if getattr(self.args, "wallpaper_command", None) == "set":
            image_path = getattr(self.args, "image_path", None)
            if not image_path:
                raise ValueError("An image path is required for wallpaper set.")
            image_file, color = wallpaper.set(image_path)
            palette = ColorGen(color).generate_to_file(
                self._colors_path(),
                settings_path=self._config_file(),
            )
            TemplateGenerator(
                config_dir=self._config_dir(),
                config_file=self._config_file(),
            ).generate(palette, image=image_file)
            print(str(image_file))
            wallpaper.apply(image_file)
            return 0

        raise ValueError("Unsupported wallpaper subcommand")


class ThemeCommand(Command):
    def _config_dir(self) -> Path:
        return Path.home() / ".config" / "comic-cli"

    def _config_file(self) -> Path:
        return Path.home() / ".config" / "comic" / "settings.json"

    def _wallpaper_path(self) -> Path:
        return self._config_dir() / "wallpaper"

    def _read_settings(self) -> dict[str, Any]:
        if not self._config_file().exists():
            return {}
        return json.loads(self._config_file().read_text(encoding="utf-8"))

    def execute(self) -> int:
        action = getattr(self.args, "theme_command", None)
        if action == "list":
            families = tuple(sorted(THEME_FAMILIES))
            standalone = tuple(
                name
                for name in theme_names()
                if not any(name == family or name.startswith(f"{family}-") for family in families)
            )
            print("\n".join((*families, *standalone)))
            return 0

        if action == "variants":
            print("\n".join(THEME_FAMILIES[getattr(self.args, "family")]))
            return 0

        settings = self._read_settings()
        if action == "get":
            appearance = settings.get("appearance", {})
            print(appearance.get("themePreset") or appearance.get("colorScheme", "scheme-content"))
            return 0

        if action == "set":
            family = getattr(self.args, "theme_family", "")
            variant = getattr(self.args, "theme_variant", None)
            name = resolve_theme(family, variant)

            appearance = settings.setdefault("appearance", {})
            if name.startswith("scheme-"):
                appearance["colorScheme"] = name
                appearance["themeFlavour"] = getattr(self.args, "flavour", "normal")
                appearance.pop("themePreset", None)
            else:
                appearance["themePreset"] = name
                appearance["theme"] = "dark" if PRESET_THEMES[name]["dark"] else "light"
                if not str(appearance.get("colorScheme", "")).startswith("scheme-"):
                    appearance["colorScheme"] = "scheme-content"
            config_file = self._config_file()
            config_file.parent.mkdir(parents=True, exist_ok=True)
            config_file.write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")

            wallpaper = WallpaperManager(self._wallpaper_path()).read()
            palette = ColorGen("#000000").generate_to_file(
                self._config_dir() / "colors.json",
                settings_path=config_file,
            )
            TemplateGenerator(self._config_dir(), config_file=config_file).generate(palette, image=wallpaper)
            print(name)
            return 0

        raise ValueError("Unsupported theme subcommand")


class AICommand(Command):
    def execute(self) -> int:
        prompt = " ".join(getattr(self.args, "prompt", ())).strip()
        if not prompt:
            raise ValueError("A prompt is required.")

        ai = AI(
            provider=getattr(self.args, "provider", "gemini"),
            model_name=getattr(self.args, "model", "gemini-2.5-flash"),
            system_prompt=getattr(self.args, "system_prompt"),
        )
        for chunk in ai.stream(prompt):
            sys.stdout.write(chunk)
            sys.stdout.flush()
        sys.stdout.write("\n")
        return 0
