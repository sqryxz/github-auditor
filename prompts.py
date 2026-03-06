"""Evaluation prompts for the LLM evaluator."""

SYSTEM_PROMPT = """You are a code reviewer evaluating whether a GitHub repository meets specified task requirements.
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


def build_evaluation_prompt(
    repo_info: dict,
    file_contents: dict,
    task_requirements: str
) -> str:
    """Build the evaluation prompt with repository context."""
    prompt_parts = []

    # Repository information
    prompt_parts.append("## REPOSITORY INFORMATION")
    prompt_parts.append(f"Owner: {repo_info.get('owner', 'N/A')}")
    prompt_parts.append(f"Repository: {repo_info.get('name', 'N/A')}")
    prompt_parts.append(f"Default Branch: {repo_info.get('default_branch', 'main')}")
    prompt_parts.append(f"Total Commits: {repo_info.get('commit_count', 0)}")

    # Files
    prompt_parts.append("\n## FILES IN REPOSITORY")
    for f in repo_info.get('files', []):
        prompt_parts.append(f"- {f}")

    # README
    if repo_info.get('readme_content'):
        prompt_parts.append("\n## README CONTENT")
        prompt_parts.append(repo_info['readme_content'][:3000])

    # File contents
    prompt_parts.append("\n## FILE CONTENTS")
    for path, content in file_contents.items():
        if content and content != "[File too large]":
            prompt_parts.append(f"\n### {path}")
            prompt_parts.append(content[:5000])

    # Task requirements
    prompt_parts.append("\n## TASK REQUIREMENTS")
    prompt_parts.append(task_requirements)

    return "\n".join(prompt_parts)
