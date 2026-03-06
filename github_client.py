"""GitHub API client for fetching repository contents."""
import os
import re
from typing import Optional
from github import Github
from models import RepoStructure, FileContent


class GitHubClient:
    """Client for interacting with GitHub API."""

    def __init__(self, token: Optional[str] = None):
        """Initialize GitHub client with optional token."""
        self.token = token or os.getenv("GITHUB_TOKEN")
        if self.token:
            self.client = Github(self.token)
        else:
            self.client = Github()

    def parse_repo_url(self, repo_url: str) -> tuple[str, str]:
        """Extract owner and repo name from URL."""
        # Handle various URL formats
        patterns = [
            r"github\.com/([^/]+)/([^/]+?)(?:\.git)?/?$",
            r"github\.com/([^/]+)/([^/]+?)(?:\.git)?/.*$",
        ]

        for pattern in patterns:
            match = re.search(pattern, repo_url)
            if match:
                return match.group(1), match.group(2)

        # Try as owner/repo format
        if "/" in repo_url:
            parts = repo_url.split("/")
            return parts[0], parts[1]

        raise ValueError(f"Invalid GitHub URL: {repo_url}")

    def get_repo_structure(
        self,
        repo_url: str,
        max_files: int = 20,
        max_file_size: int = 100000
    ) -> RepoStructure:
        """Fetch repository structure and key files."""
        owner, repo_name = self.parse_repo_url(repo_url)

        try:
            repo = self.client.get_repo(f"{owner}/{repo_name}")
        except Exception as e:
            raise ValueError(f"Failed to access repository: {e}")

        # Get default branch and commits
        default_branch = repo.default_branch
        commit_count = repo.get_commits().totalCount

        # Get repository tree
        git_tree = repo.get_git_tree(default_branch, recursive=True)

        files = []
        for item in git_tree.tree:
            if item.type == "blob" and item.path:
                files.append(item.path)

        # Limit files
        files = files[:max_files]

        # Try to get README content
        readme_content = self._get_readme_content(repo)

        return RepoStructure(
            name=repo_name,
            owner=owner,
            default_branch=default_branch,
            files=files,
            commit_count=commit_count,
            readme_content=readme_content
        )

    def _get_readme_content(self, repo) -> Optional[str]:
        """Attempt to find and read README file."""
        readme_names = ["README.md", "README.rst", "README.txt", "README"]

        for name in readme_names:
            try:
                content = repo.get_contents(name)
                if content:
                    import base64
                    if content.encoding == "base64":
                        return base64.b64decode(content.content).decode("utf-8")
                    return content.decoded_content.decode("utf-8")
            except Exception:
                continue

        return None

    def get_file_contents(
        self,
        repo_url: str,
        file_paths: list[str],
        max_file_size: int = 100000
    ) -> list[FileContent]:
        """Fetch contents of specific files."""
        owner, repo_name = self.parse_repo_url(repo_url)
        repo = self.client.get_repo(f"{owner}/{repo_name}")

        contents = []
        for path in file_paths:
            try:
                file_content = repo.get_contents(path)
                if file_content:
                    import base64
                    if isinstance(file_content, list):
                        file_content = file_content[0]

                    decoded = file_content.decoded_content
                    size = len(decoded)

                    if size > max_file_size:
                        contents.append(FileContent(
                            path=path,
                            content="[File too large]",
                            size=size,
                            is_binary=False
                        ))
                        continue

                    # Check if binary
                    is_binary = self._is_binary(decoded[:100])

                    contents.append(FileContent(
                        path=path,
                        content=decoded.decode("utf-8", errors="replace"),
                        size=size,
                        is_binary=is_binary
                    ))
            except Exception as e:
                contents.append(FileContent(
                    path=path,
                    content=f"[Error reading file: {e}]",
                    size=0,
                    is_binary=False
                ))

        return contents

    def _is_binary(self, content_bytes: bytes) -> bool:
        """Check if content appears to be binary."""
        # Check for null bytes or high concentration of non-text bytes
        text_chars = bytearray({7, 8, 9, 10, 12, 13, 27} | set(range(0x20, 0x100)) - {0x7f})
        return bool(content_bytes.translate(None, text_chars))
