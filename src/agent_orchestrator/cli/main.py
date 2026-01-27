"""CLI interface for the agent orchestrator."""

from __future__ import annotations

import asyncio
import json
import os
import sys
from pathlib import Path

import click

from ..agents import AgentRegistry
from ..collaboration import CollaborationChannel, ReviewProtocol
from ..config import Settings
from ..core.agent import AgentRole
from ..llm.providers.anthropic_client import AnthropicClient
from ..llm.providers.openai_client import OpenAIClient
from ..orchestration import (
    TaskRouter,
    WorkflowExecutor,
    get_workflow,
    list_workflows,
)


def get_llm_client(settings: Settings):
    """Create the appropriate LLM client based on settings."""
    llm_settings = settings.llm

    # Prefer Anthropic if API key is available
    if llm_settings.anthropic_api_key:
        return AnthropicClient(
            api_key=llm_settings.anthropic_api_key,
            default_model=llm_settings.anthropic_default_model,
            timeout=float(llm_settings.request_timeout),
        )

    # Fall back to OpenAI
    if llm_settings.openai_api_key:
        return OpenAIClient(
            api_key=llm_settings.openai_api_key,
            default_model=llm_settings.openai_default_model,
            timeout=float(llm_settings.request_timeout),
        )

    raise ValueError(
        "No LLM API key configured. Set ANTHROPIC_API_KEY or OPENAI_API_KEY."
    )


def create_orchestrator(settings: Settings):
    """Create the workflow executor with all dependencies."""
    # Create LLM client
    llm_client = get_llm_client(settings)

    # Create collaboration infrastructure
    channel = CollaborationChannel()
    review_protocol = ReviewProtocol(channel)

    # Create agent registry
    registry = AgentRegistry(
        llm_client=llm_client,
        collaboration_channel=channel,
    )

    # Register agents with channel
    for agent in registry.get_all():
        channel.register_agent(agent)

    # Create executor
    executor = WorkflowExecutor(
        agent_registry=registry,
        router=TaskRouter(),
        collaboration_channel=channel,
        review_protocol=review_protocol,
    )

    return executor, registry


@click.group()
@click.option("--env-file", type=click.Path(exists=True), help="Path to .env file")
@click.pass_context
def cli(ctx, env_file):
    """Agent Orchestrator - Multi-agent LLM coordination system."""
    ctx.ensure_object(dict)

    # Load environment from file if specified
    if env_file:
        from dotenv import load_dotenv
        load_dotenv(env_file)

    # Load settings
    ctx.obj["settings"] = Settings.load()


@cli.command()
@click.argument("workflow_name")
@click.option(
    "--context", "-c", type=str, help="JSON context for workflow (or @file.json)"
)
@click.option("--workspace", "-w", type=str, help="Workspace path to operate on")
@click.pass_context
def run(ctx, workflow_name: str, context: str | None, workspace: str | None):
    """Run a predefined workflow.

    Available workflows: implement_feature, bug_fix, code_review
    """
    settings = ctx.obj["settings"]

    if workspace:
        settings.workspace_path = workspace

    # Get workflow
    workflow = get_workflow(workflow_name)
    if not workflow:
        available = ", ".join(list_workflows())
        click.echo(f"Unknown workflow: {workflow_name}", err=True)
        click.echo(f"Available workflows: {available}", err=True)
        sys.exit(1)

    # Parse context
    ctx_dict = {}
    if context:
        if context.startswith("@"):
            # Load from file
            with open(context[1:]) as f:
                ctx_dict = json.load(f)
        else:
            ctx_dict = json.loads(context)

    click.echo(f"Running workflow: {workflow.name}")
    click.echo(f"Description: {workflow.description}")
    click.echo("-" * 50)

    async def run_workflow():
        executor, _ = create_orchestrator(settings)
        execution = await executor.execute(workflow, ctx_dict)

        click.echo(f"\nWorkflow completed!")
        click.echo(f"Status: {execution.status.value}")
        click.echo(f"Steps completed: {len(execution.completed_steps)}")

        if execution.error:
            click.echo(f"Error: {execution.error}", err=True)

        # Show results summary
        for step_id, result in execution.results.items():
            click.echo(f"\n{step_id}:")
            click.echo(f"  Status: {result.get('status', 'unknown')}")
            click.echo(f"  Summary: {result.get('summary', 'N/A')}")

        return execution

    execution = asyncio.run(run_workflow())

    if execution.status.value == "failed":
        sys.exit(1)


@cli.command()
@click.argument("description")
@click.option(
    "--type",
    "-t",
    "task_type",
    default="implement",
    help="Task type (implement, fix, test, design, deploy)",
)
@click.option("--agent", "-a", type=str, help="Force specific agent (architect, coder, qa, devops)")
@click.option("--output", "-o", type=click.Path(), help="Output file for artifacts")
@click.pass_context
def task(ctx, description: str, task_type: str, agent: str | None, output: str | None):
    """Execute a single task.

    Example: agent-orchestrator task "Add a logout button to the header"
    """
    settings = ctx.obj["settings"]

    click.echo(f"Task: {description[:100]}...")
    click.echo(f"Type: {task_type}")

    async def run_task():
        executor, registry = create_orchestrator(settings)

        # Override agent if specified
        context = {}
        if agent:
            try:
                role = AgentRole(agent.lower())
                context["force_agent"] = role.value
                click.echo(f"Agent: {role.value}")
            except ValueError:
                click.echo(f"Unknown agent: {agent}", err=True)
                click.echo("Available: architect, coder, qa, devops")
                sys.exit(1)

        result = await executor.execute_single_task(
            task_description=description,
            task_type=task_type,
            context=context,
        )

        click.echo(f"\nTask completed!")
        click.echo(f"Status: {result.status.value}")
        click.echo(f"Summary: {result.summary}")

        if result.artifacts:
            click.echo(f"\nArtifacts ({len(result.artifacts)}):")
            for artifact in result.artifacts:
                click.echo(f"  - {artifact.name} ({artifact.type})")

                if output:
                    # Save artifacts to output directory
                    out_path = Path(output)
                    out_path.mkdir(parents=True, exist_ok=True)
                    artifact_path = out_path / artifact.name
                    artifact_path.write_text(artifact.content)
                    click.echo(f"    Saved to: {artifact_path}")

        if result.error_message:
            click.echo(f"\nError: {result.error_message}", err=True)

        return result

    result = asyncio.run(run_task())

    if result.status.value == "failed":
        sys.exit(1)


@cli.command("list-workflows")
def list_workflows_cmd():
    """List available workflows."""
    workflows = list_workflows()
    click.echo("Available workflows:")
    for name in workflows:
        workflow = get_workflow(name)
        if workflow:
            click.echo(f"  {name}: {workflow.description}")


@cli.command("list-agents")
@click.option("--all", "-a", "show_all", is_flag=True, help="Show all agents including MedSpa-specific")
def list_agents(show_all):
    """List available agents and their capabilities."""
    # Core development agents
    agents = [
        ("architect", "System design, planning, code review"),
        ("coder", "Implementation, debugging, refactoring"),
        ("qa", "Testing, bug detection, quality assurance"),
        ("devops", "Deployment, CI/CD, infrastructure"),
    ]

    # MedSpa-specific agents
    medspa_agents = [
        ("compliance", "Medical liability, disclaimers, HIPAA, audit trails"),
        ("support", "Customer service, dispute resolution, refunds"),
        ("business", "SLA tracking, staff notifications, onboarding"),
    ]

    click.echo("Development agents:")
    for name, desc in agents:
        click.echo(f"  {name}: {desc}")

    if show_all:
        click.echo("\nMedSpa-specific agents:")
        for name, desc in medspa_agents:
            click.echo(f"  {name}: {desc}")
    else:
        click.echo("\nUse --all to show MedSpa-specific agents")


@cli.command()
@click.argument("workflow_name")
@click.option("--workspace", "-w", type=str, help="Workspace path to validate against")
@click.option("--output", "-o", type=click.Path(), help="Output file for validation report")
@click.pass_context
def validate(ctx, workflow_name: str, workspace: str | None, output: str | None):
    """Validate implementation against a workflow's requirements.

    Checks if all components specified in the workflow have been implemented.

    Example: agent-orchestrator validate liability_guardrails -w ../medspa-ai-platform
    """
    settings = ctx.obj["settings"]

    if workspace:
        settings.workspace_path = workspace

    # Get workflow
    workflow = get_workflow(workflow_name)
    if not workflow:
        available = ", ".join(list_workflows())
        click.echo(f"Unknown workflow: {workflow_name}", err=True)
        click.echo(f"Available workflows: {available}", err=True)
        sys.exit(1)

    click.echo(f"Validating: {workflow.name}")
    click.echo(f"Workspace: {settings.workspace_path}")
    click.echo("-" * 50)

    async def run_validation():
        executor, registry = create_orchestrator(settings)

        # Create validation context
        validation_context = {
            "mode": "validate",
            "workspace_path": settings.workspace_path,
            "workflow_name": workflow_name,
            "check_files": True,
            "check_tests": True,
            "check_migrations": True,
        }

        # Use QA agent to validate
        qa_agent = registry.get(AgentRole.QA)

        validation_prompt = f"""Validate the implementation of the '{workflow.name}' workflow.

Workflow description: {workflow.description}

Steps to validate:
"""
        for step in workflow.steps:
            validation_prompt += f"\n- {step.name}: {step.description[:200]}..."

        validation_prompt += f"""

Workspace path: {settings.workspace_path}

For each step, check if the required files exist and are properly implemented.
Report what is complete, what is missing, and what needs improvement.
"""

        from ..core.task import Task
        task = Task(
            id="validation-" + workflow_name,
            title=f"Validate {workflow.name} implementation",
            description=validation_prompt,
            type="review",
            context=validation_context,
        )

        result = await qa_agent.process_task(task)
        return result

    result = asyncio.run(run_validation())

    click.echo(f"\nValidation completed!")
    click.echo(f"Status: {result.status.value}")
    click.echo(f"\n{result.summary}")

    if output:
        out_path = Path(output)
        out_path.write_text(result.summary)
        click.echo(f"\nReport saved to: {out_path}")

    if result.status.value == "failed":
        sys.exit(1)


@cli.command()
@click.pass_context
def check(ctx):
    """Check configuration and connectivity."""
    settings = ctx.obj["settings"]
    llm_settings = settings.llm

    click.echo("Configuration check:")
    click.echo("-" * 30)

    # Check API keys
    if llm_settings.anthropic_api_key:
        click.echo("Anthropic API key: [SET]")
    else:
        click.echo("Anthropic API key: [NOT SET]")

    if llm_settings.openai_api_key:
        click.echo("OpenAI API key: [SET]")
    else:
        click.echo("OpenAI API key: [NOT SET]")

    # Check workspace
    workspace = Path(settings.workspace_path)
    if workspace.exists():
        click.echo(f"Workspace path: {workspace.absolute()} [EXISTS]")
    else:
        click.echo(f"Workspace path: {workspace.absolute()} [NOT FOUND]")

    # Check storage
    click.echo(f"Storage backend: {settings.storage.storage_backend}")

    # Try to create LLM client
    try:
        client = get_llm_client(settings)
        click.echo(f"LLM provider: {client.provider_name} [OK]")
    except ValueError as e:
        click.echo(f"LLM provider: {e}", err=True)
        sys.exit(1)

    click.echo("\nConfiguration OK!")


@cli.command("medspa")
@click.argument("action", type=click.Choice(["validate", "status", "next"]))
@click.pass_context
def medspa(ctx, action: str):
    """MedSpa-specific development commands.

    Actions:
        validate  - Validate all MedSpa workflow implementations
        status    - Show implementation status summary
        next      - Suggest next development tasks
    """
    import subprocess

    settings = ctx.obj["settings"]
    workspace = Path(settings.workspace_path)

    if action == "validate":
        script_path = Path(__file__).parent.parent.parent.parent
        script = script_path / "scripts" / "validate_medspa.py"
        if script.exists():
            result = subprocess.run(
                ["python", str(script), str(workspace)],
                cwd=str(script_path),
            )
            sys.exit(result.returncode)
        else:
            click.echo("Validation script not found", err=True)
            sys.exit(1)

    elif action == "status":
        click.echo("MedSpa Implementation Status")
        click.echo("=" * 40)

        workflows = [
            "liability_guardrails",
            "financial_safeguards",
            "staff_notifications",
            "onboarding_10dlc",
            "admin_dashboard",
        ]

        for wf_name in workflows:
            workflow = get_workflow(wf_name)
            if workflow:
                desc = workflow.description[:80].replace('\n', ' ')
                click.echo(f"\n{wf_name}:")
                click.echo(f"  Steps: {len(workflow.steps)}")
                click.echo(f"  Description: {desc}...")

    elif action == "next":
        click.echo("Suggested Next Tasks:")
        click.echo("-" * 40)
        suggestions = [
            "1. Run tests: go test ./...",
            "2. Check for missing test coverage",
            "3. Run linter: golangci-lint run",
            "4. Update API documentation",
            "5. Add integration tests for new endpoints",
        ]
        for s in suggestions:
            click.echo(f"  {s}")


def main():
    """Main entry point."""
    cli(obj={})


if __name__ == "__main__":
    main()
