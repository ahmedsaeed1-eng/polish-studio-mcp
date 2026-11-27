"""Local stdio MCP server using the official Python SDK."""
from typing import Any
from mcp.server.fastmcp import FastMCP
from mcp.types import ToolAnnotations
from .design import Brief, Tokens, audit, propose, css

mcp = FastMCP("Polish Studio", instructions="Evaluate explicitly supplied design tokens. Results are design suggestions, not rendered visual audits.")
READ_ONLY = ToolAnnotations(readOnlyHint=True, destructiveHint=False, idempotentHint=True, openWorldHint=False)


@mcp.tool(annotations=READ_ONLY, structured_output=True)
def audit_design(tokens: Tokens, brief: Brief) -> dict[str, Any]:
    """Assess token contrast, typography, spacing, shape, motion, and layout with prioritized fixes."""
    return audit(tokens, brief)


@mcp.tool(annotations=READ_ONLY, structured_output=True)
def propose_design(brief: Brief) -> dict[str, Any]:
    """Return a coherent, bounded redesign system for the selected page type, density, mood and theme."""
    tokens = propose(brief)
    return {"tokens": tokens.model_dump(), "audit": audit(tokens, brief),
            "css": css(tokens), "implementation_notes": [
                "Apply these tokens to the existing design system; do not blindly replace component behavior.",
                "Review responsive layouts at 320px, 768px and a desktop width.",
                "Verify actual focus, contrast, text resizing, keyboard operation and reduced motion in the browser."]}


@mcp.tool(annotations=READ_ONLY, structured_output=True)
def generate_css(tokens: Tokens) -> dict[str, Any]:
    """Generate namespaced CSS variables, responsive grid, focus and reduced-motion effects from validated tokens."""
    return {"css": css(tokens), "notes": "The CSS includes optional ps- classes. Review specificity, component states and layout before integration."}


def main():
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
