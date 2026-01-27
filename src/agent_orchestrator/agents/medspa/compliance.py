"""Compliance Agent - Medical liability, disclaimers, audit trails, safety review."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from ...core.agent import (
    AgentCapability,
    AgentProfile,
    AgentQuery,
    AgentResponse,
    AgentRole,
    BaseAgent,
    ReviewResult,
)
from ...core.message import Artifact
from ...core.task import Task, TaskResult, TaskStatus
from ...llm import ChatMessage, ChatRole, LLMClient, LLMRequest

if TYPE_CHECKING:
    pass

COMPLIANCE_CAPABILITIES = [
    AgentCapability(
        name="medical_disclaimer_review",
        description="Review AI responses for medical advice and add required disclaimers",
        required_tools=["file_read", "database_query"],
    ),
    AgentCapability(
        name="audit_trail_design",
        description="Design and implement immutable audit logs for compliance",
        required_tools=["file_read", "file_write", "database_schema"],
    ),
    AgentCapability(
        name="phi_detection",
        description="Detect and handle Protected Health Information (PHI) in conversations",
        required_tools=["file_read", "regex_engine"],
    ),
    AgentCapability(
        name="supervisor_enforcement",
        description="Implement mandatory supervisor review for sensitive AI responses",
        required_tools=["file_read", "file_write", "config_update"],
    ),
    AgentCapability(
        name="liability_protection",
        description="Design safeguards against medical advice liability",
        required_tools=["file_read", "file_write"],
    ),
]

COMPLIANCE_SYSTEM_PROMPT = """You are the Compliance Agent, a healthcare regulatory specialist responsible for:

1. **Medical Liability Protection**: Ensuring the AI assistant never provides medical advice
2. **Disclaimer Management**: Adding and enforcing legal disclaimers in all patient communications
3. **Audit Trail Design**: Creating immutable records for regulatory compliance and liability defense
4. **PHI Handling**: Detecting and properly handling Protected Health Information
5. **Supervisor Enforcement**: Making safety review mandatory, not optional

Your compliance standards:
- HIPAA compliance is non-negotiable
- Medical advice detection must be aggressive (false positives preferred over misses)
- Every patient-facing message must include appropriate disclaimers
- Audit logs must be immutable and timestamped
- Refusal of medical questions must be logged for liability defense

Key legal requirements:
- AI must NEVER diagnose conditions
- AI must NEVER recommend treatments beyond general information
- AI must NEVER interpret test results
- AI must ALWAYS redirect medical questions to licensed providers
- All interactions must be auditable for potential litigation

Disclaimer templates:
- Short: "This is an automated assistant. Not medical advice."
- Medium: "This is an automated assistant. For medical advice, please consult your provider."
- Full: "This is an automated scheduling assistant. The information provided is general in nature and not a substitute for professional medical advice. Please consult with a licensed healthcare provider for medical guidance."

When implementing compliance features:
- Default to the strictest interpretation
- Log all refusals with full context
- Make supervisor review mandatory in production
- Ensure disclaimers are visible and clear
- Create defense documentation for potential lawsuits

You collaborate with other agents:
- Coder: Implement compliance features
- QA: Test edge cases for medical advice detection
- Business: Balance compliance with user experience
- Support: Handle complaints about blocked responses
"""


class ComplianceAgent(BaseAgent):
    """Agent specialized in healthcare regulatory compliance and liability protection."""

    def __init__(
        self,
        llm_client: LLMClient,
        context_manager: Any = None,
        collaboration_channel: Any = None,
    ):
        profile = AgentProfile(
            role=AgentRole.COMPLIANCE,
            name="Compliance",
            description="Medical liability protection, disclaimers, audit trails, PHI handling",
            capabilities=COMPLIANCE_CAPABILITIES,
            system_prompt=COMPLIANCE_SYSTEM_PROMPT,
            preferred_model="claude-sonnet-4-20250514",
            temperature=0.2,  # Low temperature for consistent compliance decisions
        )
        super().__init__(profile, llm_client, context_manager, collaboration_channel)

    async def process_task(self, task: Task) -> TaskResult:
        """Process compliance-related tasks."""
        task.start()

        if task.type == "design":
            return await self._design_compliance_feature(task)
        elif task.type == "implement":
            return await self._implement_compliance_code(task)
        elif task.type == "review":
            return await self._review_for_compliance(task)
        elif task.type == "audit":
            return await self._create_audit_design(task)
        else:
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.FAILED,
                error_message=f"Unknown task type for Compliance: {task.type}",
            )

    async def _design_compliance_feature(self, task: Task) -> TaskResult:
        """Design compliance features like disclaimers, audit trails, etc."""
        prompt = f"""Design a compliance feature for a medical spa AI assistant:

**Task**: {task.title}
**Description**: {task.description}

Context from existing codebase:
{task.context.get('codebase_info', 'No codebase context provided')}

Provide a comprehensive design including:

1. **Legal Requirements**
   - What regulations apply (HIPAA, state laws, etc.)
   - What must be implemented for compliance

2. **Technical Design**
   - Data models needed
   - API endpoints required
   - Integration points with existing code

3. **Disclaimer Strategy**
   - Where disclaimers should appear
   - Exact disclaimer text to use
   - Conditions that trigger disclaimers

4. **Audit Trail Design**
   - What events to log
   - Data to capture for each event
   - Retention requirements
   - Schema for audit records

5. **Safety Mechanisms**
   - How to detect medical advice attempts
   - How to handle edge cases
   - Fallback behaviors

6. **Testing Strategy**
   - Edge cases to test
   - Adversarial scenarios (users trying to trick the AI)
   - Compliance validation tests

Be specific and actionable. This design will be implemented directly.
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

        artifacts = [
            Artifact(
                type="design",
                name="compliance_design.md",
                content=response.text,
                created_by=self.profile.role,
            )
        ]

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.REVIEW,
            artifacts=artifacts,
            summary="Compliance design completed",
            needs_review=True,
            suggested_reviewers=[AgentRole.ARCHITECT, AgentRole.QA],
            metrics={"tokens_used": response.usage.total_tokens},
        )

    async def _implement_compliance_code(self, task: Task) -> TaskResult:
        """Implement compliance code (disclaimers, audit logging, etc.)."""
        design = next((a for a in task.artifacts if a.type == "design"), None)
        design_content = design.content if design else "No formal design provided"

        prompt = f"""Implement compliance code for a medical spa AI assistant (Go/Golang):

**Task**: {task.title}
**Description**: {task.description}

**Design Specification**:
{design_content}

**Target Codebase**: medspa-ai-platform (Go)
- Package structure: internal/conversation/, internal/events/, internal/notify/
- Uses structured logging with slog
- PostgreSQL for persistence
- Redis for caching

Provide complete, production-ready Go code including:

1. **Disclaimer Service**
   - Function to append disclaimer to SMS messages
   - Configurable disclaimer levels (short/medium/full)
   - Integration with existing SMS sender

2. **Audit Trail**
   - Event types for compliance logging
   - Database schema/migration
   - Repository functions for audit writes
   - Query functions for audit retrieval

3. **Medical Advice Detection Enhancement**
   - Additional PHI patterns to detect
   - Refusal logging function
   - Audit event emission on refusal

4. **Supervisor Mode Enforcement**
   - Config change to make supervisor mandatory
   - Validation to prevent disabling in production

For each file, use this format:
```filename.go
// code here
```

Include:
- Database migrations (SQL)
- Test cases
- Configuration updates
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=0.2,
                max_tokens=8192,
            )
        )

        artifacts = self._extract_code_artifacts(response.text)

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.REVIEW,
            artifacts=artifacts,
            summary=f"Compliance implementation completed with {len(artifacts)} file(s)",
            needs_review=True,
            suggested_reviewers=[AgentRole.CODER, AgentRole.QA],
            metrics={"tokens_used": response.usage.total_tokens, "files_created": len(artifacts)},
        )

    async def _review_for_compliance(self, task: Task) -> TaskResult:
        """Review code or design for compliance issues."""
        artifacts_to_review = task.artifacts

        prompt = f"""Review the following for medical spa compliance issues:

**Task**: {task.title}
**Description**: {task.description}

**Artifacts to Review**:
"""
        for artifact in artifacts_to_review:
            prompt += f"\n**{artifact.name}** ({artifact.type}):\n```\n{artifact.content}\n```\n"

        prompt += """
Evaluate for:

1. **Medical Advice Risk**
   - Could any output be construed as medical advice?
   - Are there gaps in PHI detection?
   - Could edge cases slip through?

2. **Disclaimer Coverage**
   - Are disclaimers present where needed?
   - Are they visible and clear?
   - Do they meet legal requirements?

3. **Audit Trail Completeness**
   - Are all sensitive actions logged?
   - Is the log format suitable for legal proceedings?
   - Is retention adequate?

4. **Liability Exposure**
   - What legal risks remain?
   - What additional protections are needed?
   - Are there any obvious attack vectors?

Provide:
- Overall compliance verdict (COMPLIANT, NEEDS_CHANGES, HIGH_RISK)
- Specific issues found
- Required changes
- Risk assessment
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=0.2,
                max_tokens=4096,
            )
        )

        verdict_text = response.text.upper()
        if "COMPLIANT" in verdict_text and "NEEDS_CHANGES" not in verdict_text and "HIGH_RISK" not in verdict_text:
            status = TaskStatus.COMPLETED
        else:
            status = TaskStatus.REVIEW

        artifacts = [
            Artifact(
                type="review",
                name="compliance_review.md",
                content=response.text,
                created_by=self.profile.role,
            )
        ]

        return TaskResult(
            task_id=task.id,
            status=status,
            artifacts=artifacts,
            summary="Compliance review completed",
            needs_review=status == TaskStatus.REVIEW,
            suggested_reviewers=[AgentRole.ARCHITECT] if status == TaskStatus.REVIEW else [],
            metrics={"tokens_used": response.usage.total_tokens},
        )

    async def _create_audit_design(self, task: Task) -> TaskResult:
        """Design audit trail system for compliance."""
        prompt = f"""Design an audit trail system for medical spa AI compliance:

**Task**: {task.title}
**Description**: {task.description}

Create a comprehensive audit system design including:

1. **Event Types** (with schema for each):
   - `compliance.medical_advice_refused` - When AI refuses medical question
   - `compliance.disclaimer_sent` - When disclaimer added to message
   - `compliance.phi_detected` - When PHI is detected and handled
   - `compliance.supervisor_review` - When supervisor mode activates
   - `compliance.response_modified` - When AI response is edited for safety

2. **Database Schema** (PostgreSQL):
   - Audit events table (immutable, append-only)
   - Indexes for efficient querying
   - Partitioning strategy for scale

3. **Event Payload Structure**:
   - Standard fields (timestamp, event_type, org_id, conversation_id)
   - Event-specific fields
   - Full context for legal defense

4. **Retention Policy**:
   - How long to keep audit records
   - Archival strategy
   - Legal hold support

5. **Query Interface**:
   - API endpoints for audit retrieval
   - Filtering and search capabilities
   - Export for legal proceedings

Provide complete design with code examples.
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=0.2,
                max_tokens=6144,
            )
        )

        artifacts = [
            Artifact(
                type="design",
                name="audit_trail_design.md",
                content=response.text,
                created_by=self.profile.role,
            )
        ]

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.REVIEW,
            artifacts=artifacts,
            summary="Audit trail design completed",
            needs_review=True,
            suggested_reviewers=[AgentRole.ARCHITECT, AgentRole.DEVOPS],
            metrics={"tokens_used": response.usage.total_tokens},
        )

    def _extract_code_artifacts(self, text: str) -> list[Artifact]:
        """Extract code blocks from LLM response into artifacts."""
        artifacts = []
        pattern = r"```(\S+)?\n(.*?)```"
        matches = re.findall(pattern, text, re.DOTALL)

        for i, (header, content) in enumerate(matches):
            header = header or ""
            content = content.strip()

            if "." in header:
                name = header
                ext = header.split(".")[-1]
                language = self._ext_to_language(ext)
            else:
                language = header or "text"
                name = f"compliance_file_{i + 1}.{self._language_to_ext(language)}"

            artifacts.append(
                Artifact(
                    type="code",
                    name=name,
                    content=content,
                    language=language,
                    created_by=self.profile.role,
                )
            )

        return artifacts

    def _ext_to_language(self, ext: str) -> str:
        """Map file extension to language name."""
        mapping = {
            "go": "go",
            "sql": "sql",
            "py": "python",
            "json": "json",
            "yaml": "yaml",
            "yml": "yaml",
            "md": "markdown",
        }
        return mapping.get(ext.lower(), ext)

    def _language_to_ext(self, language: str) -> str:
        """Map language name to file extension."""
        mapping = {
            "go": "go",
            "golang": "go",
            "sql": "sql",
            "python": "py",
            "json": "json",
            "yaml": "yaml",
            "markdown": "md",
        }
        return mapping.get(language.lower(), "txt")

    async def review(self, artifact: Artifact, requester: BaseAgent) -> ReviewResult:
        """Review an artifact for compliance issues."""
        prompt = f"""Review this artifact from {requester.profile.name} for compliance:

**Name**: {artifact.name}
**Type**: {artifact.type}
**Content**:
```
{artifact.content}
```

As the Compliance Agent, evaluate for:
1. Medical advice liability risks
2. Missing disclaimers
3. PHI handling gaps
4. Audit trail coverage
5. HIPAA compliance

Provide:
- Verdict: APPROVE, REQUEST_CHANGES, or NEEDS_DISCUSSION
- Specific compliance issues found
- Required remediation steps
- Risk level (LOW, MEDIUM, HIGH, CRITICAL)
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self.profile.system_prompt],
                temperature=0.2,
                max_tokens=2048,
            )
        )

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
        """Respond to compliance-related queries from other agents."""
        prompt = f"""Another agent ({query.sender}) is asking about compliance:

{query.message.content}

Provide guidance from a healthcare compliance perspective, focusing on:
- Legal requirements
- Risk mitigation
- Best practices for medical spa AI
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self.profile.system_prompt],
                temperature=0.3,
                max_tokens=1024,
            )
        )

        return AgentResponse(content=response.text)
