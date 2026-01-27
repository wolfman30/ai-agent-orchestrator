"""Workflow for implementing liability protection and guard rails."""

from ....core.agent import AgentRole
from ....core.task import Workflow, WorkflowStep

LIABILITY_GUARDRAILS_WORKFLOW = Workflow(
    name="liability_guardrails",
    description="""Implement comprehensive medical liability protection including:
    - SMS disclaimer injection
    - Enhanced PHI detection
    - Mandatory supervisor mode
    - Compliance audit trail
    - Refusal logging for legal defense""",
    steps=[
        # Step 1: Compliance designs the overall liability framework
        WorkflowStep(
            id="design_liability_framework",
            name="Design Liability Framework",
            agent_role=AgentRole.COMPLIANCE,
            task_type="design",
            description="""Design comprehensive liability protection framework:
            1. SMS disclaimer strategy (where, when, what text)
            2. Enhanced PHI detection patterns
            3. Mandatory supervisor mode enforcement
            4. Audit trail schema for legal defense
            5. Refusal logging requirements

            Context: medspa-ai-platform Go codebase with:
            - internal/conversation/llm_service.go (current PHI detection)
            - internal/conversation/supervisor.go (optional supervisor)
            - internal/messaging/ (SMS sending)
            """,
            requires_review=True,
            reviewers=[AgentRole.ARCHITECT, AgentRole.QA],
            on_success="design_audit_trail",
            on_failure="design_liability_framework_revision",
        ),
        WorkflowStep(
            id="design_liability_framework_revision",
            name="Revise Liability Framework Design",
            agent_role=AgentRole.COMPLIANCE,
            task_type="design",
            description="Revise liability framework based on review feedback",
            on_success="design_audit_trail",
        ),

        # Step 2: Design audit trail system
        WorkflowStep(
            id="design_audit_trail",
            name="Design Audit Trail System",
            agent_role=AgentRole.COMPLIANCE,
            task_type="audit",
            description="""Design immutable audit trail for compliance:
            - Event types (refusal, disclaimer, PHI detected, supervisor review)
            - Database schema (append-only, partitioned)
            - Retention policy (7 years for HIPAA)
            - Query API for legal discovery
            """,
            requires_review=True,
            reviewers=[AgentRole.ARCHITECT, AgentRole.DEVOPS],
            on_success="implement_disclaimer_service",
        ),

        # Step 3: Implement disclaimer service
        WorkflowStep(
            id="implement_disclaimer_service",
            name="Implement SMS Disclaimer Service",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement disclaimer injection for SMS messages:

            Create: internal/conversation/disclaimer.go
            - DisclaimerService with configurable templates
            - Short/Medium/Full disclaimer options
            - Integration with SMS sender
            - Configuration via clinic config

            Update: internal/conversation/llm_service.go
            - Call disclaimer service before sending SMS
            - Log disclaimer addition to audit trail

            Templates:
            - Short: "Auto-assistant. Not medical advice."
            - Medium: "Automated assistant. For medical advice, consult your provider."
            - Full: "This is an automated scheduling assistant..."
            """,
            requires_review=True,
            reviewers=[AgentRole.COMPLIANCE, AgentRole.QA],
            on_success="implement_audit_trail",
            on_failure="implement_disclaimer_revision",
        ),
        WorkflowStep(
            id="implement_disclaimer_revision",
            name="Revise Disclaimer Implementation",
            agent_role=AgentRole.CODER,
            task_type="fix",
            description="Address review feedback on disclaimer implementation",
            on_success="implement_audit_trail",
        ),

        # Step 4: Implement audit trail
        WorkflowStep(
            id="implement_audit_trail",
            name="Implement Compliance Audit Trail",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement compliance audit logging:

            Create: internal/compliance/audit.go
            - AuditService with event recording
            - Event types enum
            - Immutable write to PostgreSQL

            Create: migrations/NNNN_create_compliance_audit.sql
            - compliance_audit_events table
            - Indexes for efficient querying
            - Partition by month

            Create: internal/compliance/repository.go
            - Write audit events
            - Query by conversation, org, date range

            Integration points:
            - PHI detection in llm_service.go
            - Supervisor review in supervisor.go
            - Disclaimer injection
            """,
            requires_review=True,
            reviewers=[AgentRole.COMPLIANCE, AgentRole.DEVOPS],
            on_success="implement_mandatory_supervisor",
        ),

        # Step 5: Make supervisor mandatory
        WorkflowStep(
            id="implement_mandatory_supervisor",
            name="Enforce Mandatory Supervisor Mode",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Make supervisor mode mandatory in production:

            Update: internal/conversation/supervisor.go
            - Add ProductionEnforced config flag
            - Panic on startup if disabled in production
            - Default to "edit" mode (safest)

            Update: internal/config/config.go
            - Add SUPERVISOR_MODE_REQUIRED env var
            - Validate at startup

            Update: internal/conversation/llm_service.go
            - Always call supervisor before sending response
            - Log all supervisor interventions to audit trail

            Add validation:
            - Config validation at startup
            - Runtime check before each response
            """,
            requires_review=True,
            reviewers=[AgentRole.COMPLIANCE, AgentRole.QA],
            on_success="write_tests",
        ),

        # Step 6: Write comprehensive tests
        WorkflowStep(
            id="write_tests",
            name="Write Compliance Tests",
            agent_role=AgentRole.QA,
            task_type="test",
            description="""Write tests for liability protection:

            Test cases:
            1. Disclaimer injection
               - Disclaimer appears in all patient SMS
               - Correct template based on config
               - No disclaimer for staff notifications

            2. PHI detection
               - All known medical terms detected
               - Edge cases (misspellings, abbreviations)
               - False positive rate acceptable

            3. Supervisor enforcement
               - Cannot disable in production
               - All responses pass through supervisor
               - Interventions logged to audit

            4. Audit trail
               - All events written
               - Immutability verified
               - Query performance acceptable

            5. Adversarial scenarios
               - User tries to trick AI into medical advice
               - User asks ambiguous medical questions
               - User references PHI indirectly
            """,
            requires_review=True,
            reviewers=[AgentRole.COMPLIANCE],
            on_success="deploy_config",
        ),

        # Step 7: Create deployment configuration
        WorkflowStep(
            id="deploy_config",
            name="Create Deployment Configuration",
            agent_role=AgentRole.DEVOPS,
            task_type="deploy",
            description="""Create deployment configuration for liability features:

            1. Environment variables:
               - SUPERVISOR_MODE_REQUIRED=true
               - DISCLAIMER_LEVEL=medium
               - AUDIT_RETENTION_DAYS=2555 (7 years)

            2. Database migrations:
               - compliance_audit_events table
               - Partitioning setup

            3. Monitoring:
               - Alert on supervisor intervention rate spike
               - Alert on audit write failures
               - Dashboard for compliance metrics

            4. Runbook:
               - How to query audit logs
               - How to export for legal discovery
               - Emergency procedures
            """,
            requires_review=True,
            reviewers=[AgentRole.COMPLIANCE],
            on_success=None,  # End of workflow
        ),
    ],
    initial_step="design_liability_framework",
)
