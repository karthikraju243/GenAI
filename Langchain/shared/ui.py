from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

try:
    from rich.console import Console
    from rich.live import Live
    from rich.panel import Panel
    from rich.table import Table

    HAS_RICH = True
except ImportError:  # pragma: no cover - optional dependency
    Console = None  # type: ignore[assignment]
    Live = None  # type: ignore[assignment]
    Panel = None  # type: ignore[assignment]
    Table = None  # type: ignore[assignment]
    HAS_RICH = False


def safe_get_attr(obj: Any, names: tuple[str, ...]) -> Any:
    for name in names:
        value = getattr(obj, name, None)
        if value is not None:
            return value
    return None


def build_init_report(
    *,
    llm: Any,
    provider: str,
    selected_model: str,
    model_override: str | None,
    temperature: float,
    settings: Any,
) -> dict[str, Any]:
    resolved_model = safe_get_attr(llm, ("model_name", "model"))
    timeout_value = safe_get_attr(llm, ("request_timeout", "timeout"))
    retries_value = safe_get_attr(llm, ("max_retries",))

    report: dict[str, Any] = {
        "status": "initialized",
        "initialized_at_utc": datetime.now(timezone.utc).isoformat(),
        "provider": provider,
        "client_class": type(llm).__name__,
        "client_module": type(llm).__module__,
        "model_source": "cli_override" if model_override else "settings_default",
        "requested_model": selected_model,
        "resolved_model": resolved_model or selected_model,
        "temperature": temperature,
        "timeout_seconds": timeout_value if timeout_value is not None else settings.llm_timeout_seconds,
        "max_retries": retries_value if retries_value is not None else settings.llm_max_retries,
    }
    if provider == "groq":
        report["base_url"] = safe_get_attr(llm, ("openai_api_base", "base_url")) or settings.groq_base_url
    return report


def content_to_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, str):
                parts.append(item)
            elif isinstance(item, dict):
                text = item.get("text") or item.get("content")
                if isinstance(text, str):
                    parts.append(text)
        return "".join(parts)
    return str(content)


def resolve_ui_mode(ui_mode: str) -> str:
    requested = ui_mode.strip().lower()
    if requested not in {"auto", "plain", "rich"}:
        return "plain"
    if requested == "auto":
        return "rich" if HAS_RICH else "plain"
    if requested == "rich" and not HAS_RICH:
        print("Rich is not installed. Falling back to plain output mode.")
        return "plain"
    return requested


def _make_console() -> Any:
    if Console is None:
        return None
    return Console(safe_box=True)


def print_init_summary(report: dict[str, Any], *, ui_mode: str) -> None:
    use_rich = ui_mode == "rich" and HAS_RICH and Console is not None and Table is not None and Panel is not None
    if use_rich:
        console = _make_console()
        table = Table(show_header=False)
        table.add_column("Key", style="cyan", no_wrap=True)
        table.add_column("Value", style="white")
        table.add_row("Status", str(report["status"]))
        table.add_row("Provider", str(report["provider"]))
        table.add_row("Model", str(report["resolved_model"]))
        table.add_row("Client", str(report["client_class"]))
        table.add_row("Timeout (s)", str(report["timeout_seconds"]))
        table.add_row("Max retries", str(report["max_retries"]))
        if "base_url" in report:
            table.add_row("Base URL", str(report["base_url"]))
        table.add_row("Initialized (UTC)", str(report["initialized_at_utc"]))
        console.print(Panel(table, title="LLM Initialization", border_style="green"))
        return

    print(f"Provider: {report['provider']}")
    print(f"Model: {report['requested_model']}")
    print(f"Client type: {report['client_class']}")


def print_init_report(report: dict[str, Any], *, ui_mode: str) -> None:
    use_rich = ui_mode == "rich" and HAS_RICH and Console is not None and Panel is not None
    if use_rich:
        console = _make_console()
        console.print(Panel(json.dumps(report, indent=2, default=str), title="Init Report JSON"))
        return

    print("Initialization report:")
    print(json.dumps(report, indent=2, default=str))


def run_prompt_with_ui(llm: Any, *, prompt: str, stream: bool, ui_mode: str) -> None:
    use_rich = ui_mode == "rich" and HAS_RICH and Console is not None

    if stream:
        if use_rich and Live is not None and Panel is not None:
            console = _make_console()
            emitted = False
            buffer: list[str] = []
            with Live(
                Panel("Waiting for model output...", title="Streaming response", border_style="blue"),
                refresh_per_second=8,
                console=console,
            ) as live:
                for chunk in llm.stream(prompt):
                    text = content_to_text(getattr(chunk, "content", ""))
                    if text:
                        emitted = True
                        buffer.append(text)
                        live.update(
                            Panel("".join(buffer), title="Streaming response", border_style="blue")
                        )
            if not emitted:
                console.print("(No stream chunks received.)", style="yellow")
            return

        print("Streaming response:")
        emitted = False
        for chunk in llm.stream(prompt):
            text = content_to_text(getattr(chunk, "content", ""))
            if text:
                print(text, end="", flush=True)
                emitted = True
        print()
        if not emitted:
            print("(No stream chunks received.)")
        return

    response = llm.invoke(prompt)
    response_text = content_to_text(getattr(response, "content", response))
    if use_rich and Panel is not None:
        console = _make_console()
        console.print(Panel(response_text or "(Empty response)", title="Response", border_style="cyan"))
    else:
        print("Response:")
        print(response_text)


__all__ = [
    "HAS_RICH",
    "build_init_report",
    "content_to_text",
    "print_init_report",
    "print_init_summary",
    "resolve_ui_mode",
    "run_prompt_with_ui",
]

