"""Agent registry for managing agent instances."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ..core.agent import AgentRole, BaseAgent
from .architect import ArchitectAgent
from .coder import CoderAgent
from .devops import DevOpsAgent
from .qa import QAAgent
from .medspa import ComplianceAgent, SupportAgent, BusinessAgent

if TYPE_CHECKING:
    from ..llm import LLMClient


class AgentRegistry:
    """
    Registry for managing agent instances.

    Provides centralized access to agents by role.
    """

    def __init__(
        self,
        llm_client: "LLMClient",
        context_manager=None,
        collaboration_channel=None,
        include_medspa_agents: bool = True,
    ):
        """
        Initialize the agent registry with all agent types.

        Args:
            llm_client: LLM client for agent completions.
            context_manager: Optional shared context manager.
            collaboration_channel: Optional collaboration channel.
            include_medspa_agents: Whether to include MedSpa-specific agents.
        """
        self._agents: dict[AgentRole, BaseAgent] = {}
        self._llm_client = llm_client
        self._context_manager = context_manager
        self._collaboration_channel = collaboration_channel

        # Initialize all development agents
        self._register_agent(
            ArchitectAgent(llm_client, context_manager, collaboration_channel)
        )
        self._register_agent(
            CoderAgent(llm_client, context_manager, collaboration_channel)
        )
        self._register_agent(
            QAAgent(llm_client, context_manager, collaboration_channel)
        )
        self._register_agent(
            DevOpsAgent(llm_client, context_manager, collaboration_channel)
        )

        # Initialize MedSpa-specific agents
        if include_medspa_agents:
            self._register_agent(
                ComplianceAgent(llm_client, context_manager, collaboration_channel)
            )
            self._register_agent(
                SupportAgent(llm_client, context_manager, collaboration_channel)
            )
            self._register_agent(
                BusinessAgent(llm_client, context_manager, collaboration_channel)
            )

    def _register_agent(self, agent: BaseAgent) -> None:
        """Register an agent in the registry."""
        self._agents[agent.profile.role] = agent

    def get(self, role: AgentRole) -> BaseAgent:
        """
        Get an agent by role.

        Args:
            role: The role of the agent to retrieve.

        Returns:
            The agent instance.

        Raises:
            KeyError: If no agent is registered for the role.
        """
        if role not in self._agents:
            raise KeyError(f"No agent registered for role: {role}")
        return self._agents[role]

    def get_all(self) -> list[BaseAgent]:
        """Get all registered agents."""
        return list(self._agents.values())

    def get_roles(self) -> list[AgentRole]:
        """Get all registered agent roles."""
        return list(self._agents.keys())

    def has(self, role: AgentRole) -> bool:
        """Check if an agent is registered for a role."""
        return role in self._agents

    def set_collaboration_channel(self, channel) -> None:
        """Update the collaboration channel for all agents."""
        self._collaboration_channel = channel
        for agent in self._agents.values():
            agent.collaboration = channel

    def set_context_manager(self, context_manager) -> None:
        """Update the context manager for all agents."""
        self._context_manager = context_manager
        for agent in self._agents.values():
            agent.context = context_manager
