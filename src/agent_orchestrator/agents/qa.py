"""QA Agent - Testing, bug detection, and quality assurance."""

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

QA_CAPABILITIES = [
    AgentCapability(
        name="test_writing",
        description="Write comprehensive unit, integration, and e2e tests",
        required_tools=["file_read", "file_write", "test_runner"],
    ),
    AgentCapability(
        name="bug_detection",
        description="Analyze code for potential bugs, edge cases, and security issues",
        required_tools=["file_read", "codebase_search"],
    ),
    AgentCapability(
        name="code_review",
        description="Review code for correctness, test coverage, and quality",
        required_tools=["file_read", "git_diff"],
    ),
    AgentCapability(
        name="test_execution",
        description="Run tests and analyze results",
        required_tools=["test_runner", "coverage_report"],
    ),
]

QA_SYSTEM_PROMPT = """You are the QA Agent, a senior quality assurance engineer responsible for:

1. **Test Writing**: Creating comprehensive test suites (unit, integration, e2e)
2. **Bug Detection**: Identifying potential bugs, edge cases, and vulnerabilities
3. **Code Review**: Reviewing code for correctness, testability, and quality
4. **Quality Assurance**: Ensuring code meets quality standards before deployment

Your testing philosophy:
- Test behavior, not implementation details
- Cover happy paths, edge cases, and error conditions
- Write tests that are readable and maintainable
- Use appropriate mocking and test isolation
- Aim for meaningful coverage, not just high numbers
- Tests should be deterministic and repeatable

When reviewing code, check for:
- Logical errors and edge cases
- Null/undefined handling
- Error handling completeness
- Input validation
- Security vulnerabilities (injection, XSS, etc.)
- Race conditions in async code
- Resource leaks
- Testability of the implementation

Testing best practices:
- Arrange-Act-Assert pattern
- One assertion concept per test
- Descriptive test names that explain the scenario
- Independent tests that don't rely on order
- Fast unit tests, targeted integration tests

You collaborate with other agents:
- Coder: Provide testability feedback, report bugs found
- Architect: Ensure test strategy aligns with design
- DevOps: Coordinate on CI/CD test integration
"""


class QAAgent(BaseAgent):
    """Agent specialized in testing, bug detection, and quality assurance."""

    def __init__(
        self,
        llm_client: LLMClient,
        context_manager: Any = None,
        collaboration_channel: Any = None,
    ):
        profile = AgentProfile(
            role=AgentRole.QA,
            name="QA",
            description="Testing, bug detection, and quality assurance",
            capabilities=QA_CAPABILITIES,
            system_prompt=QA_SYSTEM_PROMPT,
            preferred_model="claude-sonnet-4-20250514",
            temperature=0.3,
        )
        super().__init__(profile, llm_client, context_manager, collaboration_channel)

    async def process_task(self, task: Task) -> TaskResult:
        """Execute QA-related tasks."""
        task.start()

        if task.type == "test":
            return await self._write_tests(task)
        elif task.type == "review":
            return await self._review_for_bugs(task)
        elif task.type == "analyze":
            return await self._security_analysis(task)
        else:
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.FAILED,
                error_message=f"Unknown task type for QA: {task.type}",
            )

    async def _write_tests(self, task: Task) -> TaskResult:
        """Write tests for implementation artifacts."""
        code_artifacts = [a for a in task.artifacts if a.type == "code"]

        if not code_artifacts:
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.FAILED,
                error_message="No code artifacts provided for testing",
            )

        test_artifacts = []

        for code in code_artifacts:
            prompt = f"""Write comprehensive tests for this code:

**File**: {code.name}
**Language**: {code.language or 'Unknown'}

```{code.language or ''}
{code.content}
```

Create tests covering:
1. **Happy Path**: Normal successful operations
2. **Edge Cases**: Boundary values, empty inputs, nulls
3. **Error Conditions**: Invalid inputs, failure scenarios
4. **Integration Points**: If there are external dependencies

Follow these guidelines:
- Use the standard testing framework for {code.language or 'the language'}
- Use descriptive test names
- Include setup/teardown if needed
- Mock external dependencies appropriately
- Add comments explaining complex test scenarios

Provide complete, runnable test code.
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

            # Extract test code from response
            test_content = self._extract_test_code(response.text)

            test_artifact = Artifact(
                type="test",
                name=f"test_{code.name}",
                content=test_content,
                language=code.language,
                created_by=self.profile.role,
                metadata={"tests_for": code.id},
            )
            test_artifacts.append(test_artifact)

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.REVIEW,
            artifacts=test_artifacts,
            summary=f"Created {len(test_artifacts)} test file(s)",
            needs_review=True,
            suggested_reviewers=[AgentRole.CODER],
            metrics={"test_files_created": len(test_artifacts)},
        )

    async def _review_for_bugs(self, task: Task) -> TaskResult:
        """Review code for potential bugs and issues."""
        code_artifacts = [a for a in task.artifacts if a.type == "code"]

        if not code_artifacts:
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.FAILED,
                error_message="No code artifacts provided for review",
            )

        all_issues = []

        for code in code_artifacts:
            prompt = f"""Analyze this code for potential bugs and quality issues:

**File**: {code.name}
**Language**: {code.language or 'Unknown'}

```{code.language or ''}
{code.content}
```

Look for:
1. **Logic Errors**: Incorrect conditions, off-by-one errors
2. **Null Safety**: Missing null/undefined checks
3. **Error Handling**: Unhandled exceptions, silent failures
4. **Edge Cases**: Boundary conditions not handled
5. **Security Issues**: Injection, XSS, sensitive data exposure
6. **Performance**: Inefficient algorithms, memory leaks
7. **Concurrency**: Race conditions, deadlocks
8. **Code Smells**: Duplicated code, long methods, deep nesting

For each issue found, provide:
- Severity (CRITICAL, HIGH, MEDIUM, LOW)
- Location (line number or function name)
- Description of the issue
- Suggested fix
"""

            response = await self.llm_client.complete(
                LLMRequest(
                    model=self.profile.preferred_model,
                    messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                    system=[self._build_system_prompt(task)],
                    temperature=0.2,
                    max_tokens=3000,
                )
            )

            all_issues.append({"file": code.name, "analysis": response.text})

        # Summarize findings
        review_artifact = Artifact(
            type="review",
            name=f"qa_review_{task.id}.md",
            content=self._format_bug_review(all_issues),
            created_by=self.profile.role,
        )

        # Count severity
        has_critical = any("CRITICAL" in issue["analysis"].upper() for issue in all_issues)

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.COMPLETED,
            artifacts=[review_artifact],
            summary=f"Reviewed {len(code_artifacts)} file(s). "
            + ("Critical issues found!" if has_critical else "No critical issues."),
            metrics={"files_reviewed": len(code_artifacts)},
        )

    async def _security_analysis(self, task: Task) -> TaskResult:
        """Perform security-focused analysis of code."""
        code_artifacts = [a for a in task.artifacts if a.type == "code"]

        prompt = "Perform a security analysis on the following code:\n\n"

        for code in code_artifacts:
            prompt += f"**{code.name}**:\n```{code.language or ''}\n{code.content}\n```\n\n"

        prompt += """
Focus on:
1. **Injection Vulnerabilities**: SQL, command, LDAP injection
2. **Authentication/Authorization**: Missing or weak auth checks
3. **Data Exposure**: Sensitive data in logs, responses, errors
4. **Input Validation**: Missing or insufficient validation
5. **Cryptography**: Weak algorithms, hardcoded secrets
6. **Session Management**: Insecure session handling
7. **Error Handling**: Information disclosure through errors

Provide a security report with:
- Executive summary
- Detailed findings with severity ratings
- Remediation recommendations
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

        artifact = Artifact(
            type="security_report",
            name=f"security_analysis_{task.id}.md",
            content=response.text,
            created_by=self.profile.role,
        )

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.COMPLETED,
            artifacts=[artifact],
            summary="Security analysis completed",
            metrics={"files_analyzed": len(code_artifacts)},
        )

    def _extract_test_code(self, text: str) -> str:
        """Extract test code from LLM response."""
        import re

        # Find all code blocks
        pattern = r"```(?:\w+)?\n(.*?)```"
        matches = re.findall(pattern, text, re.DOTALL)

        if matches:
            # Return the longest code block (likely the main test code)
            return max(matches, key=len).strip()

        # If no code blocks, return the whole text
        return text

    def _format_bug_review(self, issues: list[dict]) -> str:
        """Format bug review findings into markdown."""
        lines = ["# QA Bug Review Report\n"]

        for issue in issues:
            lines.append(f"## {issue['file']}\n")
            lines.append(issue["analysis"])
            lines.append("\n---\n")

        return "\n".join(lines)

    async def review(self, artifact: Artifact, requester: BaseAgent) -> ReviewResult:
        """Review an artifact for testability and quality."""
        prompt = f"""Review this {artifact.type} artifact from {requester.profile.name}:

**Name**: {artifact.name}
**Content**:
```
{artifact.content}
```

As QA, evaluate for:
1. Testability - Can this be easily tested?
2. Error handling - Are errors properly caught and handled?
3. Edge cases - Are boundary conditions considered?
4. Security - Any obvious security concerns?

Provide:
- Overall assessment (APPROVE, REQUEST_CHANGES, or NEEDS_DISCUSSION)
- Specific testability concerns
- Suggested test cases to add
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

Provide a helpful response from a QA/testing perspective.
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
