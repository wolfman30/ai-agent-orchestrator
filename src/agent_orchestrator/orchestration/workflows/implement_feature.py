"""Predefined workflow for implementing a feature end-to-end."""

from ...core.agent import AgentRole
from ...core.task import Workflow, WorkflowStep

IMPLEMENT_FEATURE_WORKFLOW = Workflow(
    name="implement_feature",
    description="End-to-end feature implementation from design to deployment configuration",
    steps=[
        WorkflowStep(
            id="design",
            name="Create Design",
            agent_role=AgentRole.ARCHITECT,
            task_type="design",
            description="Create technical design for the feature",
            requires_review=True,
            reviewers=[AgentRole.CODER, AgentRole.DEVOPS],
            on_success="implement",
            on_failure="design_revision",
        ),
        WorkflowStep(
            id="design_revision",
            name="Revise Design",
            agent_role=AgentRole.ARCHITECT,
            task_type="design",
            description="Revise design based on feedback",
            on_success="implement",
        ),
        WorkflowStep(
            id="implement",
            name="Implement Feature",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="Implement the feature based on design",
            requires_review=True,
            reviewers=[AgentRole.ARCHITECT, AgentRole.QA],
            on_success="test",
            on_failure="implement_revision",
        ),
        WorkflowStep(
            id="implement_revision",
            name="Revise Implementation",
            agent_role=AgentRole.CODER,
            task_type="fix",
            description="Address review feedback and revise implementation",
            on_success="test",
        ),
        WorkflowStep(
            id="test",
            name="Write Tests",
            agent_role=AgentRole.QA,
            task_type="test",
            description="Write comprehensive tests for the feature",
            requires_review=True,
            reviewers=[AgentRole.CODER],
            on_success="deploy_config",
        ),
        WorkflowStep(
            id="deploy_config",
            name="Create Deployment Config",
            agent_role=AgentRole.DEVOPS,
            task_type="deploy",
            description="Create or update deployment configuration",
            requires_review=True,
            reviewers=[AgentRole.ARCHITECT],
            on_success=None,  # End of workflow
        ),
    ],
    initial_step="design",
)


# Simpler workflow for bug fixes
BUG_FIX_WORKFLOW = Workflow(
    name="bug_fix",
    description="Bug fix workflow with testing",
    steps=[
        WorkflowStep(
            id="analyze",
            name="Analyze Bug",
            agent_role=AgentRole.QA,
            task_type="analyze",
            description="Analyze the bug and identify root cause",
            on_success="fix",
        ),
        WorkflowStep(
            id="fix",
            name="Fix Bug",
            agent_role=AgentRole.CODER,
            task_type="fix",
            description="Implement the bug fix",
            requires_review=True,
            reviewers=[AgentRole.QA],
            on_success="test",
        ),
        WorkflowStep(
            id="test",
            name="Write Regression Tests",
            agent_role=AgentRole.QA,
            task_type="test",
            description="Write tests to prevent regression",
            on_success=None,
        ),
    ],
    initial_step="analyze",
)


# Workflow for code review
CODE_REVIEW_WORKFLOW = Workflow(
    name="code_review",
    description="Comprehensive code review workflow",
    steps=[
        WorkflowStep(
            id="architecture_review",
            name="Architecture Review",
            agent_role=AgentRole.ARCHITECT,
            task_type="review",
            description="Review code for architectural compliance",
            on_success="quality_review",
        ),
        WorkflowStep(
            id="quality_review",
            name="Quality Review",
            agent_role=AgentRole.QA,
            task_type="review",
            description="Review code for quality and test coverage",
            on_success="ops_review",
        ),
        WorkflowStep(
            id="ops_review",
            name="Operations Review",
            agent_role=AgentRole.DEVOPS,
            task_type="review",
            description="Review code for operational concerns",
            on_success=None,
        ),
    ],
    initial_step="architecture_review",
)


# Registry of available workflows
WORKFLOW_REGISTRY = {
    "implement_feature": IMPLEMENT_FEATURE_WORKFLOW,
    "bug_fix": BUG_FIX_WORKFLOW,
    "code_review": CODE_REVIEW_WORKFLOW,
}


def get_workflow(name: str) -> Workflow | None:
    """Get a workflow by name."""
    return WORKFLOW_REGISTRY.get(name)


def list_workflows() -> list[str]:
    """List available workflow names."""
    return list(WORKFLOW_REGISTRY.keys())
