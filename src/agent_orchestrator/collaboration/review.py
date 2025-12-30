"""Review protocol for multi-round artifact reviews."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING

from ..core.agent import AgentRole, BaseAgent, ReviewResult
from ..core.message import Artifact

if TYPE_CHECKING:
    from .channel import CollaborationChannel


class ReviewVerdict(str, Enum):
    """Possible review verdicts."""

    APPROVE = "approve"
    REQUEST_CHANGES = "request_changes"
    NEEDS_DISCUSSION = "needs_discussion"
    ABSTAIN = "abstain"


@dataclass
class ReviewComment:
    """A specific feedback item in a review."""

    line_number: int | None = None
    file_path: str | None = None
    severity: str = "suggestion"  # "critical", "major", "minor", "suggestion"
    content: str = ""
    suggested_fix: str | None = None


@dataclass
class ReviewRound:
    """A single round of reviews."""

    round_number: int
    reviews: list[ReviewResult] = field(default_factory=list)
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class ReviewOutcome:
    """Final outcome of a review process."""

    artifact_id: str
    final_verdict: ReviewVerdict
    rounds_taken: int
    all_reviews: list[ReviewResult] = field(default_factory=list)
    unresolved_comments: list[ReviewComment] = field(default_factory=list)
    approved: bool = False
    timestamp: datetime = field(default_factory=datetime.utcnow)


class ReviewProtocol:
    """
    Manages the review workflow between agents.

    Supports multiple rounds of review until consensus is reached
    or maximum rounds are exhausted.
    """

    def __init__(
        self,
        channel: "CollaborationChannel",
        max_rounds: int = 3,
    ):
        """
        Initialize the review protocol.

        Args:
            channel: The collaboration channel for agent communication.
            max_rounds: Maximum number of review rounds before escalation.
        """
        self.channel = channel
        self.max_rounds = max_rounds
        self.review_history: dict[str, list[ReviewRound]] = defaultdict(list)

    async def conduct_review(
        self,
        artifact: Artifact,
        author: BaseAgent,
        reviewers: list[AgentRole],
    ) -> ReviewOutcome:
        """
        Conduct a full review cycle with multiple rounds if needed.

        Args:
            artifact: The artifact to review.
            author: The agent who created the artifact.
            reviewers: List of agent roles to request review from.

        Returns:
            The final review outcome.
        """
        current_artifact = artifact
        all_reviews: list[ReviewResult] = []

        for round_num in range(self.max_rounds):
            # Request reviews from all specified roles
            reviews = await self.channel.request_review(
                requester=author,
                artifact=current_artifact,
                reviewer_roles=reviewers,
            )

            # Record this round
            review_round = ReviewRound(
                round_number=round_num + 1,
                reviews=reviews,
            )
            self.review_history[artifact.id].append(review_round)
            all_reviews.extend(reviews)

            # Check if all approved
            if all(r.verdict == "approve" for r in reviews):
                return ReviewOutcome(
                    artifact_id=artifact.id,
                    final_verdict=ReviewVerdict.APPROVE,
                    rounds_taken=round_num + 1,
                    all_reviews=all_reviews,
                    approved=True,
                )

            # Check if needs discussion (escalate to debate)
            if any(r.verdict == "needs_discussion" for r in reviews):
                # In a full implementation, this would trigger a debate
                return ReviewOutcome(
                    artifact_id=artifact.id,
                    final_verdict=ReviewVerdict.NEEDS_DISCUSSION,
                    rounds_taken=round_num + 1,
                    all_reviews=all_reviews,
                    approved=False,
                )

            # Check for request changes
            change_requests = [r for r in reviews if r.verdict == "request_changes"]

            if change_requests and round_num < self.max_rounds - 1:
                # In a full implementation, the author would revise the artifact
                # For now, we continue to the next round with the same artifact
                continue

        # Max rounds exhausted without approval
        return ReviewOutcome(
            artifact_id=artifact.id,
            final_verdict=ReviewVerdict.REQUEST_CHANGES,
            rounds_taken=self.max_rounds,
            all_reviews=all_reviews,
            approved=False,
            unresolved_comments=self._extract_unresolved_comments(all_reviews),
        )

    def _extract_unresolved_comments(
        self, reviews: list[ReviewResult]
    ) -> list[ReviewComment]:
        """Extract unresolved comments from reviews."""
        comments = []

        for review in reviews:
            if review.verdict == "request_changes":
                # In a full implementation, we would parse the review comments
                comments.append(
                    ReviewComment(
                        content=review.summary,
                        severity="major",
                    )
                )

        return comments

    def get_review_history(self, artifact_id: str) -> list[ReviewRound]:
        """Get the review history for an artifact."""
        return self.review_history.get(artifact_id, [])

    def clear_history(self, artifact_id: str | None = None) -> None:
        """
        Clear review history.

        Args:
            artifact_id: If specified, clear only this artifact's history.
                        Otherwise, clear all history.
        """
        if artifact_id:
            self.review_history.pop(artifact_id, None)
        else:
            self.review_history.clear()
