"""Base agent abstraction."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from ..llm import ChatMessage, LLMClient
    from .message import Artifact, AgentMessage
    from .task import Task, TaskResult


class AgentRole(str, Enum):
    """Role of an agent in the system."""

    # Development agents
    ARCHITECT = "architect"
    CODER = "coder"
    QA = "qa"
    DEVOPS = "devops"

    # Business agents
    SALES = "sales"
    MARKETING = "marketing"
    CONTENT = "content"
    ANALYTICS = "analytics"

    # MedSpa-specific agents
    COMPLIANCE = "compliance"  # Medical liability, disclaimers, audit trails
    SUPPORT = "support"        # Customer service, dispute resolution, refunds
    BUSINESS = "business"      # SLA tracking, staff notifications, onboarding


@dataclass
class AgentCapability:
    """Defines what an agent can do."""

    name: str
    description: str
    required_tools: list[str] = field(default_factory=list)


@dataclass
class AgentProfile:
    """Agent identity and configuration."""

    role: AgentRole
    name: str
    description: str
    capabilities: list[AgentCapability]
    system_prompt: str
    preferred_model: str = "claude-sonnet-4-20250514"
    temperature: float = 0.7


@dataclass
class AgentQuery:
    """A query from one agent to another."""

    message: "AgentMessage"
    sender: AgentRole | None = None
    context: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentResponse:
    """Response to an agent query."""

    content: str
    artifacts: list["Artifact"] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class ReviewResult:
    """Result of an agent review."""

    artifact_id: str
    reviewer_role: AgentRole
    reviewer_name: str
    verdict: str  # "approve", "request_changes", "needs_discussion", "abstain"
    summary: str
    comments: list[dict[str, Any]] = field(default_factory=list)
    approved_with_comments: bool = False


class BaseAgent(ABC):
    """
    Abstract base class for all agents.

    Agents process tasks, review artifacts, and collaborate with other agents.
    """

    def __init__(
        self,
        profile: AgentProfile,
        llm_client: "LLMClient",
        context_manager: Any = None,  # SharedContextManager
        collaboration_channel: Any = None,  # CollaborationChannel
    ):
        self.profile = profile
        self.llm_client = llm_client
        self.context = context_manager
        self.collaboration = collaboration_channel
        self._conversation_history: list["ChatMessage"] = []

    @abstractmethod
    async def process_task(self, task: "Task") -> "TaskResult":
        """Process an assigned task and return the result."""
        ...

    @abstractmethod
    async def review(self, artifact: "Artifact", requester: "BaseAgent") -> ReviewResult:
        """Review an artifact from another agent."""
        ...

    @abstractmethod
    async def respond_to_query(self, query: AgentQuery) -> AgentResponse:
        """Respond to a query from another agent."""
        ...

    async def request_review(
        self, artifact: "Artifact", reviewers: list[AgentRole]
    ) -> list[ReviewResult]:
        """Request review from peer agents."""
        if self.collaboration is None:
            raise RuntimeError("No collaboration channel configured")

        return await self.collaboration.request_review(
            requester=self,
            artifact=artifact,
            reviewer_roles=reviewers,
        )

    def _build_system_prompt(self, task: "Task") -> str:
        """Build contextual system prompt for a task."""
        base = self.profile.system_prompt

        context_parts = [base]

        if task.context:
            context_parts.append(f"\nTask Context:\n{task.context}")

        if self.context:
            summary = self.context.get_summary()
            if summary:
                context_parts.append(f"\nShared Context:\n{summary}")

        return "\n".join(context_parts)
