"""Pytest configuration and fixtures."""

import pytest


@pytest.fixture
def sample_task():
    """Create a sample task for testing."""
    from agent_orchestrator.core import Task, TaskStatus

    return Task(
        type="implement",
        title="Add logout button",
        description="Add a logout button to the header component",
        status=TaskStatus.PENDING,
    )
