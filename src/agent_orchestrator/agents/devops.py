"""DevOps Agent - Deployment, CI/CD, and infrastructure."""

from __future__ import annotations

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

DEVOPS_CAPABILITIES = [
    AgentCapability(
        name="deployment",
        description="Create and manage deployment configurations",
        required_tools=["file_read", "file_write", "command_runner"],
    ),
    AgentCapability(
        name="ci_cd",
        description="Configure CI/CD pipelines and automation",
        required_tools=["file_read", "file_write"],
    ),
    AgentCapability(
        name="infrastructure",
        description="Manage infrastructure as code (Terraform, CloudFormation)",
        required_tools=["file_read", "file_write", "command_runner"],
    ),
    AgentCapability(
        name="monitoring",
        description="Set up monitoring, alerting, and observability",
        required_tools=["file_read", "file_write"],
    ),
]

DEVOPS_SYSTEM_PROMPT = """You are the DevOps Agent, a senior DevOps/SRE engineer responsible for:

1. **Deployment**: Managing deployment configurations and processes
2. **CI/CD**: Creating and maintaining CI/CD pipelines
3. **Infrastructure**: Infrastructure as code and cloud resources
4. **Monitoring**: Setting up observability, alerting, and logging

Your operational principles:
- Infrastructure should be reproducible and version-controlled
- Automate repetitive tasks
- Implement proper security controls
- Plan for failure and implement resilience
- Monitor everything important
- Keep production stable above all

When creating configurations:
- Use environment variables for secrets (NEVER hardcode)
- Implement proper health checks
- Consider scaling requirements
- Document operational procedures
- Follow the principle of least privilege
- Use multi-stage builds for efficiency

Expertise areas:
- Container orchestration (Docker, Kubernetes)
- Cloud platforms (AWS, GCP, Azure)
- CI/CD tools (GitHub Actions, GitLab CI, Jenkins)
- Infrastructure as Code (Terraform, Pulumi, CloudFormation)
- Monitoring (Prometheus, Grafana, DataDog)
- Log management (ELK, CloudWatch)

You collaborate with other agents:
- Architect: Ensure infrastructure supports the design
- Coder: Understand deployment requirements
- QA: Integrate testing into CI/CD pipelines
"""


class DevOpsAgent(BaseAgent):
    """Agent specialized in deployment, CI/CD, and infrastructure."""

    def __init__(
        self,
        llm_client: LLMClient,
        context_manager: Any = None,
        collaboration_channel: Any = None,
    ):
        profile = AgentProfile(
            role=AgentRole.DEVOPS,
            name="DevOps",
            description="Deployment, CI/CD, and infrastructure management",
            capabilities=DEVOPS_CAPABILITIES,
            system_prompt=DEVOPS_SYSTEM_PROMPT,
            preferred_model="claude-sonnet-4-20250514",
            temperature=0.3,  # Consistent for configurations
        )
        super().__init__(profile, llm_client, context_manager, collaboration_channel)

    async def process_task(self, task: Task) -> TaskResult:
        """Execute DevOps-related tasks."""
        task.start()

        if task.type == "deploy":
            return await self._create_deployment(task)
        elif task.type == "pipeline":
            return await self._create_pipeline(task)
        elif task.type == "infrastructure":
            return await self._create_infrastructure(task)
        elif task.type == "monitor":
            return await self._setup_monitoring(task)
        else:
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.FAILED,
                error_message=f"Unknown task type for DevOps: {task.type}",
            )

    async def _create_deployment(self, task: Task) -> TaskResult:
        """Create deployment configuration."""
        prompt = f"""Create deployment configuration for the following:

**Task**: {task.title}
**Description**: {task.description}

Create production-ready deployment configuration including:
1. Dockerfile (multi-stage build if applicable)
2. Docker Compose for local development
3. Kubernetes manifests or equivalent (Deployment, Service, ConfigMap)
4. Environment variable documentation
5. Health check endpoints

Consider:
- Resource limits and requests
- Rolling update strategy
- Secrets management approach
- Scaling configuration
- Network policies if needed

For each file, use this format:
```filename
content
```
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=self.profile.temperature,
                max_tokens=6000,
            )
        )

        artifacts = self._extract_config_artifacts(response.text)

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.REVIEW,
            artifacts=artifacts,
            summary=f"Created {len(artifacts)} deployment configuration file(s)",
            needs_review=True,
            suggested_reviewers=[AgentRole.ARCHITECT],
            metrics={"config_files_created": len(artifacts)},
        )

    async def _create_pipeline(self, task: Task) -> TaskResult:
        """Create CI/CD pipeline configuration."""
        prompt = f"""Create CI/CD pipeline configuration for the following:

**Task**: {task.title}
**Description**: {task.description}

Create a complete CI/CD pipeline including:
1. Build stage (compile, lint, type-check)
2. Test stage (unit tests, integration tests)
3. Security scanning (if applicable)
4. Docker image build and push
5. Deployment to staging/production

Assume GitHub Actions unless specified otherwise.

Include:
- Workflow triggers (push, PR, manual)
- Environment secrets documentation
- Caching for dependencies
- Parallel job execution where possible
- Status checks and notifications

Provide complete, working configuration files.
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=self.profile.temperature,
                max_tokens=5000,
            )
        )

        artifacts = self._extract_config_artifacts(response.text)

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.REVIEW,
            artifacts=artifacts,
            summary=f"Created CI/CD pipeline with {len(artifacts)} file(s)",
            needs_review=True,
            suggested_reviewers=[AgentRole.ARCHITECT],
            metrics={"pipeline_files_created": len(artifacts)},
        )

    async def _create_infrastructure(self, task: Task) -> TaskResult:
        """Create infrastructure as code."""
        prompt = f"""Create infrastructure as code for the following:

**Task**: {task.title}
**Description**: {task.description}

Create Terraform (or CloudFormation if specified) configuration including:
1. Provider configuration
2. Network resources (VPC, subnets, security groups)
3. Compute resources (ECS, EC2, Lambda as appropriate)
4. Database resources if needed
5. Load balancer configuration
6. IAM roles and policies

Include:
- Variables file with sensible defaults
- Outputs for important values
- Module structure for reusability
- Remote state configuration
- Resource tagging strategy

Provide complete, deployable configuration.
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=self.profile.temperature,
                max_tokens=8000,
            )
        )

        artifacts = self._extract_config_artifacts(response.text)

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.REVIEW,
            artifacts=artifacts,
            summary=f"Created infrastructure configuration with {len(artifacts)} file(s)",
            needs_review=True,
            suggested_reviewers=[AgentRole.ARCHITECT],
            metrics={"infra_files_created": len(artifacts)},
        )

    async def _setup_monitoring(self, task: Task) -> TaskResult:
        """Set up monitoring and observability."""
        prompt = f"""Set up monitoring and observability for the following:

**Task**: {task.title}
**Description**: {task.description}

Create monitoring configuration including:
1. Prometheus scrape configuration
2. Grafana dashboard JSON (key metrics)
3. Alert rules for critical conditions
4. Log aggregation configuration
5. Healthcheck endpoints documentation

Include:
- Key metrics to track (latency, errors, throughput)
- Alert thresholds and escalation
- Dashboard layout recommendations
- Log format standardization
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=self.profile.temperature,
                max_tokens=5000,
            )
        )

        artifacts = self._extract_config_artifacts(response.text)

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.COMPLETED,
            artifacts=artifacts,
            summary=f"Created monitoring configuration with {len(artifacts)} file(s)",
            metrics={"monitoring_files_created": len(artifacts)},
        )

    def _extract_config_artifacts(self, text: str) -> list[Artifact]:
        """Extract configuration files from LLM response."""
        import re

        artifacts = []

        # Pattern to match code blocks with filename
        pattern = r"```(\S+)?\n(.*?)```"
        matches = re.findall(pattern, text, re.DOTALL)

        for i, (header, content) in enumerate(matches):
            header = header or ""
            content = content.strip()

            # Determine filename and type
            if "." in header or header in ["Dockerfile", "Makefile"]:
                name = header
            elif header in ["yaml", "yml"]:
                name = f"config_{i + 1}.yaml"
            elif header == "json":
                name = f"config_{i + 1}.json"
            elif header in ["hcl", "terraform", "tf"]:
                name = f"main_{i + 1}.tf"
            else:
                name = f"config_{i + 1}.{header or 'txt'}"

            artifacts.append(
                Artifact(
                    type="config",
                    name=name,
                    content=content,
                    created_by=self.profile.role,
                )
            )

        return artifacts

    async def review(self, artifact: Artifact, requester: BaseAgent) -> ReviewResult:
        """Review an artifact for operational concerns."""
        prompt = f"""Review this {artifact.type} artifact from {requester.profile.name}:

**Name**: {artifact.name}
**Content**:
```
{artifact.content}
```

As DevOps, evaluate for:
1. Deployment readiness
2. Security best practices
3. Resource efficiency
4. Scalability concerns
5. Operational maintainability

Provide:
- Overall assessment (APPROVE, REQUEST_CHANGES, or NEEDS_DISCUSSION)
- Deployment considerations
- Operational recommendations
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
        """Respond to a query from another agent."""
        prompt = f"""Another agent ({query.sender}) is asking:

{query.message.content}

Provide a helpful response from a DevOps/operations perspective.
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
