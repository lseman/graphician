"""CLI and transport exports, loaded when requested."""

from typing import Any


def __getattr__(name: str) -> Any:
    if name == "main":
        from .entrypoint import main
        return main
    if name == "GraphicianMCP":
        from .transport.mcp import GraphicianMCP
        return GraphicianMCP
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")


def __dir__() -> list[str]:
    return sorted(set(globals()) | set(__all__))


__all__ = ["GraphicianMCP", "main"]
