"""Pydantic models for GitHub Auditor MCP Server."""
from typing import Optional
from pydantic import BaseModel, HttpUrl


class AuditRequest(BaseModel):
    """Request model for auditing a GitHub repository."""
    repo_url: str
    task_requirements: str
    max_files: int = 20
    max_file_size: int = 100000


class FileContent(BaseModel):
    """Model for a file's content and metadata."""
    path: str
    content: str
    size: int
    is_binary: bool = False


class RepoStructure(BaseModel):
    """Model for repository structure."""
    name: str
    owner: str
    default_branch: str
    files: list[str]
    commit_count: int
    readme_content: Optional[str] = None


class EvaluationResult(BaseModel):
    """Model for the LLM evaluation result."""
    verified: bool
    reasoning: str
    details: dict


class AuditResponse(BaseModel):
    """Response model for audit results."""
    verified: bool
    reasoning: str
    details: dict
