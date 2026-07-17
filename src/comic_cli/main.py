from typing import Optional, Sequence

from comic_cli.commands import AICommand, ThemeCommand, WallpaperCommand
from comic_cli.utils.argparser import build_parser


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(list(argv) if argv is not None else None)

    if getattr(args, "command", None) == "wallpaper":
        command = WallpaperCommand(args)
        return command.execute()
    if getattr(args, "command", None) == "theme":
        return ThemeCommand(args).execute()
    if getattr(args, "command", None) == "ai":
        return AICommand(args).execute()

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
