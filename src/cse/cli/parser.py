"""CLI Argument Parser (PRD-010, PRD-015 §4-8)."""

import argparse


def create_parser() -> argparse.ArgumentParser:
    """Create the root parser for the CSE CLI."""
    parser = argparse.ArgumentParser(
        prog="cse",
        description="The Claire Speech Engine CLI (Native CAM)",
        add_help=True,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # cse help
    subparsers.add_parser("help", help="Show help information")

    # cse version
    subparsers.add_parser("version", help="Show the current version")

    # cse models — list available native CAM-001 model profiles
    subparsers.add_parser("models", help="List available CAM-001 model profiles and cache status")

    # cse model — model selection and management
    model_parser = subparsers.add_parser("model", help="CAM model profile selection and management")
    model_sub = model_parser.add_subparsers(dest="model_command", help="Model subcommands")

    # cse model set <model_id>
    model_set_parser = model_sub.add_parser("set", help="Set CAM model profile preference")
    model_set_parser.add_argument("model_id", help="Model profile ID (e.g. cam-001-int8, cam-001-fp32)")

    # cse model current
    model_sub.add_parser("current", help="Show current model profile selection")

    # cse model reset
    model_sub.add_parser("reset", help="Reset model profile preference to default (cam-001-int8)")

    # cse voice — interactive voice selection or subcommands
    voice_parser = subparsers.add_parser("voice", help="CAM voice selection and management")
    voice_sub = voice_parser.add_subparsers(dest="voice_command", help="Voice subcommands")

    # cse voice set <voice>
    set_parser = voice_sub.add_parser("set", help="Set CAM voice preference")
    set_parser.add_argument(
        "voice",
        help="CAM voice ID, speaker, or style (e.g. cam-speaker_0-default, happy, speaker_0)",
    )

    # cse voice current
    voice_sub.add_parser("current", help="Show current voice selection")

    # cse voice reset
    voice_sub.add_parser("reset", help="Reset voice preference to default (cam-speaker_0-default)")

    # cse example [--force]
    example_parser = subparsers.add_parser("example", help="Copy CAM example scripts into current directory")
    example_parser.add_argument("backend_name", nargs="?", default=None, help="Optional: cam")
    example_parser.add_argument("--force", action="store_true", help="Overwrite existing files")

    # cse setup
    subparsers.add_parser("setup", help="Verify/install CAM dependencies, configure defaults, and download weights")

    return parser
