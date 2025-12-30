# AI Agent Orchestrator

A multi-agent LLM orchestration system that coordinates Claude and OpenAI GPT models as a collaborative development team.

## Features

- **Multiple Agent Types**: Architect, Coder, QA, and DevOps agents with specialized capabilities
- **Peer Collaboration**: Agents can review each other's work, debate approaches, and reach consensus
- **Workflow Engine**: Execute multi-step workflows with automatic task routing
- **Multiple LLM Providers**: Support for Anthropic Claude and OpenAI GPT models
- **CLI Interface**: Easy-to-use command line interface for running tasks and workflows

## Installation

```bash
# Clone the repository
cd ai-agent-orchestrator

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -e .
```

## Configuration

Copy `.env.example` to `.env` and configure your API keys:

```bash
cp .env.example .env
```

Required environment variables:
- `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` - At least one LLM provider key

Optional:
- `WORKSPACE_PATH` - Path to the codebase to work on
- `LOG_LEVEL` - Logging level (DEBUG, INFO, WARN, ERROR)

## Usage

### Run a Single Task

```bash
# Execute a task (auto-routes to appropriate agent)
agent-orchestrator task "Add a logout button to the header component"

# Specify task type
agent-orchestrator task -t fix "Fix the null pointer exception in user service"

# Force a specific agent
agent-orchestrator task -a architect "Design a caching layer for the API"

# Save output artifacts
agent-orchestrator task -o ./output "Write unit tests for the auth module"
```

### Run Workflows

```bash
# List available workflows
agent-orchestrator list-workflows

# Run a workflow
agent-orchestrator run implement_feature -c '{"feature": "user authentication"}'

# Run with context from file
agent-orchestrator run bug_fix -c @context.json
```

### Available Workflows

- `implement_feature`: End-to-end feature implementation (design → implement → test → deploy config)
- `bug_fix`: Bug fix with analysis and regression testing
- `code_review`: Comprehensive code review by all agents

### Check Configuration

```bash
agent-orchestrator check
```

## Agent Roles

| Agent | Responsibilities |
|-------|------------------|
| **Architect** | System design, planning, architectural code review |
| **Coder** | Implementation, debugging, refactoring |
| **QA** | Testing, bug detection, security analysis |
| **DevOps** | Deployment, CI/CD, infrastructure |

## Programmatic Usage

```python
import asyncio
from agent_orchestrator.agents import AgentRegistry
from agent_orchestrator.collaboration import CollaborationChannel
from agent_orchestrator.llm.providers import AnthropicClient
from agent_orchestrator.orchestration import WorkflowExecutor, get_workflow

async def main():
    # Create LLM client
    llm_client = AnthropicClient(api_key="your-api-key")

    # Create collaboration infrastructure
    channel = CollaborationChannel()

    # Create agent registry
    registry = AgentRegistry(llm_client=llm_client, collaboration_channel=channel)

    # Register agents
    for agent in registry.get_all():
        channel.register_agent(agent)

    # Create executor
    executor = WorkflowExecutor(agent_registry=registry, collaboration_channel=channel)

    # Run a single task
    result = await executor.execute_single_task(
        task_description="Implement user authentication",
        task_type="implement"
    )

    print(f"Status: {result.status}")
    for artifact in result.artifacts:
        print(f"Generated: {artifact.name}")

asyncio.run(main())
```

## Project Structure

```
ai-agent-orchestrator/
├── src/agent_orchestrator/
│   ├── core/           # Base abstractions (Agent, Task, Message)
│   ├── llm/            # LLM client abstraction + providers
│   ├── agents/         # Agent implementations
│   ├── collaboration/  # Peer review, debate, consensus
│   ├── orchestration/  # Workflow execution, routing, state
│   ├── config/         # Pydantic settings
│   └── cli/            # CLI interface
└── tests/
```

## Development

```bash
# Install dev dependencies
pip install -e ".[dev]"

# Run tests
pytest

# Type checking
mypy src

# Linting
ruff check src
```

## License

MIT
