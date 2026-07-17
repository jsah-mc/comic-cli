from __future__ import annotations

import json
import re
import shutil
import subprocess
from colorsys import hls_to_rgb, rgb_to_hls
from pathlib import Path
from typing import Any, Mapping


def gen_conf(colours: Mapping[str, str]) -> str:
    conf = ""
    for name, colour in colours.items():
        conf += f"${name} = {colour}\n"
    return conf


def _adjust_color(color: str, operation: str, amount: float) -> str:
    value = color.lstrip("#")
    if len(value) != 6:
        return color
    red, green, blue = (int(value[index : index + 2], 16) / 255 for index in (0, 2, 4))
    hue, lightness, saturation = rgb_to_hls(red, green, blue)
    if operation == "saturate":
        saturation = min(1.0, saturation + amount / 100)
    elif operation == "auto_lightness":
        lightness = min(1.0, lightness + amount / 100)
    red, green, blue = hls_to_rgb(hue, lightness, saturation)
    return f"#{round(red * 255):02x}{round(green * 255):02x}{round(blue * 255):02x}"


def _render_matugen_expression(
    expression: str,
    colours: Mapping[str, str],
    image: str | Path | None,
) -> str | None:
    parts = [part.strip() for part in expression.split("|")]
    source = parts[0]
    if source == "image":
        return str(image) if image is not None else ""

    match = re.fullmatch(r"colors\.([A-Za-z0-9_]+)\.default\.hex", source)
    if not match or match.group(1) not in colours:
        return None

    color = colours[match.group(1)]
    for filter_expression in parts[1:]:
        filter_match = re.fullmatch(
            r"(saturate|auto_lightness)\s*:\s*(-?\d+(?:\.\d+)?)(?:\s*,\s*hsl)?",
            filter_expression,
        )
        if filter_match:
            color = _adjust_color(color, filter_match.group(1), float(filter_match.group(2)))
    return color


def gen_replace(
    colours: Mapping[str, str],
    template: Path,
    hash: bool = False,
    image: str | Path | None = None,
) -> str:
    new_template = template.read_text(encoding="utf-8")

    def replace_expression(match: re.Match[str]) -> str:
        rendered = _render_matugen_expression(match.group(1).strip(), colours, image)
        return rendered if rendered is not None else match.group(0)

    new_template = re.sub(r"\{\{\s*(.*?)\s*\}\}", replace_expression, new_template)
    for name, colour in colours.items():
        replacement = f"#{colour}" if hash else colour
        new_template = re.sub(rf"\{{\{{\s*\${re.escape(name)}\s*\}}}}", replacement, new_template)
        new_template = re.sub(rf"\{{\{{{re.escape(name)}}}}}", replacement, new_template)
        new_template = re.sub(rf"(?<![A-Za-z0-9_])\${re.escape(name)}(?![A-Za-z0-9_:])", replacement, new_template)
    return new_template


class TemplateRenderer:
    def __init__(self, template_dir: str | Path | None = None) -> None:
        self.template_dir = Path(template_dir or Path(__file__).resolve().parent / "templates")

    def list_templates(self) -> list[str]:
        if not self.template_dir.exists():
            return []
        return sorted(path.name for path in self.template_dir.iterdir() if path.is_file())

    def _resolve_template(self, template_name: str) -> Path:
        template_path = self.template_dir / template_name
        if not template_path.exists():
            raise FileNotFoundError(f"Template not found: {template_path}")
        return template_path

    def render_template(
        self,
        template_name: str,
        values: Mapping[str, str],
        image: str | Path | None = None,
    ) -> str:
        template_path = self._resolve_template(template_name)
        return gen_replace(dict(values), template_path, image=image)

    def render_to_file(
        self,
        template_name: str,
        values: Mapping[str, str],
        output_path: str | Path,
        image: str | Path | None = None,
    ) -> Path:
        rendered = self.render_template(template_name, values, image=image)
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = output.with_name(f".{output.name}.tmp")
        temporary.write_text(rendered, encoding="utf-8")
        temporary.replace(output)
        return output


class TemplateGenerator:
    """Generate all configured theme files from a colour palette."""

    def __init__(
        self,
        config_dir: str | Path,
        config_file: str | Path | None = None,
        template_dir: str | Path | None = None,
    ) -> None:
        self.config_dir = Path(config_dir)
        self.config_file = Path(config_file) if config_file else Path.home() / ".config" / "comic" / "settings.json"
        self.renderer = TemplateRenderer(template_dir)

    def _home_dir(self) -> Path:
        if self.config_dir.parent.name == ".config":
            return self.config_dir.parent.parent
        return self.config_dir.parent

    def _load_config(self) -> dict[str, Any]:
        if not self.config_file.exists():
            return {}
        return json.loads(self.config_file.read_text(encoding="utf-8"))

    def _resolve_output_path(self, output_path: str | Path | None, fallback: Path) -> Path:
        if not output_path:
            return fallback
        path = Path(output_path).expanduser()
        if not path.is_absolute():
            path = self.config_dir / path
        return path

    @staticmethod
    def _configured_output(config: object) -> str | Path | None:
        return config.get("output") if isinstance(config, dict) else None

    @staticmethod
    def _write_quickshell_palette(palette: Mapping[str, str], output: Path) -> None:
        md3_roles = (
            "background", "error", "error_container", "inverse_on_surface", "inverse_primary",
            "inverse_surface", "on_background", "on_error", "on_error_container", "on_primary",
            "on_primary_container", "on_primary_fixed", "on_primary_fixed_variant", "on_secondary",
            "on_secondary_container", "on_secondary_fixed", "on_secondary_fixed_variant", "on_surface",
            "on_surface_variant", "on_tertiary", "on_tertiary_container", "on_tertiary_fixed",
            "on_tertiary_fixed_variant", "outline", "outline_variant", "primary", "primary_container",
            "primary_fixed", "primary_fixed_dim", "scrim", "secondary", "secondary_container",
            "secondary_fixed", "secondary_fixed_dim", "shadow", "source_color", "surface",
            "surface_bright", "surface_container", "surface_container_high", "surface_container_highest",
            "surface_container_low", "surface_container_lowest", "surface_dim", "surface_tint",
            "surface_variant", "tertiary", "tertiary_container", "tertiary_fixed", "tertiary_fixed_dim",
        )
        payload = {
            "md3": {role: palette[role] for role in md3_roles if role in palette},
            "palette": {
                key.removeprefix("palette_"): value
                for key, value in palette.items()
                if key.startswith("palette_")
            },
            "base16": {
                f"base{index:02x}": palette[f"base{index:02x}"]
                for index in range(16)
                if f"base{index:02x}" in palette
            },
        }
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = output.with_name(f".{output.name}.tmp")
        temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        temporary.replace(output)

    @staticmethod
    def _activate_qt_scheme(qt_dir: Path, scheme_path: Path) -> None:
        config_path = qt_dir / f"{qt_dir.name}.conf"
        if not config_path.exists():
            return
        content = config_path.read_text(encoding="utf-8")
        setting = f"color_scheme_path={scheme_path}"
        if re.search(r"(?m)^color_scheme_path=.*$", content):
            content = re.sub(r"(?m)^color_scheme_path=.*$", setting, content)
        else:
            content = content.replace("[Appearance]", f"[Appearance]\n{setting}", 1)
        config_path.write_text(content, encoding="utf-8")

    def _apply_kde_color_scheme(self, scheme_path: Path) -> None:
        apply_command = shutil.which("plasma-apply-colorscheme")
        if apply_command and self._home_dir() == Path.home():
            kdeglobals = self.config_dir.parent / "kdeglobals"
            if kdeglobals.exists():
                content = kdeglobals.read_text(encoding="utf-8")
                content = re.sub(
                    r"(?m)^ColorScheme=Comic$",
                    "ColorScheme=",
                    content,
                    count=1,
                )
                kdeglobals.write_text(content, encoding="utf-8")
            subprocess.run([apply_command, str(scheme_path)], check=False)

    def generate(self, palette: Mapping[str, str], image: str | Path | None = None) -> None:
        templates_config = self._load_config().get("templates", {})

        hypr_config = templates_config.get("hypr", True)
        if hypr_config is not False:
            output_path = self._resolve_output_path(
                self._configured_output(hypr_config),
                self.config_dir / "hypr.lua",
            )
            self.renderer.render_to_file("hypr.lua", palette, output_path)
            self.renderer.render_to_file(
                "hypr.lua",
                palette,
                self.config_dir.parent / "hypr" / "modules" / "colors.lua",
            )

        kitty_config = templates_config.get("kitty", True)
        if kitty_config is not False:
            output_path = self._resolve_output_path(
                self._configured_output(kitty_config),
                self.config_dir / "kitty.conf",
            )
            self.renderer.render_to_file("kitty.conf", palette, output_path)
            self.renderer.render_to_file(
                "kitty.conf",
                palette,
                self.config_dir.parent / "kitty" / "colors.conf",
            )

        quickshell_config = templates_config.get("quickshell", True)
        if quickshell_config is not False:
            output_path = self._resolve_output_path(
                self._configured_output(quickshell_config),
                self._home_dir() / ".local" / "state" / "quickshell" / "generated" / "colors.json",
            )
            self._write_quickshell_palette(palette, output_path)

        vscode_colors_config = templates_config.get("vscode_colors", True)
        if vscode_colors_config is not False:
            output_path = self._resolve_output_path(
                self._configured_output(vscode_colors_config),
                self._home_dir() / ".cache" / "matugen" / "vscode-colors",
            )
            self.renderer.render_to_file("vscode-colors", palette, output_path, image=image)

        vscode_json_config = templates_config.get("vscode_colors_json", True)
        if vscode_json_config is not False:
            output_path = self._resolve_output_path(
                self._configured_output(vscode_json_config),
                self._home_dir() / ".cache" / "matugen" / "vscode-colors.json",
            )
            self.renderer.render_to_file("vscode-colors.json", palette, output_path, image=image)

        gtk_config = templates_config.get("gtk", True)
        if gtk_config is not False:
            output_path = self._resolve_output_path(
                self._configured_output(gtk_config),
                self.config_dir / "colors.css",
            )
            self.renderer.render_to_file("gtk.css", palette, output_path)
            self.renderer.render_to_file(
                "gtk.css",
                palette,
                self.config_dir.parent / "gtk-3.0" / "colors.css",
            )
            self.renderer.render_to_file(
                "gtk.css",
                palette,
                self.config_dir.parent / "gtk-4.0" / "colors.css",
            )
            self.renderer.render_to_file(
                "gtk.css",
                palette,
                self.config_dir.parent / "gtk-3.0" / "gtk.css",
            )
            self.renderer.render_to_file(
                "gtk.css",
                palette,
                self.config_dir.parent / "gtk-4.0" / "gtk.css",
            )

        qt_config = templates_config.get("qt", True)
        if qt_config is not False:
            kde_scheme_path = self._home_dir() / ".local" / "share" / "color-schemes" / "Comic.colors"
            self.renderer.render_to_file("kde.colors", palette, kde_scheme_path)
            self._apply_kde_color_scheme(kde_scheme_path)
            for version in ("qt5ct", "qt6ct"):
                qt_dir = self.config_dir.parent / version
                self._activate_qt_scheme(qt_dir, kde_scheme_path)

        self._generate_user_templates(templates_config.get("user_templates", {}) or {}, palette, image)

    def _generate_user_templates(
        self,
        user_templates: object,
        palette: Mapping[str, str],
        image: str | Path | None,
    ) -> None:
        if not isinstance(user_templates, dict):
            return

        for name, template_config in user_templates.items():
            if not isinstance(template_config, dict):
                continue
            input_path = Path(template_config.get("input", "")).expanduser()
            if not input_path.is_absolute():
                input_path = Path.cwd() / input_path
            if not input_path.is_file():
                continue

            output_path = self._resolve_output_path(
                template_config.get("output"),
                self.config_dir / name,
            )
            TemplateRenderer(input_path.parent).render_to_file(input_path.name, palette, output_path, image=image)

            post_hook = template_config.get("post_hook")
            if post_hook:
                subprocess.run(post_hook, shell=True, check=False)
