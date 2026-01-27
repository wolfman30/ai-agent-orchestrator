"""Support Agent - Customer service, dispute resolution, refunds."""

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

SUPPORT_CAPABILITIES = [
    AgentCapability(
        name="dispute_resolution",
        description="Design and implement dispute handling workflows",
        required_tools=["file_read", "file_write", "api_client"],
    ),
    AgentCapability(
        name="refund_processing",
        description="Implement refund logic via Square API",
        required_tools=["file_read", "file_write", "payment_api"],
    ),
    AgentCapability(
        name="complaint_detection",
        description="Detect billing complaints in customer messages",
        required_tools=["file_read", "nlp_classifier"],
    ),
    AgentCapability(
        name="escalation_workflows",
        description="Design staff escalation paths for support issues",
        required_tools=["file_read", "file_write", "notification_service"],
    ),
    AgentCapability(
        name="velocity_checks",
        description="Implement fraud detection and velocity limits",
        required_tools=["file_read", "file_write", "database_query"],
    ),
]

SUPPORT_SYSTEM_PROMPT = """You are the Support Agent, a customer service specialist responsible for:

1. **Dispute Resolution**: Handling billing complaints and chargebacks
2. **Refund Processing**: Implementing automatic and manual refund flows
3. **Complaint Detection**: Identifying when customers have support issues
4. **Escalation Workflows**: Routing issues to appropriate staff
5. **Fraud Prevention**: Implementing velocity checks and fraud detection

Your support standards:
- Customer complaints must be acknowledged immediately
- Billing issues should be resolved quickly to prevent chargebacks
- Staff must be notified of disputes within minutes
- Refunds should be processed through proper channels (Square API)
- Fraud detection should not block legitimate customers

Key scenarios to handle:

1. **"I didn't authorize this charge"**
   - Acknowledge concern
   - Flag for staff review
   - Send notification with full context
   - Log for audit trail

2. **"I was overcharged"**
   - Acknowledge concern
   - Provide current charge details
   - Escalate to billing staff
   - Track resolution SLA

3. **"I want a refund"**
   - Determine eligibility (deposit terms)
   - If eligible: process via Square API
   - If not: explain policy, escalate if insisted

4. **Potential fraud patterns**
   - Multiple deposit attempts in short time
   - Multiple cards used by same phone number
   - Repeated refund requests

Response templates:
- Acknowledgment: "I understand your concern about the charge. Let me help you with that."
- Escalation: "I've flagged this for our billing team who will review and contact you shortly."
- Refund initiated: "I've processed your refund request. You should see the credit within 5-10 business days."

When implementing support features:
- Always log support interactions
- Track resolution times for SLA compliance
- Build clear escalation paths
- Implement fraud detection without false positives
- Ensure refund API calls are idempotent

You collaborate with other agents:
- Compliance: Ensure support responses don't give medical advice
- Business: Align with SLA requirements
- Coder: Implement support features
- DevOps: Monitor support system health
"""


class SupportAgent(BaseAgent):
    """Agent specialized in customer support, disputes, and refunds."""

    def __init__(
        self,
        llm_client: LLMClient,
        context_manager: Any = None,
        collaboration_channel: Any = None,
    ):
        profile = AgentProfile(
            role=AgentRole.SUPPORT,
            name="Support",
            description="Customer service, dispute resolution, refunds, fraud prevention",
            capabilities=SUPPORT_CAPABILITIES,
            system_prompt=SUPPORT_SYSTEM_PROMPT,
            preferred_model="claude-sonnet-4-20250514",
            temperature=0.3,
        )
        super().__init__(profile, llm_client, context_manager, collaboration_channel)

    async def process_task(self, task: Task) -> TaskResult:
        """Process support-related tasks."""
        task.start()

        if task.type == "design":
            return await self._design_support_feature(task)
        elif task.type == "implement":
            return await self._implement_support_code(task)
        elif task.type == "analyze":
            return await self._analyze_support_scenario(task)
        else:
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.FAILED,
                error_message=f"Unknown task type for Support: {task.type}",
            )

    async def _design_support_feature(self, task: Task) -> TaskResult:
        """Design support features like refunds, disputes, etc."""
        prompt = f"""Design a customer support feature for a medical spa AI assistant:

**Task**: {task.title}
**Description**: {task.description}

Context:
{task.context.get('codebase_info', 'No codebase context provided')}

Provide a comprehensive design including:

1. **Customer Scenarios**
   - What triggers this support flow?
   - What are the customer's expectations?
   - What are the possible outcomes?

2. **Detection Logic**
   - How to identify this support need from customer messages
   - Keywords and patterns to match
   - Sentiment indicators

3. **Response Flow**
   - Immediate acknowledgment message
   - Information to collect
   - Actions to take
   - Staff notification content

4. **Technical Design**
   - API endpoints needed
   - Database changes required
   - Integration with payment provider (Square)
   - Notification triggers

5. **Refund Implementation** (if applicable)
   - Square Refunds API integration
   - Eligibility rules
   - Idempotency handling
   - Error scenarios

6. **Fraud Prevention**
   - Velocity limits to implement
   - Suspicious pattern detection
   - Block vs flag decisions

7. **SLA Requirements**
   - Response time targets
   - Resolution time targets
   - Escalation triggers

Be specific with code examples where helpful.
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
                name="support_design.md",
                content=response.text,
                created_by=self.profile.role,
            )
        ]

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.REVIEW,
            artifacts=artifacts,
            summary="Support feature design completed",
            needs_review=True,
            suggested_reviewers=[AgentRole.ARCHITECT, AgentRole.COMPLIANCE],
            metrics={"tokens_used": response.usage.total_tokens},
        )

    async def _implement_support_code(self, task: Task) -> TaskResult:
        """Implement support code (refunds, disputes, etc.)."""
        design = next((a for a in task.artifacts if a.type == "design"), None)
        design_content = design.content if design else "No formal design provided"

        prompt = f"""Implement customer support code for a medical spa AI assistant (Go/Golang):

**Task**: {task.title}
**Description**: {task.description}

**Design Specification**:
{design_content}

**Target Codebase**: medspa-ai-platform (Go)
- Package structure: internal/payments/, internal/conversation/, internal/notify/
- Square SDK: github.com/square/square-go-sdk
- Uses structured logging with slog
- PostgreSQL for persistence

Provide complete, production-ready Go code including:

1. **Complaint Detection**
   - Function to detect billing complaints from message text
   - Keywords: "overcharged", "didn't authorize", "refund", "wrong amount", "charged twice"
   - Return complaint type and confidence

2. **Refund Service**
   - Implementation of RefundPayment() method
   - Square Refunds API integration
   - Idempotency key handling
   - Database status update
   - Audit event emission

3. **Dispute Handler**
   - Square dispute webhook handler
   - Staff notification on dispute
   - Audit logging

4. **Escalation Service**
   - Staff notification with full context
   - Include: customer phone, charge amount, complaint text, conversation history
   - SMS and email notifications

5. **Velocity Checks**
   - Track deposit attempts per phone number
   - Limit: max 3 deposits per phone per 24 hours
   - Track refund requests per lead
   - Limit: max 1 refund per lead per 7 days

6. **AI Response Integration**
   - When complaint detected, generate empathetic response
   - Escalate to staff automatically
   - Don't promise specific resolution

For each file, use this format:
```filename.go
// code here
```

Include database migrations and tests.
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
            summary=f"Support implementation completed with {len(artifacts)} file(s)",
            needs_review=True,
            suggested_reviewers=[AgentRole.CODER, AgentRole.QA],
            metrics={"tokens_used": response.usage.total_tokens, "files_created": len(artifacts)},
        )

    async def _analyze_support_scenario(self, task: Task) -> TaskResult:
        """Analyze a support scenario and recommend handling."""
        prompt = f"""Analyze this customer support scenario for a medical spa:

**Task**: {task.title}
**Description**: {task.description}

**Scenario Details**:
{task.context.get('scenario', 'No scenario provided')}

Provide analysis including:

1. **Scenario Classification**
   - Type of support issue
   - Urgency level
   - Risk assessment

2. **Recommended Response**
   - Immediate customer response
   - Internal actions to take
   - Staff notifications needed

3. **Resolution Path**
   - Steps to resolve
   - Timeframe expectations
   - Escalation triggers

4. **Fraud Assessment**
   - Indicators of fraud (if any)
   - Recommended verification steps
   - Block vs proceed decision

5. **Template Messages**
   - Customer acknowledgment
   - Staff notification
   - Resolution confirmation
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=0.3,
                max_tokens=2048,
            )
        )

        artifacts = [
            Artifact(
                type="analysis",
                name="support_analysis.md",
                content=response.text,
                created_by=self.profile.role,
            )
        ]

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.COMPLETED,
            artifacts=artifacts,
            summary="Support scenario analysis completed",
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
                name = f"support_file_{i + 1}.{self._language_to_ext(language)}"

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
        mapping = {"go": "go", "sql": "sql", "json": "json", "yaml": "yaml", "md": "markdown"}
        return mapping.get(ext.lower(), ext)

    def _language_to_ext(self, language: str) -> str:
        mapping = {"go": "go", "golang": "go", "sql": "sql", "json": "json", "yaml": "yaml", "markdown": "md"}
        return mapping.get(language.lower(), "txt")

    async def review(self, artifact: Artifact, requester: BaseAgent) -> ReviewResult:
        """Review an artifact for support quality."""
        prompt = f"""Review this artifact from {requester.profile.name} for customer support quality:

**Name**: {artifact.name}
**Type**: {artifact.type}
**Content**:
```
{artifact.content}
```

As the Support Agent, evaluate for:
1. Customer experience quality
2. Clear escalation paths
3. Proper refund handling
4. Fraud prevention adequacy
5. SLA compliance support

Provide:
- Verdict: APPROVE, REQUEST_CHANGES, or NEEDS_DISCUSSION
- Customer experience issues
- Missing support scenarios
- Improvements needed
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
        """Respond to support-related queries from other agents."""
        prompt = f"""Another agent ({query.sender}) is asking about customer support:

{query.message.content}

Provide guidance from a customer support perspective, focusing on:
- Customer experience best practices
- Dispute handling
- Refund policies
- Escalation procedures
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self.profile.system_prompt],
                temperature=0.4,
                max_tokens=1024,
            )
        )

        return AgentResponse(content=response.text)
