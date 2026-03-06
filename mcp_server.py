"""FastMCP Server for GitHub Repository Auditing."""
import os
from typing import Optional
from fastapi import FastAPI
import uvicorn
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent
from pydantic import AnyUrl

from models import AuditRequest, AuditResponse
from github_client import GitHubClient
from evaluator import LLMEvaluator


# Initialize MCP server
mcp_server = Server("github-auditor")


@mcp_server.list_tools()
async def list_tools() -> list[Tool]:
    """List available tools."""
    return [
        Tool(
            name="audit_github_repo",
            description="Audit a GitHub repository against task requirements using LLM evaluation",
            inputSchema={
                "type": "object",
                "properties": {
                    "repo_url": {
                        "type": "string",
                        "description": "GitHub repository URL (e.g., https://github.com/owner/repo)"
                    },
                    "task_requirements": {
                        "type": "string",
                        "description": "Task requirements to evaluate the repository against"
                    },
                    "max_files": {
                        "type": "number",
                        "description": "Maximum number of files to fetch (default: 20)",
                        "default": 20
                    },
                    "max_file_size": {
                        "type": "number",
                        "description": "Maximum file size in bytes (default: 100000)",
                        "default": 100000
                    }
                },
                "required": ["repo_url", "task_requirements"]
            }
        )
    ]


@mcp_server.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
    """Handle tool calls."""
    if name == "audit_github_repo":
        return await audit_github_repo(
            repo_url=arguments.get("repo_url"),
            task_requirements=arguments.get("task_requirements"),
            max_files=arguments.get("max_files", 20),
            max_file_size=arguments.get("max_file_size", 100000)
        )
    else:
        raise ValueError(f"Unknown tool: {name}")


async def audit_github_repo(
    repo_url: str,
    task_requirements: str,
    max_files: int = 20,
    max_file_size: int = 100000
) -> list[TextContent]:
    """Audit a GitHub repository against task requirements."""
    try:
        # Initialize clients
        github_client = GitHubClient()
        evaluator = LLMEvaluator()

        # Get repository structure
        repo_structure = github_client.get_repo_structure(
            repo_url,
            max_files=max_files,
            max_file_size=max_file_size
        )

        # Get file contents for key files
        key_files = [f for f in repo_structure.files[:10] if not f.endswith("/")]
        file_contents = github_client.get_file_contents(
            repo_url,
            key_files,
            max_file_size=max_file_size
        )

        # Evaluate with LLM
        result = evaluator.evaluate(repo_structure, file_contents, task_requirements)

        # Build response
        response = AuditResponse(
            verified=result.verified,
            reasoning=result.reasoning,
            details={
                **result.details,
                "repo_name": repo_structure.name,
                "owner": repo_structure.owner,
                "files_reviewed": [fc.path for fc in file_contents]
            }
        )

        return [TextContent(type="text", text=response.model_dump_json(indent=2))]

    except Exception as e:
        return [TextContent(type="text", text=f'{{"error": "{str(e)}"}}')]


async def main():
    """Run the MCP server."""
    async with mcp_server.run() as runner:
        await runner.listen_stdio()


# FastAPI app for optional HTTP server
app = FastAPI(title="GitHub Auditor MCP Server")


@app.post("/audit")
async def audit_endpoint(request: AuditRequest) -> AuditResponse:
    """HTTP endpoint for auditing a repository."""
    github_client = GitHubClient()
    evaluator = LLMEvaluator()

    repo_structure = github_client.get_repo_structure(
        request.repo_url,
        max_files=request.max_files,
        max_file_size=request.max_file_size
    )

    key_files = [f for f in repo_structure.files[:10] if not f.endswith("/")]
    file_contents = github_client.get_file_contents(
        request.repo_url,
        key_files,
        max_file_size=request.max_file_size
    )

    result = evaluator.evaluate(repo_structure, file_contents, request.task_requirements)

    return AuditResponse(
        verified=result.verified,
        reasoning=result.reasoning,
        details={
            **result.details,
            "repo_name": repo_structure.name,
            "owner": repo_structure.owner
        }
    )


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {"status": "healthy"}


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "--http":
        # Run as HTTP server
        port = int(os.getenv("PORT", "8080"))
        uvicorn.run(app, host="0.0.0.0", port=port)
    else:
        # Run as stdio MCP server
        import asyncio
        asyncio.run(main())
