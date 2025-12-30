"""Collaboration channel for agent-to-agent communication."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any, Callable
from uuid import uuid4

from ..core.agent import AgentQuery, AgentResponse, AgentRole, BaseAgent, ReviewResult
from ..core.message import AgentMessage, Artifact, MessageType

if TYPE_CHECKING:
    pass


@dataclass
class ChannelMessage:
    """Internal message wrapper for the channel."""

    id: str = field(default_factory=lambda: str(uuid4()))
    message: AgentMessage | None = None
    timestamp: datetime = field(default_factory=datetime.utcnow)
    processed: bool = False


class CollaborationChannel:
    """
    Central hub for agent-to-agent communication.

    Implements pub/sub pattern for decoupled messaging between agents.
    Supports:
    - Direct messaging between agents
    - Review requests and responses
    - Debate initiation and participation
    - Broadcast messages
    """

    def __init__(self):
        """Initialize the collaboration channel."""
        self._subscribers: dict[AgentRole, list[BaseAgent]] = defaultdict(list)
        self._message_queue: asyncio.Queue = asyncio.Queue()
        self._message_handlers: dict[MessageType, list[Callable]] = defaultdict(list)
        self._message_history: list[ChannelMessage] = []

    def register_agent(self, agent: BaseAgent) -> None:
        """
        Register an agent to receive messages.

        Args:
            agent: The agent to register.
        """
        role = agent.profile.role
        if agent not in self._subscribers[role]:
            self._subscribers[role].append(agent)

    def unregister_agent(self, agent: BaseAgent) -> None:
        """
        Unregister an agent from receiving messages.

        Args:
            agent: The agent to unregister.
        """
        role = agent.profile.role
        if agent in self._subscribers[role]:
            self._subscribers[role].remove(agent)

    def add_handler(
        self, message_type: MessageType, handler: Callable
    ) -> None:
        """
        Add a message handler for a specific message type.

        Args:
            message_type: The type of message to handle.
            handler: Async function to call when message received.
        """
        self._message_handlers[message_type].append(handler)

    async def broadcast(self, message: AgentMessage) -> None:
        """
        Broadcast a message to all registered agents.

        Args:
            message: The message to broadcast.
        """
        channel_msg = ChannelMessage(message=message)
        self._message_history.append(channel_msg)

        # Put in queue for async processing
        await self._message_queue.put(channel_msg)

        # Call registered handlers
        for handler in self._message_handlers.get(message.type, []):
            await handler(message)

    async def send_to_role(
        self,
        message: AgentMessage,
        role: AgentRole,
    ) -> list[AgentResponse]:
        """
        Send a message to all agents of a specific role.

        Args:
            message: The message to send.
            role: The role to send to.

        Returns:
            List of responses from all agents of that role.
        """
        responses = []

        for agent in self._subscribers.get(role, []):
            query = AgentQuery(
                message=message,
                sender=message.sender_role,
            )
            response = await agent.respond_to_query(query)
            responses.append(response)

        return responses

    async def request_review(
        self,
        requester: BaseAgent,
        artifact: Artifact,
        reviewer_roles: list[AgentRole],
    ) -> list[ReviewResult]:
        """
        Request review of an artifact from specified agent roles.

        Args:
            requester: The agent requesting the review.
            artifact: The artifact to review.
            reviewer_roles: List of roles to request review from.

        Returns:
            List of review results from all reviewers.
        """
        reviews = []

        # Create review request message for history
        request_message = AgentMessage(
            type=MessageType.REVIEW_REQUEST,
            sender_role=requester.profile.role,
            sender_name=requester.profile.name,
            recipient_roles=reviewer_roles,
            content=f"Review requested for artifact: {artifact.name}",
            artifacts=[artifact],
        )
        await self.broadcast(request_message)

        # Request review from each role
        for role in reviewer_roles:
            for agent in self._subscribers.get(role, []):
                if agent == requester:
                    continue  # Don't review own work

                review = await agent.review(artifact, requester)
                reviews.append(review)

                # Record the review response
                response_message = AgentMessage(
                    type=MessageType.REVIEW_RESPONSE,
                    sender_role=agent.profile.role,
                    sender_name=agent.profile.name,
                    content=review.summary,
                    metadata={"verdict": review.verdict},
                    reply_to=request_message.id,
                )
                await self.broadcast(response_message)

        return reviews

    async def initiate_debate(
        self,
        initiator: BaseAgent,
        topic: str,
        initial_positions: dict[str, str],
    ) -> "DebateOutcome":
        """
        Initiate a structured debate among agents.

        Args:
            initiator: The agent starting the debate.
            topic: The topic of debate.
            initial_positions: Initial positions by role name.

        Returns:
            The outcome of the debate.
        """
        from .debate import DebateManager, DebateOutcome

        # Create debate message
        debate_message = AgentMessage(
            type=MessageType.DEBATE_START,
            sender_role=initiator.profile.role,
            sender_name=initiator.profile.name,
            content=f"Debate initiated: {topic}",
            metadata={"positions": initial_positions},
        )
        await self.broadcast(debate_message)

        # Use debate manager to run the debate
        # Note: In a full implementation, the debate manager would be injected
        # For now, we'll create a simple resolution

        # Gather positions from all agents
        all_positions: dict[AgentRole, str] = {}

        for role_name, position in initial_positions.items():
            try:
                role = AgentRole(role_name.lower())
                all_positions[role] = position
            except ValueError:
                continue

        # Ask each agent for their position on the topic
        for role, agents in self._subscribers.items():
            if role not in all_positions:
                for agent in agents:
                    query = AgentQuery(
                        message=AgentMessage(
                            type=MessageType.DEBATE_START,
                            content=f"Topic: {topic}\nInitial positions: {initial_positions}",
                            sender_role=initiator.profile.role,
                        ),
                        sender=initiator.profile.role,
                    )
                    response = await agent.respond_to_query(query)
                    all_positions[role] = response.content

        # Simple resolution: return the debate outcome
        # In production, this would use the DebateManager for multi-round debates
        return DebateOutcome(
            debate_id=str(uuid4()),
            topic=topic,
            resolution="Consensus pending further discussion",
            consensus_reached=False,
            positions=all_positions,
        )

    def get_message_history(
        self,
        limit: int = 100,
        message_type: MessageType | None = None,
    ) -> list[AgentMessage]:
        """
        Get message history from the channel.

        Args:
            limit: Maximum number of messages to return.
            message_type: Optional filter by message type.

        Returns:
            List of messages.
        """
        messages = []

        for channel_msg in reversed(self._message_history):
            if channel_msg.message is None:
                continue

            if message_type and channel_msg.message.type != message_type:
                continue

            messages.append(channel_msg.message)

            if len(messages) >= limit:
                break

        return list(reversed(messages))

    def get_agents_by_role(self, role: AgentRole) -> list[BaseAgent]:
        """Get all agents registered for a specific role."""
        return self._subscribers.get(role, [])

    def get_all_agents(self) -> list[BaseAgent]:
        """Get all registered agents."""
        agents = []
        for role_agents in self._subscribers.values():
            agents.extend(role_agents)
        return agents


@dataclass
class DebateOutcome:
    """Outcome of a debate between agents."""

    debate_id: str
    topic: str
    resolution: str
    consensus_reached: bool
    positions: dict[AgentRole, str] = field(default_factory=dict)
    winning_position: str | None = None
    decision_rationale: str = ""
    action_items: list[str] = field(default_factory=list)
