"""Debate manager for structured agent debates and consensus."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import TYPE_CHECKING
from uuid import uuid4

from ..core.agent import AgentQuery, AgentRole
from ..core.message import AgentMessage, MessageType

if TYPE_CHECKING:
    from ..llm import LLMClient
    from .channel import CollaborationChannel


class ConsensusStrategy(str, Enum):
    """Strategy for resolving debates."""

    MAJORITY_VOTE = "majority_vote"
    UNANIMOUS = "unanimous"
    WEIGHTED_EXPERTISE = "weighted_expertise"
    ARCHITECT_TIEBREAK = "architect_tiebreak"


@dataclass
class DebatePosition:
    """An agent's position in a debate."""

    agent_role: AgentRole
    position: str
    rationale: str = ""
    confidence: float = 0.7  # 0.0 to 1.0
    evidence: list[str] = field(default_factory=list)
    concessions: list[str] = field(default_factory=list)


@dataclass
class DebateRound:
    """A single round of debate."""

    round_number: int
    statements: list[tuple[AgentRole, str]] = field(default_factory=list)
    rebuttals: list[tuple[AgentRole, str]] = field(default_factory=list)
    synthesis: str | None = None
    timestamp: datetime = field(default_factory=datetime.utcnow)


@dataclass
class Debate:
    """A structured debate on a technical topic."""

    id: str = field(default_factory=lambda: str(uuid4()))
    topic: str = ""
    initiator: AgentRole | None = None
    positions: dict[AgentRole, DebatePosition] = field(default_factory=dict)
    rounds: list[DebateRound] = field(default_factory=list)
    status: str = "active"  # active, resolved, stalled
    resolution: str | None = None
    created_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class DebateOutcome:
    """Final outcome of a debate."""

    debate_id: str
    topic: str
    resolution: str
    consensus_reached: bool
    winning_position: DebatePosition | None = None
    dissenting_opinions: list[DebatePosition] = field(default_factory=list)
    decision_rationale: str = ""
    action_items: list[str] = field(default_factory=list)
    rounds_taken: int = 0


class DebateManager:
    """
    Manages structured debates between agents.

    Uses configurable consensus strategies to resolve disagreements.
    """

    def __init__(
        self,
        channel: "CollaborationChannel",
        llm_client: "LLMClient" | None = None,
        strategy: ConsensusStrategy = ConsensusStrategy.WEIGHTED_EXPERTISE,
        max_rounds: int = 3,
    ):
        """
        Initialize the debate manager.

        Args:
            channel: Collaboration channel for agent communication.
            llm_client: Optional LLM client for synthesis.
            strategy: Consensus strategy to use.
            max_rounds: Maximum debate rounds.
        """
        self.channel = channel
        self.llm_client = llm_client
        self.strategy = strategy
        self.max_rounds = max_rounds
        self.active_debates: dict[str, Debate] = {}

        # Expertise weights for weighted voting
        # Topic category -> Agent Role -> Weight
        self.expertise_weights: dict[str, dict[AgentRole, float]] = {
            "architecture": {
                AgentRole.ARCHITECT: 1.0,
                AgentRole.CODER: 0.6,
                AgentRole.QA: 0.4,
                AgentRole.DEVOPS: 0.5,
            },
            "implementation": {
                AgentRole.ARCHITECT: 0.6,
                AgentRole.CODER: 1.0,
                AgentRole.QA: 0.5,
                AgentRole.DEVOPS: 0.4,
            },
            "testing": {
                AgentRole.ARCHITECT: 0.4,
                AgentRole.CODER: 0.6,
                AgentRole.QA: 1.0,
                AgentRole.DEVOPS: 0.4,
            },
            "deployment": {
                AgentRole.ARCHITECT: 0.5,
                AgentRole.CODER: 0.4,
                AgentRole.QA: 0.4,
                AgentRole.DEVOPS: 1.0,
            },
            "security": {
                AgentRole.ARCHITECT: 0.7,
                AgentRole.CODER: 0.5,
                AgentRole.QA: 0.8,
                AgentRole.DEVOPS: 0.6,
            },
        }

    async def run_debate(
        self,
        topic: str,
        topic_category: str = "implementation",
        initial_positions: dict[AgentRole, str] | None = None,
    ) -> DebateOutcome:
        """
        Run a full debate cycle on a topic.

        Args:
            topic: The topic to debate.
            topic_category: Category for expertise weighting.
            initial_positions: Optional initial positions by role.

        Returns:
            The debate outcome.
        """
        debate = Debate(topic=topic)
        self.active_debates[debate.id] = debate

        # Initialize positions from provided or gather from agents
        if initial_positions:
            for role, position_text in initial_positions.items():
                debate.positions[role] = DebatePosition(
                    agent_role=role,
                    position=position_text,
                )
        else:
            await self._gather_initial_positions(debate)

        # Run debate rounds
        for round_num in range(self.max_rounds):
            debate_round = await self._run_round(debate, round_num)
            debate.rounds.append(debate_round)

            # Check for early consensus
            if await self._check_consensus(debate):
                break

        # Resolve the debate
        outcome = await self._resolve_debate(debate, topic_category)

        # Clean up
        debate.status = "resolved"
        debate.resolution = outcome.resolution

        return outcome

    async def _gather_initial_positions(self, debate: Debate) -> None:
        """Gather initial positions from all registered agents."""
        for agent in self.channel.get_all_agents():
            role = agent.profile.role

            query = AgentQuery(
                message=AgentMessage(
                    type=MessageType.DEBATE_START,
                    content=f"What is your position on: {debate.topic}",
                ),
                sender=None,
            )

            response = await agent.respond_to_query(query)

            debate.positions[role] = DebatePosition(
                agent_role=role,
                position=response.content,
            )

    async def _run_round(self, debate: Debate, round_num: int) -> DebateRound:
        """Execute a single debate round."""
        debate_round = DebateRound(round_number=round_num + 1)

        # Gather statements - each agent defends their position
        for role, position in debate.positions.items():
            agents = self.channel.get_agents_by_role(role)
            for agent in agents:
                query = AgentQuery(
                    message=AgentMessage(
                        type=MessageType.DEBATE_POSITION,
                        content=f"""Defend your position on: {debate.topic}

Your current position: {position.position}

Other positions:
{self._format_other_positions(debate, role)}

Provide arguments supporting your position and address counterarguments.""",
                    ),
                    sender=None,
                )

                response = await agent.respond_to_query(query)
                debate_round.statements.append((role, response.content))

        # Gather rebuttals
        for role, position in debate.positions.items():
            agents = self.channel.get_agents_by_role(role)
            for agent in agents:
                query = AgentQuery(
                    message=AgentMessage(
                        type=MessageType.DEBATE_POSITION,
                        content=f"""Respond to the arguments from this round:

{self._format_statements(debate_round.statements)}

You may:
1. Concede valid points
2. Rebut weak arguments
3. Propose compromises""",
                    ),
                    sender=None,
                )

                response = await agent.respond_to_query(query)
                debate_round.rebuttals.append((role, response.content))

        return debate_round

    async def _check_consensus(self, debate: Debate) -> bool:
        """Check if consensus has been reached."""
        # Simple check: if all positions are similar, we have consensus
        # In a full implementation, this would use NLP similarity
        positions = list(debate.positions.values())

        if len(positions) <= 1:
            return True

        # For now, assume no early consensus
        return False

    async def _resolve_debate(
        self, debate: Debate, topic_category: str
    ) -> DebateOutcome:
        """Resolve the debate using the configured strategy."""
        if self.strategy == ConsensusStrategy.MAJORITY_VOTE:
            return await self._majority_vote_resolution(debate)
        elif self.strategy == ConsensusStrategy.WEIGHTED_EXPERTISE:
            return await self._weighted_resolution(debate, topic_category)
        elif self.strategy == ConsensusStrategy.ARCHITECT_TIEBREAK:
            return await self._architect_tiebreak_resolution(debate)
        else:  # UNANIMOUS
            return await self._unanimous_resolution(debate)

    async def _majority_vote_resolution(self, debate: Debate) -> DebateOutcome:
        """Resolve by simple majority vote."""
        # Each position gets one vote
        position_votes: dict[str, int] = {}

        for position in debate.positions.values():
            key = position.position[:100]  # Use first 100 chars as key
            position_votes[key] = position_votes.get(key, 0) + 1

        if not position_votes:
            return DebateOutcome(
                debate_id=debate.id,
                topic=debate.topic,
                resolution="No positions to resolve",
                consensus_reached=False,
                rounds_taken=len(debate.rounds),
            )

        # Find winning position
        winning_key = max(position_votes, key=position_votes.get)
        winning_position = None

        for position in debate.positions.values():
            if position.position[:100] == winning_key:
                winning_position = position
                break

        return DebateOutcome(
            debate_id=debate.id,
            topic=debate.topic,
            resolution=winning_position.position if winning_position else "Tie",
            consensus_reached=max(position_votes.values()) > len(debate.positions) / 2,
            winning_position=winning_position,
            rounds_taken=len(debate.rounds),
        )

    async def _weighted_resolution(
        self, debate: Debate, topic_category: str
    ) -> DebateOutcome:
        """Resolve using expertise-weighted voting."""
        weights = self.expertise_weights.get(
            topic_category, self.expertise_weights["implementation"]
        )

        # Calculate weighted scores
        weighted_scores: dict[str, float] = {}

        for role, position in debate.positions.items():
            weight = weights.get(role, 0.5)
            key = position.position[:100]
            weighted_scores[key] = weighted_scores.get(key, 0) + weight

        if not weighted_scores:
            return DebateOutcome(
                debate_id=debate.id,
                topic=debate.topic,
                resolution="No positions to resolve",
                consensus_reached=False,
                rounds_taken=len(debate.rounds),
            )

        # Find winning position
        winning_key = max(weighted_scores, key=weighted_scores.get)
        winning_position = None

        for position in debate.positions.values():
            if position.position[:100] == winning_key:
                winning_position = position
                break

        return DebateOutcome(
            debate_id=debate.id,
            topic=debate.topic,
            resolution=winning_position.position if winning_position else "No consensus",
            consensus_reached=True,
            winning_position=winning_position,
            decision_rationale=f"Weighted expertise voting in {topic_category} category",
            rounds_taken=len(debate.rounds),
        )

    async def _architect_tiebreak_resolution(self, debate: Debate) -> DebateOutcome:
        """Resolve with Architect as tiebreaker."""
        # If Architect has a position, it wins ties
        architect_position = debate.positions.get(AgentRole.ARCHITECT)

        if architect_position:
            return DebateOutcome(
                debate_id=debate.id,
                topic=debate.topic,
                resolution=architect_position.position,
                consensus_reached=True,
                winning_position=architect_position,
                decision_rationale="Architect tiebreak decision",
                rounds_taken=len(debate.rounds),
            )

        # Fall back to majority vote
        return await self._majority_vote_resolution(debate)

    async def _unanimous_resolution(self, debate: Debate) -> DebateOutcome:
        """Require unanimous agreement."""
        positions = list(debate.positions.values())

        if len(positions) == 0:
            return DebateOutcome(
                debate_id=debate.id,
                topic=debate.topic,
                resolution="No positions",
                consensus_reached=False,
                rounds_taken=len(debate.rounds),
            )

        # Check if all positions are the same (simplified)
        first_position = positions[0].position[:100]
        unanimous = all(p.position[:100] == first_position for p in positions)

        if unanimous:
            return DebateOutcome(
                debate_id=debate.id,
                topic=debate.topic,
                resolution=positions[0].position,
                consensus_reached=True,
                winning_position=positions[0],
                rounds_taken=len(debate.rounds),
            )

        return DebateOutcome(
            debate_id=debate.id,
            topic=debate.topic,
            resolution="No unanimous consensus reached",
            consensus_reached=False,
            dissenting_opinions=positions,
            rounds_taken=len(debate.rounds),
        )

    def _format_other_positions(self, debate: Debate, exclude_role: AgentRole) -> str:
        """Format other agents' positions for context."""
        lines = []
        for role, position in debate.positions.items():
            if role != exclude_role:
                lines.append(f"- {role.value}: {position.position}")
        return "\n".join(lines) if lines else "No other positions yet."

    def _format_statements(self, statements: list[tuple[AgentRole, str]]) -> str:
        """Format statements from a debate round."""
        lines = []
        for role, statement in statements:
            lines.append(f"**{role.value}**: {statement}")
        return "\n\n".join(lines)
