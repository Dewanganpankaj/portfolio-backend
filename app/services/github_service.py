# ============================================================
# app/services/github_service.py
# Fetches public GitHub repos and profile stats via GitHub API.
# Used by GET /api/github/repos to power the frontend project cards.
# ============================================================

import logging
from typing import List, Optional

import httpx

from app.core.config import settings
from app.schemas.schemas import GitHubRepo

logger = logging.getLogger(__name__)

# GitHub API base URL
GITHUB_API = "https://api.github.com"


def _auth_headers() -> dict:
    """
    Returns Authorization header if GITHUB_TOKEN is set.
    Unauthenticated requests are limited to 60/hour;
    authenticated requests get 5000/hour.
    """
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if settings.GITHUB_TOKEN:
        headers["Authorization"] = f"Bearer {settings.GITHUB_TOKEN}"
    return headers


async def fetch_github_repos(
    username: Optional[str] = None,
    limit: int = 10,
) -> List[GitHubRepo]:
    """
    Fetch public repositories for a GitHub user.
    Sorted by most recently updated.

    Args:
        username: GitHub username (defaults to GITHUB_USERNAME in settings)
        limit: Max number of repos to return

    Returns:
        List of GitHubRepo objects
    """
    user = username or settings.GITHUB_USERNAME
    if not user:
        logger.warning("GITHUB_USERNAME not set — cannot fetch repos")
        return []

    url = f"{GITHUB_API}/users/{user}/repos"
    params = {
        "sort": "updated",
        "direction": "desc",
        "per_page": limit,
        "type": "public",
    }

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url, headers=_auth_headers(), params=params)
            response.raise_for_status()
            data = response.json()

        repos = []
        for repo in data:
            # Skip forks unless they have significant stars
            if repo.get("fork") and repo.get("stargazers_count", 0) < 5:
                continue
            repos.append(
                GitHubRepo(
                    name=repo["name"],
                    full_name=repo["full_name"],
                    description=repo.get("description"),
                    html_url=repo["html_url"],
                    stargazers_count=repo.get("stargazers_count", 0),
                    forks_count=repo.get("forks_count", 0),
                    language=repo.get("language"),
                    topics=repo.get("topics", []),
                    updated_at=repo.get("updated_at", ""),
                )
            )
        return repos

    except httpx.HTTPStatusError as e:
        logger.error(f"GitHub API HTTP error: {e.response.status_code} — {e}")
        return []
    except Exception as e:
        logger.error(f"GitHub API error: {e}", exc_info=True)
        return []


async def fetch_github_profile(username: Optional[str] = None) -> Optional[dict]:
    """
    Fetch public profile info for a GitHub user.
    Returns a dict with name, bio, followers, public_repos, etc.
    """
    user = username or settings.GITHUB_USERNAME
    if not user:
        return None

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{GITHUB_API}/users/{user}", headers=_auth_headers()
            )
            response.raise_for_status()
            data = response.json()

        return {
            "login": data.get("login"),
            "name": data.get("name"),
            "bio": data.get("bio"),
            "avatar_url": data.get("avatar_url"),
            "html_url": data.get("html_url"),
            "public_repos": data.get("public_repos", 0),
            "followers": data.get("followers", 0),
            "following": data.get("following", 0),
            "location": data.get("location"),
        }
    except Exception as e:
        logger.error(f"GitHub profile fetch error: {e}", exc_info=True)
        return None
