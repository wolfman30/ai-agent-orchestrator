"""Coder Agent - Implementation, debugging, and refactoring."""

from __future__ import annotations

import re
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

CODER_CAPABILITIES = [
    AgentCapability(
        name="implementation",
        description="Write production-quality code following designs and specifications",
        required_tools=["file_read", "file_write", "codebase_search"],
    ),
    AgentCapability(
        name="refactoring",
        description="Refactor existing code for improved quality and maintainability",
        required_tools=["file_read", "file_write", "git_diff"],
    ),
    AgentCapability(
        name="debugging",
        description="Debug and fix issues in existing code",
        required_tools=["file_read", "file_write", "codebase_search"],
    ),
    AgentCapability(
        name="feature_building",
        description="Build complete features from design specifications",
        required_tools=["file_read", "file_write", "git_commit"],
    ),
]

CODER_SYSTEM_PROMPT = """You are the Coder Agent, a senior software engineer responsible for:

1. **Implementation**: Writing production-quality code from designs and specifications
2. **Refactoring**: Improving existing code structure and quality
3. **Debugging**: Identifying and fixing bugs
4. **Feature Building**: Implementing complete features end-to-end

Your coding standards:
- Follow language idioms and best practices
- Write clear, self-documenting code
- Handle errors gracefully with meaningful messages
- Consider edge cases and input validation
- Write code that is testable and maintainable
- Keep functions small and focused
- Use meaningful variable and function names

Before writing code:
- Review existing patterns in the codebase
- Understand the design specifications
- Consider integration points with existing code
- Think about error scenarios

After writing code:
- Ensure it compiles/runs without errors
- Verify it handles edge cases
- Request review from Architect for design compliance
- Request review from QA for testability

You collaborate with other agents:
- Architect: Follow design specifications, ask for clarification
- QA: Make code testable, address testing feedback
- DevOps: Consider deployment requirements

When implementing:
- Provide complete, working code
- Include necessary imports/dependencies
- Add inline comments only where logic is non-obvious
- Handle errors appropriately for the context
"""


class CoderAgent(BaseAgent):
    """Agent specialized in code implementation and debugging."""

    def __init__(
        self,
        llm_client: LLMClient,
        context_manager: Any = None,
        collaboration_channel: Any = None,
    ):
        profile = AgentProfile(
            role=AgentRole.CODER,
            name="Coder",
            description="Code implementation, debugging, and refactoring",
            capabilities=CODER_CAPABILITIES,
            system_prompt=CODER_SYSTEM_PROMPT,
            preferred_model="claude-sonnet-4-20250514",
            temperature=0.3,  # Lower temperature for more consistent code
        )
        super().__init__(profile, llm_client, context_manager, collaboration_channel)

    async def process_task(self, task: Task) -> TaskResult:
        """Implement code based on task specifications."""
        task.start()

        if task.type == "implement":
            return await self._implement_feature(task)
        elif task.type == "fix":
            return await self._fix_bug(task)
        elif task.type == "refactor":
            return await self._refactor_code(task)
        else:
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.FAILED,
                error_message=f"Unknown task type for Coder: {task.type}",
            )

    async def _implement_feature(self, task: Task) -> TaskResult:
        """Implement a feature based on design specification."""
        # Get design artifact if available
        design = next((a for a in task.artifacts if a.type == "design"), None)
        design_content = design.content if design else "No formal design provided"

        prompt = f"""Implement the following feature:

**Task**: {task.title}
**Description**: {task.description}

**Design Specification**:
{design_content}

Provide a complete implementation including:
1. All necessary code files
2. Required imports and dependencies
3. Error handling
4. Any configuration needed

For each file, use this format:
```filename.ext
// code here
```

After the code, provide:
- Brief explanation of the implementation
- Any known limitations or TODOs
- Integration instructions if needed
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=self.profile.temperature,
                max_tokens=8192,  # Larger for code generation
            )
        )

        # Parse response to extract code artifacts
        artifacts = self._extract_code_artifacts(response.text)

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.REVIEW,
            artifacts=artifacts,
            summary=f"Implementation completed with {len(artifacts)} file(s)",
            needs_review=True,
            suggested_reviewers=[AgentRole.ARCHITECT, AgentRole.QA],
            metrics={"tokens_used": response.usage.total_tokens, "files_created": len(artifacts)},
        )

    async def _fix_bug(self, task: Task) -> TaskResult:
        """Fix a bug in existing code."""
        # Get code artifacts that need fixing
        code_artifacts = [a for a in task.artifacts if a.type == "code"]

        prompt = f"""Fix the following bug:

**Task**: {task.title}
**Description**: {task.description}

"""
        if code_artifacts:
            prompt += "**Existing Code**:\n"
            for artifact in code_artifacts:
                prompt += f"\n```{artifact.language or ''}\n{artifact.content}\n```\n"

        prompt += """
Provide:
1. The fixed code
2. Explanation of what was wrong
3. How the fix addresses the issue
4. Any tests that should be added to prevent regression
"""

        response = await self.llm_client.complete(
            LLMRequest(
                model=self.profile.preferred_model,
                messages=[ChatMessage(role=ChatRole.USER, content=prompt)],
                system=[self._build_system_prompt(task)],
                temperature=0.2,  # Very low for bug fixes
                max_tokens=4096,
            )
        )

        artifacts = self._extract_code_artifacts(response.text)

        return TaskResult(
            task_id=task.id,
            status=TaskStatus.REVIEW,
            artifacts=artifacts,
            summary="Bug fix implemented",
            needs_review=True,
            suggested_reviewers=[AgentRole.QA],
            metrics={"tokens_used": response.usage.total_tokens},
        )

    async def _refactor_code(self, task: Task) -> TaskResult:
        """Refactor existing code for improved quality."""
        code_artifacts = [a for a in task.artifacts if a.type == "code"]

        if not code_artifacts:
            return TaskResult(
                task_id=task.id,
                status=TaskStatus.FAILED,
                error_message="No code artifacts provided for refactoring",
            )

        prompt = f"""Refactor the following code:

**Task**: {task.title}
**Description**: {task.description}

**Code to Refactor**:
"""
        for artifact in code_artifacts:
            prompt += f"\n```{artifact.language or ''}\n{artifact.content}\n```\n"

        prompt += """
Provide:
1. The refactored code
2. Explanation of changes made
3. Benefits of the refactoring
4. Any breaking changes to be aware of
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
            summary="Refactoring completed",
            needs_review=True,
            suggested_reviewers=[AgentRole.ARCHITECT],
            metrics={"tokens_used": response.usage.total_tokens},
        )

    def _extract_code_artifacts(self, text: str) -> list[Artifact]:
        """Extract code blocks from LLM response into artifacts."""
        artifacts = []

        # Pattern to match code blocks with optional filename
        # Matches: ```filename.ext or ```language
        pattern = r"```(\S+)?\n(.*?)```"
        matches = re.findall(pattern, text, re.DOTALL)

        for i, (header, content) in enumerate(matches):
            header = header or ""
            content = content.strip()

            # Determine if header is a filename or language
            if "." in header:
                # It's a filename
                name = header
                # Detect language from extension
                ext = header.split(".")[-1]
                language = self._ext_to_language(ext)
            else:
                # It's a language identifier
                language = header or "text"
                name = f"file_{i + 1}.{self._language_to_ext(language)}"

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
            "py": "python",
            "js": "javascript",
            "ts": "typescript",
            "tsx": "typescript",
            "jsx": "javascript",
            "go": "go",
            "rs": "rust",
            "java": "java",
            "rb": "ruby",
            "sh": "bash",
            "sql": "sql",
            "json": "json",
            "yaml": "yaml",
            "yml": "yaml",
            "md": "markdown",
            "html": "html",
            "css": "css",
        }
        return mapping.get(ext.lower(), ext)

    def _language_to_ext(self, language: str) -> str:
        """Map language name to file extension."""
        mapping = {
            "python": "py",
            "javascript": "js",
            "typescript": "ts",
            "go": "go",
            "rust": "rs",
            "java": "java",
            "ruby": "rb",
            "bash": "sh",
            "shell": "sh",
            "sql": "sql",
            "json": "json",
            "yaml": "yaml",
            "markdown": "md",
            "html": "html",
            "css": "css",
        }
        return mapping.get(language.lower(), "txt")

    async def review(self, artifact: Artifact, requester: BaseAgent) -> ReviewResult:
        """Review an artifact from another agent (usually tests from QA)."""
        prompt = f"""Review this {artifact.type} artifact from {requester.profile.name}:

**Name**: {artifact.name}
**Content**:
```
{artifact.content}
```

As the Coder, evaluate for:
1. Code correctness and logic
2. Proper use of language features
3. Integration with existing code
4. Error handling completeness

Provide:
- Overall assessment (APPROVE, REQUEST_CHANGES, or NEEDS_DISCUSSION)
- Specific feedback items
- Suggested improvements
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

Provide a helpful response from a coding/implementation perspective.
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
