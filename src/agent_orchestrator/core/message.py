"""Message and conversation types for agent communication."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
from uuid import uuid4

from .agent import AgentRole


class MessageType(str, Enum):
    """Type of message exchanged between agents."""

    TASK_ASSIGNMENT = "task_assignment"
    TASK_RESULT = "task_result"
    REVIEW_REQUEST = "review_request"
    REVIEW_RESPONSE = "review_response"
    DEBATE_START = "debate_start"
    DEBATE_POSITION = "debate_position"
    CONSENSUS_REACHED = "consensus_reached"
    QUERY = "query"
    RESPONSE = "response"
    CONTEXT_UPDATE = "context_update"


@dataclass
class Artifact:
    """Work product from an agent (code, design doc, test, etc.)."""

    id: str = field(default_factory=lambda: str(uuid4()))
    type: str = ""  # "code", "design", "test", "config", "documentation"
    name: str = ""
    content: str = ""
    file_path: str | None = None
    language: str | None = None
    created_by: AgentRole | None = None
    version: int = 1
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentMessage:
    """Message exchanged between agents."""

    id: str = field(default_factory=lambda: str(uuid4()))
    type: MessageType = MessageType.QUERY
    sender_role: AgentRole | None = None
    sender_name: str = ""
    recipient_roles: list[AgentRole] = field(default_factory=list)
    content: str = ""
    artifacts: list[Artifact] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    timestamp: datetime = field(default_factory=datetime.utcnow)
    correlation_id: str = ""  # For tracking related messages
    reply_to: str | None = None  # Parent message ID


@dataclass
class Conversation:
    """A conversation thread between agents or with the orchestrator."""

    id: str = field(default_factory=lambda: str(uuid4()))
    participants: list[AgentRole] = field(default_factory=list)
    messages: list[AgentMessage] = field(default_factory=list)
    context: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    status: str = "active"

    def add_message(self, message: AgentMessage) -> None:
        """Add a message to the conversation."""
        self.messages.append(message)
        self.updated_at = datetime.utcnow()

        # Track participants
        if message.sender_role and message.sender_role not in self.participants:
            self.participants.append(message.sender_role)
