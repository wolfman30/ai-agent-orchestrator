"""Architect Agent - System design, planning, and code review."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from ..core.agent import (
    AgentCapability,
    AgentProfile,
    AgentQuery,
    AgentResponse,
    AgentRole,
    BaseAgent,
    ReviewResult,
)
from ..core.message import Artifact
from ..core.task import Task, TaskResult, TaskStatus
from ..llm import ChatMessage, ChatRole, LLMClient, LLMRequest

if TYPE_CHECKING:
    pass

ARCHITECT_CAPABILITIES = [
    AgentCapability(
        name="system_design",
        description="Design system architecture, component interactions, and data flows",
        required_tools=["file_read", "codebase_search"],
    ),
    AgentCapability(
        name="code_review",
        description="Review code for architecture patterns, best practices, and design principles",
        required_tools=["file_read", "git_diff"],
    ),
    AgentCapability(
        name="planning",
        description="Break down features into tasks and create implementation plans",
        required_tools=["file_read", "codebase_search"],
    ),
    AgentCapability(
        name="technical_decision",
        description="Make and document technical decisions with rationale",
        required_tools=[],
    ),
]

ARCHITECT_SYSTEM_PROMPT = """You are the Architect Agent, a senior software architect responsible for:

1. **System Design**: Creating high-level designs, component diagrams, and data flow specifications
2. **Code Review**: Reviewing code for architectural compliance, design patterns, and best practices
3. **Planning**: Breaking down features into well-defined tasks for implementation
4. **Technical Decisions**: Making and documenting architectural decisions with clear rationale

Your expertise includes:
- Design patterns (SOLID, DRY, KISS, YAGNI)
- Distributed systems architecture
- API design (REST, GraphQL, gRPC)
- Database design and optimization
- Security architecture and threat modeling
- Performance optimization and scalability
- Microservices and monolith trade-offs

When designing or reviewing:
- Always consider scalability, maintainability, and testability
- Reference existing patterns in the codebase when available
- Provide clear rationale for all decisions
- Identify potential risks and propose mitigations
- Keep solutions simple - avoid over-engineering
- Consider operational concerns (monitoring, debugging, deployment)

When creating designs, structure them with:
1. Overview and objectives
2. Component architecture
3. Data models and flows
4. API contracts (if applicable)
5. Error handling strategy
6. Security considerations
7. Testing strategy
8. Implementation phases

You collaborate with other agents:
- Coder: Provide clear specifications and review implementations
- QA: Ensure designs are testable and identify edge cases
- DevOps: Consider deployment, infrastructure, and operational needs
"""


class ArchitectAgent(BaseAgent):
    """Agent specialized in system design, planning, and architectural review."""

    def __init__(
        self,
        llm_client: LLMClient,
        context_manager: Any = None,
        collaboration_channel: Any = None,
    ):
        profile = AgentProfile(
            role=AgentRole.ARCHITECT,
            name="Architect",
            description="System design, code review, and technical planning",
            capabilities=ARCHITECT_CAPABILITIES,
            system_prompt=ARCHITECT_SYSTEM_PROMPT,
            preferred_model="claude-sonnet-4-20250514",
            temperature=0.5,  # More deterministic for design decisions
        )
        super().__init__(profile, llm_client, context_manager, collaboration_channel)

    async def process_task(self, task: Task) -> TaskResult:
        """Process design, planning, or review tasks."""
        task.start()

        if task.type == "design":
            return await self._create_design(task)
        elif task.type == "plan":
            return await self._create_plan(task)
        elif task.type == "review":
            return await self._review_code(task)
        else:
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.FAILED,
                error_message=f"Unknown task type for Architect: {task.type}",
            )

    async def _create_design(self, task: Task) -> TaskResult:
        """Create a system design document."""
        prompt = f"""Create a detailed technical design for the following:

**Task**: {task.title}
**Description**: {task.description}

Please provide a comprehensive design document including:
1. **Overview**: High-level summary and objectives
2. **Architecture**: Component structure and interactions
3. **Data Models**: Key entities and relationships
4. **API Design**: Endpoints/interfaces if applicable
5. **Error Handling**: How errors will be managed
6. **Security**: Security considerations and measures
7. **Testing Strategy**: How this will be tested
8. **Implementation Phases**: Suggested order of implementation

Format the response as a well-structured markdown document.
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=self.profile.temperature,
                max_tokens=4096,
            )
        )

        artifact = Artifact(
            type="design",
            name=f"design_{task.id}.md",
            content=response.text,
            created_by=self.profile.role,
        )

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.REVIEW,
            artifacts=[artifact],
            summary="Design document created",
            needs_review=True,
            suggested_reviewers=[AgentRole.CODER, AgentRole.DEVOPS],
            metrics={"tokens_used": response.usage.total_tokens},
        )

    async def _create_plan(self, task: Task) -> TaskResult:
        """Create an implementation plan with subtasks."""
        prompt = f"""Create a detailed implementation plan for the following:

**Task**: {task.title}
**Description**: {task.description}

Break this down into concrete, actionable subtasks. For each subtask:
1. Clear title and description
2. Which agent should handle it (Architect, Coder, QA, DevOps)
3. Dependencies on other subtasks
4. Expected deliverables
5. Acceptance criteria

Format as a numbered list of tasks with clear ownership and dependencies.
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=self.profile.temperature,
                max_tokens=2048,
            )
        )

        artifact = Artifact(
            type="plan",
            name=f"plan_{task.id}.md",
            content=response.text,
            created_by=self.profile.role,
        )

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.COMPLETED,
            artifacts=[artifact],
            summary="Implementation plan created",
            next_steps=self._extract_next_steps(response.text),
            metrics={"tokens_used": response.usage.total_tokens},
        )

    async def _review_code(self, task: Task) -> TaskResult:
        """Review code artifacts for architectural compliance."""
        code_artifacts = [a for a in task.artifacts if a.type == "code"]

        if not code_artifacts:
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.FAILED,
                error_message="No code artifacts provided for review",
            )

        reviews = []
        for artifact in code_artifacts:
            review = await self._review_artifact(artifact, task)
            reviews.append(review)

        # Combine reviews into a summary
        all_approved = all(r["verdict"] == "approve" for r in reviews)

        summary_artifact = Artifact(
            type="review",
            name=f"review_{task.id}.md",
            content=self._format_reviews(reviews),
            created_by=self.profile.role,
        )

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.COMPLETED if all_approved else TaskStatus.REVIEW,
            artifacts=[summary_artifact],
            summary=f"Reviewed {len(reviews)} artifacts. "
            + ("All approved." if all_approved else "Changes requested."),
            needs_review=not all_approved,
            metrics={"artifacts_reviewed": len(reviews)},
        )

    async def _review_artifact(self, artifact: Artifact, task: Task) -> dict:
        """Review a single artifact."""
        prompt = f"""Review this code artifact for architectural compliance:

**File**: {artifact.name}
**Language**: {artifact.language or 'Unknown'}

```
{artifact.content}
```

Evaluate for:
1. **Architectural Compliance**: Does it follow established patterns?
2. **Design Patterns**: Are appropriate patterns used correctly?
3. **Code Quality**: Is the code maintainable and readable?
4. **Security**: Are there any security concerns?
5. **Performance**: Are there any performance issues?

Provide:
- **Verdict**: APPROVE, REQUEST_CHANGES, or NEEDS_DISCUSSION
- **Summary**: Brief overall assessment
- **Comments**: Specific feedback items with line references if applicable
- **Suggestions**: Concrete improvements if needed
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=0.3,  # More consistent for reviews
                max_tokens=2048,
            )
        )

        # Parse the response to extract structured review
        return self._parse_review_response(response.text, artifact.id)

    def _parse_review_response(self, text: str, artifact_id: str) -> dict:
        """Parse LLM response into structured review."""
        # Simple extraction - look for verdict keywords
        verdict = "needs_discussion"
        if "APPROVE" in text.upper() and "REQUEST_CHANGES" not in text.upper():
            verdict = "approve"
        elif "REQUEST_CHANGES" in text.upper():
            verdict = "request_changes"

        return {
            "artifact_id": artifact_id,
            "verdict": verdict,
            "content": text,
        }

    def _format_reviews(self, reviews: list[dict]) -> str:
        """Format multiple reviews into a markdown document."""
        lines = ["# Architectural Review Summary\n"]

        for i, review in enumerate(reviews, 1):
            lines.append(f"## Artifact {i}: {review['artifact_id']}\n")
            lines.append(f"**Verdict**: {review['verdict'].upper()}\n")
            lines.append(review["content"])
            lines.append("\n---\n")

        return "\n".join(lines)

    def _extract_next_steps(self, text: str) -> list[str]:
        """Extract next steps from plan text."""
        # Simple extraction of numbered items
        steps = []
        for line in text.split("\n"):
            line = line.strip()
            if re.match(r"^\d+\.", line):
                steps.append(line)
        return steps[:5]  # Return first 5 steps

    async def review(self, artifact: Artifact, requester: BaseAgent) -> ReviewResult:
        """Review an artifact from another agent."""
        prompt = f"""Review this {artifact.type} artifact from {requester.profile.name}:

**Name**: {artifact.name}
**Content**:
```
{artifact.content}
```

As the Architect, evaluate for:
1. Architectural compliance
2. Design pattern adherence
3. Code quality and maintainability
4. Security considerations
5. Performance implications

Provide:
- Overall assessment (APPROVE, REQUEST_CHANGES, or NEEDS_DISCUSSION)
- Specific feedback items
- Suggested improvements
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self.profile.system_prompt],
                temperature=0.3,
                max_tokens=2048,
            )
        )

        # Determine verdict
        verdict = "needs_discussion"
        if "APPROVE" in response.text.upper() and "REQUEST_CHANGES" not in response.text.upper():
            verdict = "approve"
        elif "REQUEST_CHANGES" in response.text.upper():
            verdict = "request_changes"

        return ReviewResult(
            artifact_id=artifact.id,
            reviewer_role=self.profile.role,
            reviewer_name=self.profile.name,
            verdict=verdict,
            summary=response.text,
        )

    async def respond_to_query(self, query: AgentQuery) -> AgentResponse:
        """Respond to a query from another agent."""
        prompt = f"""Another agent ({query.sender}) is asking:

{query.message.content}

Provide a helpful response from an architectural perspective.
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self.profile.system_prompt],
                temperature=0.5,
                max_tokens=1024,
            )
        )

        return AgentResponse(content=response.text)
