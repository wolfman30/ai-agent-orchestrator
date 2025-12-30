"""State management for workflows and conversations."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from ..core.task import TaskResult


class WorkflowStatus(str, Enum):
    """Status of a workflow execution."""

    PENDING = "pending"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class WorkflowExecution:
    """State of a workflow execution."""

    id: str = field(default_factory=lambda: str(uuid4()))
    workflow_id: str = ""
    workflow_name: str = ""
    status: WorkflowStatus = WorkflowStatus.PENDING
    current_step: str = ""
    completed_steps: list[str] = field(default_factory=list)
    context: dict[str, Any] = field(default_factory=dict)
    results: dict[str, dict] = field(default_factory=dict)  # step_id -> TaskResult dict
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error: str | None = None

    def to_dict(self) -> dict:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        # Convert datetime objects to ISO strings
        if self.started_at:
            data["started_at"] = self.started_at.isoformat()
        if self.completed_at:
            data["completed_at"] = self.completed_at.isoformat()
        data["status"] = self.status.value
        return data

    @classmethod
    def from_dict(cls, data: dict) -> "WorkflowExecution":
        """Create from dictionary."""
        # Convert ISO strings back to datetime
        if data.get("started_at") and isinstance(data["started_at"], str):
            data["started_at"] = datetime.fromisoformat(data["started_at"])
        if data.get("completed_at") and isinstance(data["completed_at"], str):
            data["completed_at"] = datetime.fromisoformat(data["completed_at"])
        # Convert status string to enum
        if isinstance(data.get("status"), str):
            data["status"] = WorkflowStatus(data["status"])
        return cls(**data)


class StateStore(ABC):
    """Abstract base class for state storage backends."""

    @abstractmethod
    async def save(self, key: str, value: dict) -> None:
        """Save a value to the store."""
        ...

    @abstractmethod
    async def load(self, key: str) -> dict | None:
        """Load a value from the store."""
        ...

    @abstractmethod
    async def delete(self, key: str) -> None:
        """Delete a value from the store."""
        ...

    @abstractmethod
    async def list_keys(self, prefix: str) -> list[str]:
        """List all keys with a given prefix."""
        ...


class MemoryStateStore(StateStore):
    """In-memory state store for development and testing."""

    def __init__(self):
        self._data: dict[str, dict] = {}

    async def save(self, key: str, value: dict) -> None:
        """Save a value to the store."""
        self._data[key] = value

    async def load(self, key: str) -> dict | None:
        """Load a value from the store."""
        return self._data.get(key)

    async def delete(self, key: str) -> None:
        """Delete a value from the store."""
        self._data.pop(key, None)

    async def list_keys(self, prefix: str) -> list[str]:
        """List all keys with a given prefix."""
        return [k for k in self._data.keys() if k.startswith(prefix)]

    def clear(self) -> None:
        """Clear all data (useful for testing)."""
        self._data.clear()


class StateManager:
    """
    Manages workflow and agent state.

    Supports pluggable storage backends (memory, Redis).
    """

    def __init__(self, store: StateStore):
        """
        Initialize the state manager.

        Args:
            store: The storage backend to use.
        """
        self.store = store

    async def save_execution(self, execution: WorkflowExecution) -> None:
        """
        Persist workflow execution state.

        Args:
            execution: The workflow execution to save.
        """
        key = f"workflow_execution:{execution.id}"
        await self.store.save(key, execution.to_dict())

    async def load_execution(self, execution_id: str) -> WorkflowExecution | None:
        """
        Load workflow execution state.

        Args:
            execution_id: The ID of the execution to load.

        Returns:
            The workflow execution, or None if not found.
        """
        key = f"workflow_execution:{execution_id}"
        data = await self.store.load(key)
        if data:
            return WorkflowExecution.from_dict(data)
        return None

    async def delete_execution(self, execution_id: str) -> None:
        """
        Delete workflow execution state.

        Args:
            execution_id: The ID of the execution to delete.
        """
        key = f"workflow_execution:{execution_id}"
        await self.store.delete(key)

    async def list_executions(
        self, status: WorkflowStatus | None = None
    ) -> list[WorkflowExecution]:
        """
        List all workflow executions.

        Args:
            status: Optional filter by status.

        Returns:
            List of workflow executions.
        """
        keys = await self.store.list_keys("workflow_execution:")
        executions = []

        for key in keys:
            data = await self.store.load(key)
            if data:
                execution = WorkflowExecution.from_dict(data)
                if status is None or execution.status == status:
                    executions.append(execution)

        return executions

    async def save_context(self, context_id: str, context: dict) -> None:
        """
        Save shared context.

        Args:
            context_id: The context identifier.
            context: The context data.
        """
        key = f"context:{context_id}"
        await self.store.save(key, context)

    async def load_context(self, context_id: str) -> dict | None:
        """
        Load shared context.

        Args:
            context_id: The context identifier.

        Returns:
            The context data, or None if not found.
        """
        key = f"context:{context_id}"
        return await self.store.load(key)

    async def update_step_result(
        self, execution_id: str, step_id: str, result: TaskResult
    ) -> None:
        """
        Update the result of a workflow step.

        Args:
            execution_id: The workflow execution ID.
            step_id: The step ID.
            result: The task result.
        """
        execution = await self.load_execution(execution_id)
        if execution:
            # Convert TaskResult to dict for storage
            execution.results[step_id] = {
                "task_id": result.task_id,
                "status": result.status.value,
                "summary": result.summary,
                "error_message": result.error_message,
                "needs_review": result.needs_review,
                "artifact_count": len(result.artifacts),
            }
            await self.save_execution(execution)
