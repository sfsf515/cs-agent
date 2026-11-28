"""Auto-discovery for tool modules.

A tool module exposes:
  TOOLS: list[ToolSpec]
  HANDLERS: dict[str, Callable[..., ToolResult]]
"""

from importlib import import_module
from typing import Callable

from app.schemas.tools import ToolResult, ToolSpec

TOOL_MODULES = (
    "app.tools.product",
    "app.tools.policy",
    "app.tools.order",
    "app.tools.ticket_tool",
)

_specs: dict[str, ToolSpec] | None = None
_handlers: dict[str, Callable[..., ToolResult]] | None = None


def load_tools() -> tuple[dict[str, ToolSpec], dict[str, Callable[..., ToolResult]]]:
    global _specs, _handlers
    if _specs is not None and _handlers is not None:
        return _specs, _handlers

    specs: dict[str, ToolSpec] = {}
    handlers: dict[str, Callable[..., ToolResult]] = {}
    for name in TOOL_MODULES:
        try:
            mod = import_module(name)
        except ImportError:
            continue
        module_handlers = getattr(mod, "HANDLERS", {})
        for spec in getattr(mod, "TOOLS", []):
            specs[spec.name] = spec
            if spec.name in module_handlers:
                handlers[spec.name] = module_handlers[spec.name]
    _specs, _handlers = specs, handlers
    return specs, handlers


def run_tool(name: str, **kwargs) -> ToolResult:
    specs, handlers = load_tools()
    if name not in specs:
        return ToolResult(ok=False, error=f"unknown tool: {name}")
    handler = handlers.get(name)
    if handler is None:
        return ToolResult(ok=False, error=f"tool not implemented: {name}")
    try:
        return handler(**kwargs)
    except TypeError as exc:
        return ToolResult(ok=False, error=f"bad arguments for {name}: {exc}")
    except Exception as exc:  # tool boundary: never let a tool kill the graph
        return ToolResult(ok=False, error=f"{type(exc).__name__}: {exc}")


def requires_approval(name: str) -> bool:
    specs, _ = load_tools()
    spec = specs.get(name)
    return bool(spec and spec.write)