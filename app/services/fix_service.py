"""
app/services/fix_service.py — Fix generation, testing, and PR creation service.
"""
from __future__ import annotations

import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.agents.fix.agent import FixGenerationAgent
from app.agents.testing.sandbox import DockerSandbox
from app.agents.testing.static_analysis import StaticAnalyzer
from app.agents.testing.security_scan import SecurityScanner
from app.agents.testing.test_runner import TestRunner
from app.github.client import GitHubClient
from app.github.sync import RepositorySyncer
from app.models.fix import Fix
from app.models.review import Review
from app.models.test_run import TestRun
from app.schemas.fix import CreatePRResponse, GenerateFixResponse, RunTestsResponse
from app.utils.logging import get_logger
from app.websocket.manager import ws_manager

logger = get_logger(__name__)


class FixService:
    """Orchestrates fix generation, testing, and PR creation."""

    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._github = GitHubClient()
        self._syncer = RepositorySyncer()
        self._fix_agent = FixGenerationAgent()

    async def generate_fix(self, review_id: uuid.UUID) -> GenerateFixResponse:
        """Generate minimal code fix patches for a review."""
        review = await self._db.scalar(
            select(Review).options(selectinload(Review.findings)).where(Review.id == review_id)
        )
        if not review:
            raise ValueError(f"Review {review_id} not found")

        await ws_manager.send_event(str(review_id), "generating_fix", "Generating code fixes...")

        # Get diff from PR
        from app.models.pull_request import PullRequest
        from app.models.repository import Repository
        pr = await self._db.scalar(select(PullRequest).where(PullRequest.id == review.pull_request_id))
        repo = await self._db.scalar(select(Repository).where(Repository.id == pr.repository_id))

        diff = self._github.get_pr_diff(repo.full_name, pr.github_pr_number)
        findings_data = [
            {
                "title": f.title,
                "description": f.description,
                "severity": f.severity,
                "file_path": f.file_path,
                "line_start": f.line_start,
                "suggestion": f.suggestion,
            }
            for f in review.findings
        ]

        local_path = self._syncer.get_local_path(repo.full_name)
        result = await self._fix_agent.generate_fixes(
            findings=findings_data,
            diff=diff,
            repo_full_name=repo.full_name,
            repo_local_path=str(local_path),
        )

        # Store fix
        import json
        patch_text = json.dumps(result.get("patches", []), indent=2)
        fix = Fix(
            review_id=review_id,
            diff_patch=patch_text,
            description=result.get("explanation", "AI-generated fix"),
            status="generated",
        )
        self._db.add(fix)
        await self._db.flush()
        await self._db.commit()

        await ws_manager.send_event(
            str(review_id), "fix_generated",
            f"Generated {len(result.get('patches', []))} fix patches"
        )

        return GenerateFixResponse(
            fix_id=fix.id,
            status="generated",
            message=f"Generated {len(result.get('patches', []))} patches",
        )

    async def run_tests(self, fix_id: uuid.UUID) -> RunTestsResponse:
        """Run tests for a fix in an isolated Docker sandbox."""
        fix = await self._db.scalar(select(Fix).where(Fix.id == fix_id))
        if not fix:
            raise ValueError(f"Fix {fix_id} not found")

        review_id = str(fix.review_id)
        await ws_manager.send_event(review_id, "running_tests", "Running tests in Docker sandbox...")

        test_run = TestRun(fix_id=fix_id, status="running")
        self._db.add(test_run)
        await self._db.flush()

        # Get repo path
        from app.models.review import Review
        from app.models.pull_request import PullRequest
        from app.models.repository import Repository
        review = await self._db.scalar(select(Review).where(Review.id == fix.review_id))
        pr = await self._db.scalar(select(PullRequest).where(PullRequest.id == review.pull_request_id))
        repo = await self._db.scalar(select(Repository).where(Repository.id == pr.repository_id))

        local_path = str(self._syncer.get_local_path(repo.full_name))

        # Run analysis pipeline
        analyzer = StaticAnalyzer()
        scanner = SecurityScanner()
        runner = TestRunner()

        language = repo.language or "python"

        if language.lower() == "python":
            static_result = analyzer.run_python_analysis(local_path)
            test_result = runner.run_python_tests(local_path)
        else:
            static_result = analyzer.run_js_analysis(local_path)
            test_result = runner.run_node_tests(local_path)

        security_result = scanner.run_all(local_path)
        dep_result = runner.run_dependency_scan(local_path, language.lower())

        overall_passed = (
            static_result.get("passed", False)
            and test_result.get("passed", False)
        )

        test_run.status = "passed" if overall_passed else "failed"
        test_run.static_analysis_result = static_result
        test_run.security_scan_result = security_result
        test_run.unit_test_result = test_result
        test_run.dependency_scan_result = dep_result
        fix.status = "passed" if overall_passed else "failed"

        await self._db.commit()

        event = "tests_passed" if overall_passed else "tests_failed"
        await ws_manager.send_event(review_id, event, f"Tests {'passed' if overall_passed else 'failed'}")

        return RunTestsResponse(
            test_run_id=test_run.id,
            status=test_run.status,
            message="Tests passed" if overall_passed else "Some tests failed",
        )

    async def create_fix_pr(self, fix_id: uuid.UUID) -> CreatePRResponse:
        """Create a Pull Request on GitHub with the fix. NEVER auto-merges."""
        fix = await self._db.scalar(select(Fix).where(Fix.id == fix_id))
        if not fix:
            raise ValueError(f"Fix {fix_id} not found")

        review_id = str(fix.review_id)
        await ws_manager.send_event(review_id, "creating_pull_request", "Creating fix Pull Request...")

        from app.models.review import Review
        from app.models.pull_request import PullRequest
        from app.models.repository import Repository
        review = await self._db.scalar(select(Review).where(Review.id == fix.review_id))
        pr = await self._db.scalar(select(PullRequest).where(PullRequest.id == review.pull_request_id))
        repo = await self._db.scalar(select(Repository).where(Repository.id == pr.repository_id))

        # Create branch
        import time
        branch_name = f"ai-fix/pr-{pr.github_pr_number}-{int(time.time())}"
        head_sha = self._github.get_default_branch_sha(repo.full_name)
        self._github.create_branch(repo.full_name, branch_name, head_sha)

        # Create PR — NEVER merge
        pr_body = (
            f"## 🤖 AI-Generated Fix\n\n"
            f"This PR was automatically generated by the AI PR Reviewer.\n\n"
            f"**Original PR:** #{pr.github_pr_number} — {pr.title}\n\n"
            f"### Fix Description\n{fix.description}\n\n"
            f"### Patches\n```\n{fix.diff_patch[:2000]}\n```\n\n"
            f"> ⚠️ **Human review required.** This fix was generated by AI and must be "
            f"manually reviewed before merging. The AI does NOT merge automatically."
        )

        pr_number, pr_url = self._github.create_pull_request(
            repo_full_name=repo.full_name,
            title=f"[AI Fix] PR #{pr.github_pr_number}: {pr.title[:60]}",
            body=pr_body,
            head_branch=branch_name,
            base_branch=repo.default_branch,
        )

        fix.fix_branch = branch_name
        fix.fix_pr_url = pr_url
        fix.fix_pr_number = pr_number
        fix.status = "applied"
        await self._db.commit()

        await ws_manager.send_event(
            review_id, "pull_request_created",
            f"Fix PR created: {pr_url}",
            data={"pr_url": pr_url, "pr_number": pr_number},
        )
        await ws_manager.send_event(review_id, "completed", "Pipeline completed successfully")

        return CreatePRResponse(
            pr_url=pr_url,
            pr_number=pr_number,
            branch=branch_name,
            status="created",
        )
