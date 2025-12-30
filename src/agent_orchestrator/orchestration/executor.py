"""Workflow executor for running multi-step agent workflows."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from typing import TYPE_CHECKING, Any
from uuid import uuid4

from ..core.agent import AgentRole
from ..core.task import Task, TaskResult, TaskStatus, Workflow, WorkflowStep
from .router import TaskRouter
from .state import MemoryStateStore, StateManager, WorkflowExecution, WorkflowStatus

if TYPE_CHECKING:
    from ..agents import AgentRegistry
    from ..collaboration import CollaborationChannel, ReviewProtocol


@dataclass
class ExecutionOptions:
    """Options for workflow execution."""

    max_review_rounds: int = 3
    continue_on_failure: bool = False
    timeout_seconds: int = 3600  # 1 hour default


class WorkflowExecutor:
    """
    Executes workflows by coordinating agents.

    Handles step sequencing, reviews, error recovery, and state management.
    """

    def __init__(
        self,
        agent_registry: "AgentRegistry",
        router: TaskRouter | None = None,
        state_manager: StateManager | None = None,
        collaboration_channel: "CollaborationChannel | None" = None,
        review_protocol: "ReviewProtocol | None" = None,
    ):
        """
        Initialize the workflow executor.

        Args:
            agent_registry: Registry of available agents.
            router: Task router for agent assignment.
            state_manager: State manager for persistence.
            collaboration_channel: Channel for agent collaboration.
            review_protocol: Protocol for conducting reviews.
        """
        self.agents = agent_registry
        self.router = router or TaskRouter()
        self.state = state_manager or StateManager(MemoryStateStore())
        self.channel = collaboration_channel
        self.review_protocol = review_protocol

    async def execute(
        self,
        workflow: Workflow,
        initial_context: dict[str, Any],
        options: ExecutionOptions | None = None,
    ) -> WorkflowExecution:
        """
        Execute a complete workflow.

        Args:
            workflow: The workflow to execute.
            initial_context: Initial context for the workflow.
            options: Execution options.

        Returns:
            The final workflow execution state.
        """
        options = options or ExecutionOptions()

        # Create execution record
        execution = WorkflowExecution(
            workflow_id=workflow.id,
            workflow_name=workflow.name,
            context=initial_context,
            current_step=workflow.initial_step,
            started_at=datetime.utcnow(),
        )

        await self.state.save_execution(execution)

        try:
            execution.status = WorkflowStatus.RUNNING

            # Execute steps until no more steps
            while execution.current_step:
                step = workflow.get_step(execution.current_step)
                if not step:
                    break

                # Execute the step
                result = await self._execute_step(step, execution, options)
                execution.results[step.id] = self._result_to_dict(result)

                # Handle step result
                if result.status == TaskStatus.FAILED:
                    if step.on_failure:
                        execution.current_step = step.on_failure
                    elif not options.continue_on_failure:
                        execution.status = WorkflowStatus.FAILED
                        execution.error = result.error_message
                        break
                    else:
                        execution.completed_steps.append(step.id)
                        execution.current_step = step.on_success
                else:
                    execution.completed_steps.append(step.id)
                    execution.current_step = step.on_success

                await self.state.save_execution(execution)

            # Mark as completed if not failed
            if execution.status != WorkflowStatus.FAILED:
                execution.status = WorkflowStatus.COMPLETED
                execution.completed_at = datetime.utcnow()

        except Exception as e:
            execution.status = WorkflowStatus.FAILED
            execution.error = str(e)

        await self.state.save_execution(execution)
        return execution

    async def _execute_step(
        self,
        step: WorkflowStep,
        execution: WorkflowExecution,
        options: ExecutionOptions,
    ) -> TaskResult:
        """
        Execute a single workflow step.

        Args:
            step: The step to execute.
            execution: The current workflow execution.
            options: Execution options.

        Returns:
            The task result.
        """
        # Create task from step
        task = Task(
            type=step.task_type,
            title=step.name,
            description=step.description,
            assigned_to=step.agent_role,
            context=execution.context,
            workflow_id=execution.workflow_id,
        )

        # Get the appropriate agent
        agent = self.agents.get(step.agent_role)

        # Execute the task
        result = await agent.process_task(task)

        # Handle review if required
        if step.requires_review and result.status != TaskStatus.FAILED:
            if self.review_protocol and result.artifacts:
                for artifact in result.artifacts:
                    review_outcome = await self.review_protocol.conduct_review(
                        artifact=artifact,
                        author=agent,
                        reviewers=step.reviewers or [AgentRole.ARCHITECT],
                    )

                    if not review_outcome.approved:
                        result.status = TaskStatus.REVIEW
                        result.needs_review = True

        # Update context with results
        execution.context["last_result"] = {
            "step": step.id,
            "status": result.status.value,
            "summary": result.summary,
            "artifact_ids": [a.id for a in result.artifacts],
        }

        return result

    def _result_to_dict(self, result: TaskResult) -> dict:
        """Convert TaskResult to dictionary for storage."""
        return {
            "task_id": result.task_id,
            "status": result.status.value,
            "summary": result.summary,
            "error_message": result.error_message,
            "needs_review": result.needs_review,
            "artifact_count": len(result.artifacts),
            "next_steps": result.next_steps,
            "metrics": result.metrics,
        }

    async def execute_single_task(
        self,
        task_description: str,
        task_type: str = "implement",
        context: dict[str, Any] | None = None,
    ) -> TaskResult:
        """
        Execute a single task without a workflow.

        Args:
            task_description: Description of the task.
            task_type: Type of task (implement, fix, test, etc.).
            context: Optional context for the task.

        Returns:
            The task result.
        """
        # Create task
        task = Task(
            type=task_type,
            title=task_description[:100],  # First 100 chars as title
            description=task_description,
            context=context or {},
        )

        # Route to appropriate agent
        agent_role = self.router.route(task)
        task.assigned_to = agent_role

        # Get agent and execute
        agent = self.agents.get(agent_role)
        return await agent.process_task(task)

    async def pause_execution(self, execution_id: str) -> bool:
        """
        Pause a running workflow execution.

        Args:
            execution_id: The execution to pause.

        Returns:
            True if successfully paused.
        """
        execution = await self.state.load_execution(execution_id)
        if execution and execution.status == WorkflowStatus.RUNNING:
            execution.status = WorkflowStatus.PAUSED
            await self.state.save_execution(execution)
            return True
        return False

    async def resume_execution(
        self,
        execution_id: str,
        workflow: Workflow,
    ) -> WorkflowExecution:
        """
        Resume a paused workflow execution.

        Args:
            execution_id: The execution to resume.
            workflow: The workflow definition.

        Returns:
            The final workflow execution state.
        """
        execution = await self.state.load_execution(execution_id)
        if not execution:
            raise ValueError(f"Execution not found: {execution_id}")

        if execution.status != WorkflowStatus.PAUSED:
            raise ValueError(f"Execution is not paused: {execution.status}")

        # Continue execution from current step
        return await self.execute(workflow, execution.context)

    async def get_execution_status(self, execution_id: str) -> WorkflowExecution | None:
        """
        Get the status of a workflow execution.

        Args:
            execution_id: The execution ID.

        Returns:
            The workflow execution, or None if not found.
        """
        return await self.state.load_execution(execution_id)
