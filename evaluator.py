"""LLM evaluation logic for repository auditing."""
import os
import json
from typing import Optional
from openai import OpenAI
from models import RepoStructure, FileContent, EvaluationResult


class LLMEvaluator:
    """Evaluates repository against task requirements using LLM."""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        """Initialize LLM evaluator with API key and optional base URL."""
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.base_url = base_url or os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")

        if not self.api_key:
            raise ValueError("LLM API key is required. Set OPENAI_API_KEY or pass api_key.")

        self.client = OpenAI(api_key=self.api_key, base_url=self.base_url)

    def evaluate(
        self,
        repo_structure: RepoStructure,
        file_contents: list[FileContent],
        task_requirements: str
    ) -> EvaluationResult:
        """Evaluate repository against task requirements."""
        # Build context for LLM
        context = self._build_evaluation_context(repo_structure, file_contents, task_requirements)

        # Call LLM
        response = self.client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {
                    "role": "system",
                    "content": """You are a code reviewer evaluating whether a GitHub repository meets specified task requirements.
Your task is to analyze the repository structure and contents, then determine if it satisfies the given requirements.

Return your response as a JSON object with the following structure:
{
    "verified": true/false,
    "reasoning": "explanation string",
    "details": {
        "tasks_checked": ["task1", "task2"],
        "files_reviewed": ["file1", "file2"]
    }
}

Be thorough and provide clear reasoning for your decision."""
                },
                {
                    "role": "user",
                    "content": context
                }
            ],
            temperature=0.1,
            response_format={"type": "json_object"}
        )

        result_text = response.choices[0].message.content

        try:
            result = json.loads(result_text)
            return EvaluationResult(
                verified=result.get("verified", False),
                reasoning=result.get("reasoning", "No reasoning provided"),
                details=result.get("details", {})
            )
        except json.JSONDecodeError:
            return EvaluationResult(
                verified=False,
                reasoning=f"Failed to parse LLM response: {result_text[:500]}",
                details={}
            )

    def _build_evaluation_context(
        self,
        repo_structure: RepoStructure,
        file_contents: list[FileContent],
        task_requirements: str
    ) -> str:
        """Build evaluation context for LLM."""
        context_parts = []

        # Add repository info
        context_parts.append("## REPOSITORY INFORMATION")
        context_parts.append(f"Owner: {repo_structure.owner}")
        context_parts.append(f"Repository: {repo_structure.name}")
        context_parts.append(f"Default Branch: {repo_structure.default_branch}")
        context_parts.append(f"Total Commits: {repo_structure.commit_count}")

        # Add file list
        context_parts.append("\n## FILES IN REPOSITORY")
        for f in repo_structure.files:
            context_parts.append(f"- {f}")

        # Add README content if available
        if repo_structure.readme_content:
            context_parts.append("\n## README CONTENT")
            context_parts.append(repo_structure.readme_content[:3000])

        # Add file contents
        context_parts.append("\n## FILE CONTENTS")
        for fc in file_contents:
            if not fc.is_binary and fc.content != "[File too large]":
                context_parts.append(f"\n### {fc.path}")
                context_parts.append(fc.content[:5000])

        # Add task requirements
        context_parts.append("\n## TASK REQUIREMENTS")
        context_parts.append(task_requirements)

        return "\n".join(context_parts)
