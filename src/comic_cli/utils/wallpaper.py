from __future__ import annotations

import subprocess
from colorsys import rgb_to_hls
from math import sqrt
from pathlib import Path
from typing import Protocol, Tuple

from PIL import Image


class ImageColorExtractor:
    def __init__(self, image_path: str):
        self.img = Image.open(image_path).convert("RGB")

    def _rgb_to_hex(self, rgb_tuple: Tuple[int, int, int]) -> str:
        return "#{:02x}{:02x}{:02x}".format(*rgb_tuple)

    def _hex_to_rgb(self, hex_str: str) -> Tuple[int, int, int]:
        hex_str = hex_str.lstrip("#")
        if len(hex_str) != 6:
            raise ValueError("Hex color must be 6 digits long.")
        return tuple(int(hex_str[i : i + 2], 16) for i in (0, 2, 4))

    def get_average_color(self) -> str:
        resampling = getattr(Image, "Resampling", Image).BOX
        avg_pixel = self.img.resize((1, 1), resample=resampling)
        return self._rgb_to_hex(avg_pixel.getpixel((0, 0)))

    def get_most_frequent_color(self, max_colors: int = 999999) -> str:
        color_list = self.img.getcolors(maxcolors=max_colors)
        if not color_list:
            raise ValueError("Image has too many unique colors.")
        _, rgb = max(color_list, key=lambda item: item[0])
        return self._rgb_to_hex(rgb)

    def get_theme_color(self, color_count: int = 32) -> str:
        """Choose a representative, colorful seed instead of a muddy average."""
        preview = self.img.copy()
        preview.thumbnail((256, 256))
        quantized = preview.quantize(colors=color_count, method=Image.Quantize.MEDIANCUT).convert("RGB")
        candidates = quantized.getcolors(maxcolors=preview.width * preview.height) or []

        def score(candidate: tuple[int, Tuple[int, int, int]]) -> float:
            population, rgb = candidate
            _, lightness, saturation = rgb_to_hls(*(channel / 255 for channel in rgb))
            if lightness < 0.08 or lightness > 0.92:
                return 0.0
            usable_lightness = 1.0 - abs(lightness - 0.5)
            return sqrt(population) * (0.15 + saturation**2) * usable_lightness

        if not candidates:
            return self.get_average_color()
        _, rgb = max(candidates, key=score)
        return self._rgb_to_hex(rgb)

    def create_solid_image(
        self,
        hex_color: str,
        output_path: str,
        size: Tuple[int, int] = (500, 500),
    ) -> None:
        rgb_color = self._hex_to_rgb(hex_color)
        solid_img = Image.new("RGB", size, rgb_color)
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        solid_img.save(output)


WallpaperColorExtractor = ImageColorExtractor


class ColorExtractor(Protocol):
    def __init__(self, image_path: str) -> None: ...

    def get_average_color(self) -> str: ...


class WallpaperManager:
    def __init__(
        self,
        state_path: str | Path,
        extractor_type: type[ColorExtractor] = ImageColorExtractor,
    ) -> None:
        self.state_path = Path(state_path)
        self.extractor_type = extractor_type

    def read(self) -> Path | None:
        if not self.state_path.exists():
            return None
        return Path(self.state_path.read_text(encoding="utf-8").strip())

    def set(self, image_path: str | Path) -> tuple[Path, str]:
        image = Path(image_path).expanduser()
        if not image.exists():
            raise FileNotFoundError(f"Image not found: {image}")

        resolved_image = image.resolve()
        extractor = self.extractor_type(str(resolved_image))
        get_theme_color = getattr(type(extractor), "get_theme_color", None)
        if get_theme_color is not None:
            get_theme_color = extractor.get_theme_color
        color = get_theme_color() if callable(get_theme_color) else extractor.get_average_color()
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.state_path.write_text(str(resolved_image), encoding="utf-8")
        return image, color

    @staticmethod
    def apply(image_path: str | Path) -> None:
        subprocess.run(["qs", "-c", "comic", "ipc", "call", "wallpaper", "set", str(image_path)])
