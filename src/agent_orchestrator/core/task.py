"""Task and workflow definitions."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from .agent import AgentRole
from .message import Artifact


class TaskStatus(str, Enum):
    """Status of a task."""

    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    REVIEW = "review"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"


class TaskPriority(str, Enum):
    """Priority level of a task."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


@dataclass
class Task:
    """A unit of work assigned to an agent."""

    id: str = field(default_factory=lambda: str(uuid4()))
    type: str = ""  # "implement", "review", "test", "deploy", "design", "fix", "refactor"
    title: str = ""
    description: str = ""
    assigned_to: AgentRole | None = None
    status: TaskStatus = TaskStatus.PENDING
    priority: TaskPriority = TaskPriority.MEDIUM
    dependencies: list[str] = field(default_factory=list)  # Task IDs
    artifacts: list[Artifact] = field(default_factory=list)
    context: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: datetime | None = None
    completed_at: datetime | None = None
    workflow_id: str | None = None
    parent_task_id: str | None = None
    subtasks: list[str] = field(default_factory=list)

    def start(self) -> None:
        """Mark task as started."""
        self.status = TaskStatus.IN_PROGRESS
        self.started_at = datetime.utcnow()

    def complete(self) -> None:
        """Mark task as completed."""
        self.status = TaskStatus.COMPLETED
        self.completed_at = datetime.utcnow()

    def fail(self) -> None:
        """Mark task as failed."""
        self.status = TaskStatus.FAILED
        self.completed_at = datetime.utcnow()


@dataclass
class TaskResult:
    """Result of task execution."""

    task_id: str
    status: TaskStatus
    artifacts: list[Artifact] = field(default_factory=list)
    summary: str = ""
    error_message: str | None = None
    needs_review: bool = False
    suggested_reviewers: list[AgentRole] = field(default_factory=list)
    next_steps: list[str] = field(default_factory=list)
    metrics: dict[str, Any] = field(default_factory=dict)


@dataclass
class WorkflowStep:
    """A step in a workflow."""

    id: str
    name: str
    agent_role: AgentRole
    task_type: str
    description: str
    requires_review: bool = False
    reviewers: list[AgentRole] = field(default_factory=list)
    conditions: dict[str, Any] = field(default_factory=dict)
    on_success: str | None = None  # Next step ID
    on_failure: str | None = None  # Fallback step ID


@dataclass
class Workflow:
    """A multi-step workflow definition."""

    id: str = field(default_factory=lambda: str(uuid4()))
    name: str = ""
    description: str = ""
    steps: list[WorkflowStep] = field(default_factory=list)
    initial_step: str = ""
    context_schema: dict[str, Any] = field(default_factory=dict)

    def get_step(self, step_id: str) -> WorkflowStep | None:
        """Get a step by ID."""
        for step in self.steps:
            if step.id == step_id:
                return step
        return None
