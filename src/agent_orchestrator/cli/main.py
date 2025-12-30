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
def list_agents():
    """List available agents and their capabilities."""
    agents = [
        ("architect", "System design, planning, code review"),
        ("coder", "Implementation, debugging, refactoring"),
        ("qa", "Testing, bug detection, quality assurance"),
        ("devops", "Deployment, CI/CD, infrastructure"),
    ]

    click.echo("Available agents:")
    for name, desc in agents:
        click.echo(f"  {name}: {desc}")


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


def main():
    """Main entry point."""
    cli(obj={})


if __name__ == "__main__":
    main()
