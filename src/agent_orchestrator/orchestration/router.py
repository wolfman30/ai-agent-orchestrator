"""Task router for assigning tasks to appropriate agents."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from ..core.agent import AgentRole
from ..core.task import Task


@dataclass
class RoutingRule:
    """Rule for routing tasks to agents."""

    task_type: str
    agent_role: AgentRole
    conditions: dict[str, Any] = field(default_factory=dict)
    priority: int = 0  # Higher priority rules are checked first


class TaskRouter:
    """
    Routes tasks to appropriate agents based on type and context.

    Uses a priority-based rule system with fallback to default routing.
    """

    def __init__(self):
        """Initialize the task router with default routing rules."""
        self.rules: list[RoutingRule] = []

        # Default routing by task type
        self._default_routing = {
            # Architect tasks
            "design": AgentRole.ARCHITECT,
            "plan": AgentRole.ARCHITECT,
            "architecture_review": AgentRole.ARCHITECT,
            # Coder tasks
            "implement": AgentRole.CODER,
            "fix": AgentRole.CODER,
            "refactor": AgentRole.CODER,
            "debug": AgentRole.CODER,
            # QA tasks
            "test": AgentRole.QA,
            "analyze": AgentRole.QA,
            "security_review": AgentRole.QA,
            "quality_review": AgentRole.QA,
            # DevOps tasks
            "deploy": AgentRole.DEVOPS,
            "pipeline": AgentRole.DEVOPS,
            "infrastructure": AgentRole.DEVOPS,
            "monitor": AgentRole.DEVOPS,
            # Generic review goes to Architect by default
            "review": AgentRole.ARCHITECT,
        }

    def add_rule(self, rule: RoutingRule) -> None:
        """
        Add a custom routing rule.

        Args:
            rule: The routing rule to add.
        """
        self.rules.append(rule)
        # Sort by priority (descending)
        self.rules.sort(key=lambda r: -r.priority)

    def remove_rule(self, task_type: str) -> None:
        """
        Remove all rules for a task type.

        Args:
            task_type: The task type to remove rules for.
        """
        self.rules = [r for r in self.rules if r.task_type != task_type]

    def route(self, task: Task) -> AgentRole:
        """
        Determine which agent should handle a task.

        Args:
            task: The task to route.

        Returns:
            The agent role that should handle the task.
        """
        # Check custom rules first (already sorted by priority)
        for rule in self.rules:
            if self._matches_rule(task, rule):
                return rule.agent_role

        # Fall back to default routing
        return self._default_routing.get(task.type, AgentRole.ARCHITECT)

    def route_multiple(self, tasks: list[Task]) -> dict[AgentRole, list[Task]]:
        """
        Route multiple tasks and group by agent.

        Args:
            tasks: List of tasks to route.

        Returns:
            Dictionary mapping agent roles to their assigned tasks.
        """
        routed: dict[AgentRole, list[Task]] = {}

        for task in tasks:
            role = self.route(task)
            if role not in routed:
                routed[role] = []
            routed[role].append(task)

        return routed

    def _matches_rule(self, task: Task, rule: RoutingRule) -> bool:
        """
        Check if a task matches a routing rule.

        Args:
            task: The task to check.
            rule: The rule to match against.

        Returns:
            True if the task matches the rule.
        """
        # Must match task type
        if rule.task_type != task.type:
            return False

        # Check all conditions
        for key, expected_value in rule.conditions.items():
            actual_value = task.context.get(key)
            if actual_value != expected_value:
                return False

        return True

    def get_routing_info(self) -> dict[str, AgentRole]:
        """
        Get the current routing configuration.

        Returns:
            Dictionary mapping task types to agent roles.
        """
        # Start with defaults
        info = dict(self._default_routing)

        # Override with custom rules (lower priority first)
        for rule in reversed(self.rules):
            if not rule.conditions:  # Only include unconditional rules
                info[rule.task_type] = rule.agent_role

        return info
