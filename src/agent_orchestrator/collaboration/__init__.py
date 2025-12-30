"""Peer collaboration system for agents."""

from .channel import CollaborationChannel, DebateOutcome
from .debate import ConsensusStrategy, Debate, DebateManager, DebatePosition
from .review import ReviewOutcome, ReviewProtocol, ReviewVerdict

__all__ = [
    "CollaborationChannel",
    "ConsensusStrategy",
    "Debate",
    "DebateManager",
    "DebateOutcome",
    "DebatePosition",
    "ReviewOutcome",
    "ReviewProtocol",
    "ReviewVerdict",
]
