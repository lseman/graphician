"""MCP (Model Context Protocol) stdio server.

Exposes the Graphician code graph as an MCP tool with:
- Named tools with JSON argument schemas
- Five prompt templates for structured agent workflows
- JSON-RPC 2.0 over stdio

Wired to the structured response system (``response/``) for:
- Hint generation (workflow suggestions)
- Response guardrails (pagination, hard limits)
- Graph summary insertion
- Caching (long-lived server mode)
"""

from __future__ import annotations

import json
import logging
import sys
from functools import cache
from importlib.metadata import PackageNotFoundError, version
from typing import Any

import fastjsonschema

from ..cli.response import tool_response_cached
from . import mcp_tools
from .prompts import PROMPT_DEFINITIONS, PROMPT_HANDLERS

logger = logging.getLogger(__name__)

try:
    SERVER_VERSION = version("graphician")
except PackageNotFoundError:
    SERVER_VERSION = "unknown"


@cache
def _tool_validator(name: str):
    # Compile only trusted server schemas. Defaults belong to the dispatcher.
    return fastjsonschema.compile(mcp_tools.TOOL_MAP[name]["inputSchema"], use_default=False)


class GraphicianMCP:
    """MCP server for Graphician.

    Implements named tools and workflow prompts over the MCP stdio protocol.

    Uses process-lifetime caching for long-lived servers — the graph is
    loaded once per DB fingerprint and reused across tool calls.
    """

    def __init__(self, db_path: str = "graphician.db") -> None:
        self.db_path = db_path


    def run(self) -> None:
        """Run the MCP stdio server."""
        logger.info("Starting Graphician MCP server")

        while True:
            try:
                line = sys.stdin.readline()
                if not line:
                    break
                line = line.strip()
                if not line:
                    continue

                request = json.loads(line)
                response = self._handle_request(request)
                if response is not None:
                    self._send_response(response)

            except json.JSONDecodeError as e:
                self._send_response(self._send_error(-32700, f"Parse error: {e}"))
            except Exception as e:
                logger.exception("MCP server error")
                self._send_response(self._send_error(-32603, f"Internal error: {e}"))

    def _handle_request(self, request: dict[str, Any]) -> dict[str, Any] | None:
        """Handle a JSON-RPC request."""
        if not isinstance(request, dict):
            return self._send_error(-32600, "Invalid request")
        if "id" not in request:
            return None
        method = request.get("method", "")
        params = request.get("params", {})
        msg_id = request.get("id")
        if not isinstance(params, dict):
            return self._send_error(-32602, "Params must be an object", msg_id)

        if method == "initialize":
            return self._handle_initialize(msg_id)
        elif method == "tools/list":
            return self._handle_tools_list(msg_id)
        elif method == "tools/call":
            return self._handle_tool_call(params, msg_id)
        elif method == "prompts/list":
            return self._handle_prompts_list(msg_id)
        elif method == "prompts/get":
            return self._handle_prompt_get(params, msg_id)
        elif method == "ping":
            return {"jsonrpc": "2.0", "id": msg_id, "result": {}}
        else:
            return self._send_error(-32601, f"Method not found: {method}", msg_id)

    def _handle_initialize(self, msg_id: Any) -> dict[str, Any]:
        """Handle initialization."""
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "protocolVersion": "2024-11-05",
                "serverInfo": {
                    "name": "graphician",
                    "version": SERVER_VERSION,
                },
                "capabilities": {
                    "tools": {"listChanged": False},
                    "prompts": {"listChanged": False},
                },
            },
        }

    def _handle_tools_list(self, msg_id: Any) -> dict[str, Any]:
        """List all available MCP tools (per-tool granularity)."""
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "result": {
                "tools": mcp_tools.TOOL_DEFS,
            },
        }

    def _handle_tool_call(
        self,
        params: dict[str, Any],
        msg_id: Any,
    ) -> dict[str, Any]:
        """Handle a tool call.

        Dispatches to the appropriate handler based on tool name.
        Accepts named tools with an arguments object.
        """
        tool_name = params.get("name")
        tool_params = params.get("arguments", {})
        if not isinstance(tool_name, str) or tool_name not in mcp_tools.TOOL_MAP:
            return self._send_error(-32602, f"Unknown tool: {tool_name}", msg_id)
        if not isinstance(tool_params, dict):
            return self._send_error(-32602, "Tool arguments must be an object", msg_id)

        try:
            _tool_validator(tool_name)(tool_params)
        except fastjsonschema.JsonSchemaValueException as exc:
            return self._send_error(-32602, exc.message, msg_id)

        try:
            result = self._dispatch_tool(tool_name, tool_params)
            # The shared dispatcher names CLI operations; MCP hints name tools.
            named_tools = mcp_tools.TOOL_BY_OPERATION
            for step in result.get("_hints", {}).get("next_steps", []):
                if isinstance(step, dict) and step.get("tool") in named_tools:
                    step["tool"] = named_tools[step["tool"]]
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {
                    "isError": isinstance(result, dict) and "error" in result,
                    "content": [
                        {
                            "type": "text",
                            "text": json.dumps(result, separators=(",", ":")),
                        }
                    ],
                },
            }
        except Exception as e:
            logger.exception("Tool execution error")
            return self._send_error(-32603, str(e), msg_id)

    def _dispatch_tool(self, tool_name: str, params: dict[str, Any]) -> dict[str, Any]:
        """Send every tool through the shared structured response dispatcher."""
        operation = mcp_tools.OPERATION_ALIASES.get(tool_name, tool_name)
        if tool_name == "motifs":
            params = {**params, "built_in": params.get("pattern", params.get("built_in", "diamond"))}
        if aliases := mcp_tools.ARGUMENT_ALIASES.get(tool_name):
            params = params.copy()
            for name, internal in aliases.items():
                if name in params:
                    params[internal] = params.pop(name)
        # Shared CLI handlers have their own bounds. Apply the advertised
        # tool limit only after translating explicit aliases.
        schema = mcp_tools.get_tool_schema(tool_name)
        if schema and "limit" not in params:
            limit = schema["properties"].get("limit", {})
            if "default" in limit:
                params = {**params, "limit": limit["default"]}
        return tool_response_cached(self.db_path, operation, params)


    # ── Prompt templates ─────────────────────────────────────────────


    def _handle_prompts_list(self, msg_id: Any) -> dict[str, Any]:
        """List available prompt templates."""
        return {"jsonrpc": "2.0", "id": msg_id, "result": {"prompts": PROMPT_DEFINITIONS}}

    def _handle_prompt_get(
        self,
        params: dict[str, Any],
        msg_id: Any,
    ) -> dict[str, Any]:
        """Get a prompt template."""
        name = params.get("name", "")
        args = params.get("arguments", {})

        if not isinstance(name, str) or not isinstance(args, dict) or not all(
            isinstance(value, str) for value in args.values()
        ):
            return self._send_error(-32602, "Expected a prompt name and string arguments", msg_id)
        handler = PROMPT_HANDLERS.get(name)
        if handler:
            messages = handler(args)
            return {
                "jsonrpc": "2.0",
                "id": msg_id,
                "result": {"messages": messages},
            }

        return self._send_error(-32602, f"Unknown prompt: {name}", msg_id)


    # ── Response helpers ─────────────────────────────────────────────

    def _send_response(self, response: dict[str, Any]) -> None:
        """Send a JSON-RPC response."""
        sys.stdout.write(json.dumps(response) + "\n")
        sys.stdout.flush()

    def _send_error(
        self,
        code: int,
        message: str,
        msg_id: Any = None,
    ) -> dict[str, Any]:
        """Create an error response."""
        return {
            "jsonrpc": "2.0",
            "id": msg_id,
            "error": {
                "code": code,
                "message": message,
            },
        }
