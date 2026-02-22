from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from Langchain.shared import get_llm, load_settings  # noqa: E402
from Langchain.shared.ui import (  # noqa: E402
    build_init_report,
    print_init_report,
    print_init_summary,
    resolve_ui_mode,
    run_prompt_with_ui,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Task 001 smoke runner.")
    parser.add_argument(
        "--provider",
        choices=("gemini", "groq"),
        default="gemini",
        help="Provider to initialize through the shared model factory.",
    )
    parser.add_argument(
        "--model",
        default=None,
        help="Optional model override. Defaults from shared settings.",
    )
    parser.add_argument(
        "--temperature",
        type=float,
        default=0.0,
        help="Model temperature.",
    )
    parser.add_argument(
        "--prompt",
        default=None,
        help="Optional prompt text to execute. If omitted, only client init is tested.",
    )
    parser.add_argument(
        "--stream",
        action="store_true",
        help="Stream response chunks. Use with --prompt.",
    )
    parser.add_argument(
        "--show-init-report",
        action="store_true",
        help="Print structured initialization details as JSON.",
    )
    parser.add_argument(
        "--ui",
        choices=("auto", "plain", "rich"),
        default="auto",
        help="Output style. 'auto' uses rich UI when available.",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()
    if args.stream and not args.prompt:
        parser.error("--stream requires --prompt.")

    ui_mode = resolve_ui_mode(args.ui)

    settings = load_settings()
    llm = get_llm(
        provider=args.provider,
        model=args.model,
        settings=settings,
        temperature=args.temperature,
    )

    selected_model = args.model or (
        settings.default_gemini_model
        if args.provider == "gemini"
        else settings.default_groq_model
    )
    report = build_init_report(
        llm=llm,
        provider=args.provider,
        selected_model=selected_model,
        model_override=args.model,
        temperature=args.temperature,
        settings=settings,
    )
    print_init_summary(report, ui_mode=ui_mode)

    if args.show_init_report:
        print_init_report(report, ui_mode=ui_mode)

    if args.prompt:
        run_prompt_with_ui(llm, prompt=args.prompt, stream=args.stream, ui_mode=ui_mode)


if __name__ == "__main__":
    main()
