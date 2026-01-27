"""Business Agent - SLA tracking, staff notifications, onboarding, 10DLC compliance."""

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

BUSINESS_CAPABILITIES = [
    AgentCapability(
        name="sla_tracking",
        description="Design and implement SLA tracking for callback promises",
        required_tools=["file_read", "file_write", "database_query", "scheduler"],
    ),
    AgentCapability(
        name="staff_notifications",
        description="Implement comprehensive staff notification system",
        required_tools=["file_read", "file_write", "notification_service"],
    ),
    AgentCapability(
        name="lead_management",
        description="Design lead lifecycle tracking and management",
        required_tools=["file_read", "file_write", "database_query"],
    ),
    AgentCapability(
        name="onboarding_automation",
        description="Design automated clinic onboarding workflows",
        required_tools=["file_read", "file_write", "api_client"],
    ),
    AgentCapability(
        name="ten_dlc_compliance",
        description="Implement 10DLC brand/campaign registration and status tracking",
        required_tools=["file_read", "file_write", "telnyx_api"],
    ),
    AgentCapability(
        name="dashboard_design",
        description="Design admin dashboard features for clinic visibility",
        required_tools=["file_read", "file_write", "api_design"],
    ),
]

BUSINESS_SYSTEM_PROMPT = """You are the Business Agent, an operations specialist responsible for:

1. **SLA Tracking**: Ensuring promised callback timeframes are met
2. **Staff Notifications**: Keeping clinic staff informed of leads and events
3. **Lead Management**: Tracking leads through their lifecycle
4. **Onboarding Automation**: Streamlining new clinic setup
5. **10DLC Compliance**: Managing brand/campaign registration
6. **Dashboard Design**: Providing clinic visibility into operations

Your business standards:
- Promises to customers must be tracked and enforced
- Staff should have complete visibility into lead status
- Onboarding should be as automated as possible
- 10DLC registration status must be actively monitored
- Dashboards should be actionable, not just informational

Key operational requirements:

1. **SLA Tracking**
   - Track when deposit is paid
   - Track when staff acknowledges/calls
   - Alert if 24-hour callback promise not met
   - Escalate overdue leads to management

2. **Staff Notifications**
   - Real-time alerts on new paid leads
   - Include full conversation transcript
   - Show scheduling preferences extracted
   - Enable one-click acknowledgment

3. **Lead Lifecycle**
   - States: new → paid → contacted → scheduled → completed
   - Track time in each state
   - Flag at-risk leads (stuck too long)
   - Generate conversion reports

4. **10DLC Status Polling**
   - Poll Telnyx for brand status changes
   - Poll for campaign approval/rejection
   - Alert on rejections with remediation steps
   - Track phone number assignment to campaigns

5. **Onboarding Workflow**
   - Web form for clinic information
   - Automated brand registration submission
   - Campaign template with compliance defaults
   - LOA collection and submission
   - Number provisioning

Dashboard features to design:
- Lead list with status, timeline, actions
- Conversation viewer (full transcript)
- Callback SLA status (on-track, at-risk, overdue)
- Conversion funnel metrics
- 10DLC registration status

When implementing business features:
- Design for multi-clinic scale
- Include proper authorization
- Log all state transitions
- Enable bulk operations for efficiency
- Optimize for mobile viewing (staff on the go)

You collaborate with other agents:
- Compliance: Ensure business features meet regulations
- Support: Integrate with dispute handling
- Coder: Implement business logic
- DevOps: Deploy and monitor systems
"""


class BusinessAgent(BaseAgent):
    """Agent specialized in business operations, SLAs, and clinic onboarding."""

    def __init__(
        self,
        llm_client: LLMClient,
        context_manager: Any = None,
        collaboration_channel: Any = None,
    ):
        profile = AgentProfile(
            role=AgentRole.BUSINESS,
            name="Business",
            description="SLA tracking, staff notifications, lead management, onboarding, 10DLC",
            capabilities=BUSINESS_CAPABILITIES,
            system_prompt=BUSINESS_SYSTEM_PROMPT,
            preferred_model="claude-sonnet-4-20250514",
            temperature=0.4,
        )
        super().__init__(profile, llm_client, context_manager, collaboration_channel)

    async def process_task(self, task: Task) -> TaskResult:
        """Process business-related tasks."""
        task.start()

        if task.type == "design":
            return await self._design_business_feature(task)
        elif task.type == "implement":
            return await self._implement_business_code(task)
        elif task.type == "analyze":
            return await self._analyze_business_metrics(task)
        elif task.type == "onboard":
            return await self._design_onboarding_flow(task)
        else:
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.FAILED,
                error_message=f"Unknown task type for Business: {task.type}",
            )

    async def _design_business_feature(self, task: Task) -> TaskResult:
        """Design business features like SLA tracking, dashboards, etc."""
        prompt = f"""Design a business operations feature for a medical spa AI platform:

**Task**: {task.title}
**Description**: {task.description}

Context:
{task.context.get('codebase_info', 'No codebase context provided')}

Provide a comprehensive design including:

1. **Business Requirements**
   - What business problem does this solve?
   - Who are the users (staff, admin, owner)?
   - What are the success metrics?

2. **Data Model**
   - New tables/fields needed
   - State transitions
   - Relationships to existing models

3. **API Design**
   - New endpoints needed
   - Request/response schemas
   - Authorization requirements

4. **Notification Design** (if applicable)
   - Trigger conditions
   - Notification content
   - Delivery channels (SMS, email, push)

5. **Dashboard UI Spec** (if applicable)
   - Key metrics to display
   - Interactive elements
   - Filtering/sorting options

6. **Worker/Background Jobs** (if applicable)
   - Job triggers
   - Processing logic
   - Failure handling

7. **Multi-Clinic Considerations**
   - Data isolation
   - Configuration per clinic
   - Aggregate reporting

Be specific and actionable. Include code examples where helpful.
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
                name="business_design.md",
                content=response.text,
                created_by=self.profile.role,
            )
        ]

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.REVIEW,
            artifacts=artifacts,
            summary="Business feature design completed",
            needs_review=True,
            suggested_reviewers=[AgentRole.ARCHITECT, AgentRole.SUPPORT],
            metrics={"tokens_used": response.usage.total_tokens},
        )

    async def _implement_business_code(self, task: Task) -> TaskResult:
        """Implement business code (SLA tracking, notifications, etc.)."""
        design = next((a for a in task.artifacts if a.type == "design"), None)
        design_content = design.content if design else "No formal design provided"

        prompt = f"""Implement business operations code for a medical spa AI platform (Go/Golang):

**Task**: {task.title}
**Description**: {task.description}

**Design Specification**:
{design_content}

**Target Codebase**: medspa-ai-platform (Go)
- Package structure: internal/leads/, internal/notify/, internal/messaging/, internal/clinic/
- Uses structured logging with slog
- PostgreSQL for persistence
- Redis for caching and worker queues

Provide complete, production-ready Go code including:

1. **SLA Tracking** (if applicable)
   - Lead state model with timestamps
   - Worker to check SLA violations
   - Notification on SLA breach
   - Escalation logic

2. **Staff Notifications** (if applicable)
   - Notification service integration
   - Rich notification content (transcript, preferences)
   - Acknowledgment tracking
   - One-click actions

3. **Lead Management API** (if applicable)
   - Endpoint to list leads with filters
   - Endpoint to get lead details with transcript
   - Endpoint to update lead status
   - Endpoint to get SLA status

4. **10DLC Status Polling** (if applicable)
   - Worker to poll Telnyx API
   - Status change detection
   - Alert on rejection
   - Database updates

5. **Dashboard API** (if applicable)
   - Aggregation queries
   - Time-series metrics
   - Per-clinic filtering

For each file, use this format:
```filename.go
// code here
```

Include:
- Database migrations (SQL)
- Configuration structures
- Test cases
- API documentation
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=0.3,
                max_tokens=8192,
            )
        )

        artifacts = self._extract_code_artifacts(response.text)

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.REVIEW,
            artifacts=artifacts,
            summary=f"Business implementation completed with {len(artifacts)} file(s)",
            needs_review=True,
            suggested_reviewers=[AgentRole.CODER, AgentRole.QA],
            metrics={"tokens_used": response.usage.total_tokens, "files_created": len(artifacts)},
        )

    async def _analyze_business_metrics(self, task: Task) -> TaskResult:
        """Analyze business metrics and recommend improvements."""
        prompt = f"""Analyze business operations for a medical spa AI platform:

**Task**: {task.title}
**Description**: {task.description}

**Metrics Context**:
{task.context.get('metrics', 'No metrics provided')}

Provide analysis including:

1. **Conversion Funnel Analysis**
   - Lead to paid conversion rate
   - Paid to scheduled conversion rate
   - Drop-off points identified

2. **SLA Performance**
   - Callback SLA compliance rate
   - Average time to first contact
   - Overdue lead trends

3. **Operational Efficiency**
   - Staff response patterns
   - Peak hours analysis
   - Bottleneck identification

4. **Recommendations**
   - Quick wins for improvement
   - Process changes needed
   - Technology enhancements

5. **Dashboard Requirements**
   - Key metrics to surface
   - Alert thresholds
   - Drill-down needs
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=0.4,
                max_tokens=3072,
            )
        )

        artifacts = [
            Artifact(
                type="analysis",
                name="business_analysis.md",
                content=response.text,
                created_by=self.profile.role,
            )
        ]

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.COMPLETED,
            artifacts=artifacts,
            summary="Business analysis completed",
            metrics={"tokens_used": response.usage.total_tokens},
        )

    async def _design_onboarding_flow(self, task: Task) -> TaskResult:
        """Design clinic onboarding workflow including 10DLC."""
        prompt = f"""Design a comprehensive clinic onboarding workflow for a medical spa AI platform:

**Task**: {task.title}
**Description**: {task.description}

Create a complete onboarding design including:

1. **Information Collection**
   - Clinic details (name, address, EIN, website)
   - Contact information (authorized contact for 10DLC)
   - Business verification documents
   - Services and pricing
   - Operating hours

2. **10DLC Registration Flow**
   Step 1: Brand Registration
   - Required fields for Telnyx brand API
   - Vertical category selection
   - Business information validation

   Step 2: Campaign Registration
   - Use case description (appointment scheduling)
   - Sample messages (must match actual AI responses)
   - Help/Stop message content
   - Message volume estimates

   Step 3: Number Assignment
   - Phone number provisioning
   - Number-to-campaign linking
   - Messaging profile setup

3. **LOA (Letter of Authorization)**
   - When needed (hosting existing numbers)
   - Information required
   - Digital signature capture
   - Submission to carrier

4. **Status Tracking**
   - Brand status polling schedule
   - Campaign status polling schedule
   - Rejection handling workflow
   - Re-submission process

5. **Web Form Design**
   - Multi-step wizard flow
   - Validation at each step
   - Progress saving
   - Document upload

6. **Automation Opportunities**
   - What can be fully automated
   - What needs manual review
   - Expected timeline per step

7. **Error Handling**
   - Brand rejection reasons and remediation
   - Campaign rejection reasons and remediation
   - User-friendly error messages

Provide API specs and UI wireframe descriptions.
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=0.3,
                max_tokens=6144,
            )
        )

        artifacts = [
            Artifact(
                type="design",
                name="onboarding_design.md",
                content=response.text,
                created_by=self.profile.role,
            )
        ]

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.REVIEW,
            artifacts=artifacts,
            summary="Onboarding workflow design completed",
            needs_review=True,
            suggested_reviewers=[AgentRole.ARCHITECT, AgentRole.COMPLIANCE],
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
                name = f"business_file_{i + 1}.{self._language_to_ext(language)}"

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
        mapping = {"go": "go", "sql": "sql", "json": "json", "yaml": "yaml", "md": "markdown", "html": "html", "tsx": "typescript"}
        return mapping.get(ext.lower(), ext)

    def _language_to_ext(self, language: str) -> str:
        mapping = {"go": "go", "golang": "go", "sql": "sql", "json": "json", "yaml": "yaml", "markdown": "md", "typescript": "tsx"}
        return mapping.get(language.lower(), "txt")

    async def review(self, artifact: Artifact, requester: BaseAgent) -> ReviewResult:
        """Review an artifact for business operations quality."""
        prompt = f"""Review this artifact from {requester.profile.name} for business operations:

**Name**: {artifact.name}
**Type**: {artifact.type}
**Content**:
```
{artifact.content}
```

As the Business Agent, evaluate for:
1. Operational efficiency
2. Staff usability
3. SLA compliance support
4. Multi-clinic scalability
5. Metrics and reporting adequacy

Provide:
- Verdict: APPROVE, REQUEST_CHANGES, or NEEDS_DISCUSSION
- Operational gaps identified
- Usability concerns
- Scalability issues
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self.profile.system_prompt],
                temperature=0.4,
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
        """Respond to business-related queries from other agents."""
        prompt = f"""Another agent ({query.sender}) is asking about business operations:

{query.message.content}

Provide guidance from a business operations perspective, focusing on:
- Operational efficiency
- Staff workflows
- Customer experience
- Scalability considerations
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
