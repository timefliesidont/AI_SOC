"""Command entry point for the local research prototype."""

import argparse
from importlib.metadata import version


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="python -m ai_soc",
        description="Local AIT-ADS evidence replay research prototype.",
    )
    parser.add_argument(
        "--version", action="version", version=f"ai-soc {version('ai-soc')}"
    )
    parser.parse_args()
    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
