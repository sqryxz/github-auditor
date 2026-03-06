# GitHub Repo Auditor MCP Server

A Python-based MCP (Model Context Protocol) server that audits GitHub repositories against task requirements using LLM evaluation.

## Features

- Fetch repository structure and contents from GitHub
- Evaluate repositories against task requirements using LLM
- Returns structured verification decisions
- Supports both stdio (MCP) and HTTP server modes

## Installation

```bash
cd github_auditor
pip install -r requirements.txt
```

## Configuration

Set the following environment variables:

```bash
# Required: GitHub API token (optional but recommended to avoid rate limits)
export GITHUB_TOKEN=your_github_token_here

# Required: LLM API key (supports GLM/Z.ai, MiniMax, or OpenAI)
# Priority: ZAI_API_KEY > GLM_API_KEY > MINIMAX_API_KEY > OPENAI_API_KEY
export ZAI_API_KEY=your_zai_api_key_here
# or
export MINIMAX_API_KEY=your_minimax_api_key_here
# or
export OPENAI_API_KEY=your_openai_api_key_here

# Optional: Custom LLM base URL (only used with OPENAI_API_KEY)
export LLM_BASE_URL=https://api.openai.com/v1

# Optional: Custom model (only used with OPENAI_API_KEY)
export OPENAI_MODEL=gpt-4o-mini
```

## Usage

### MCP Server Mode (stdio)

Run the MCP server:

```bash
python mcp_server.py
```

### HTTP Server Mode

Run as an HTTP API server:

```bash
python mcp_server.py --http
```

The server will start on port 8080 (or PORT environment variable).

### HTTP API

**Endpoint:** `POST /audit`

```bash
curl -X POST http://localhost:8080/audit \
  -H "Content-Type: application/json" \
  -d '{
    "repo_url": "https://github.com/owner/repo",
    "task_requirements": "Check if this is a Python web application with Flask",
    "max_files": 20,
    "max_file_size": 100000
  }'
```

## Response Format

```json
{
  "verified": true,
  "reasoning": "The repository is a Python Flask web application with...",
  "details": {
    "tasks_checked": ["Python web application", "Flask framework"],
    "files_reviewed": ["main.py", "requirements.txt", "README.md"],
    "repo_name": "my-repo",
    "owner": "owner"
  }
}
```

## Tool Definition

### `audit_github_repo`

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `repo_url` | string | Yes | GitHub repository URL |
| `task_requirements` | string | Yes | Task requirements to evaluate against |
| `max_files` | number | No | Maximum files to fetch (default: 20) |
| `max_file_size` | number | No | Max file size in bytes (default: 100000) |

## License

MIT
