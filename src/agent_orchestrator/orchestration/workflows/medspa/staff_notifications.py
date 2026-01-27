"""Workflow for implementing staff notifications and SLA tracking."""

from ....core.agent import AgentRole
from ....core.task import Workflow, WorkflowStep

STAFF_NOTIFICATIONS_WORKFLOW = Workflow(
    name="staff_notifications",
    description="""Implement comprehensive staff notification system including:
    - SLA tracking for 24-hour callback promise
    - Conversation transcript forwarding
    - Lead status tracking and alerts
    - Real-time notifications with acknowledgment
    - Escalation for overdue leads""",
    steps=[
        # Step 1: Business agent designs the notification system
        WorkflowStep(
            id="design_notification_system",
            name="Design Staff Notification System",
            agent_role=AgentRole.BUSINESS,
            task_type="design",
            description="""Design comprehensive staff notification and SLA tracking:

            1. SLA Tracking
               - Track: deposit_paid_at, staff_acknowledged_at, callback_made_at
               - 24-hour SLA from deposit to callback
               - Escalation triggers: 4hr warning, 12hr urgent, 24hr critical

            2. Notification Content
               - Lead info (name, phone, source)
               - Deposit details (amount, payment ID)
               - Scheduling preferences (extracted from conversation)
               - Full conversation transcript
               - One-click acknowledge button/link

            3. Notification Channels
               - SMS (immediate, brief)
               - Email (detailed, with transcript)
               - Future: push notification, dashboard real-time

            4. Lead State Machine
               - new -> paid -> acknowledged -> contacted -> scheduled -> completed
               - Track time in each state
               - Alert on stuck leads

            5. Transcript Forwarding
               - Extract conversation history from Redis
               - Format for readability
               - Include in email notification
               - Link to full view in dashboard

            6. Acknowledgment Flow
               - Staff clicks link in email/SMS
               - System records acknowledgment
               - Stops SLA warning notifications

            Context: medspa-ai-platform Go codebase with:
            - internal/notify/service.go (existing notification service)
            - internal/leads/model.go (lead model)
            - internal/conversation/sms_transcript_store.go (transcript storage)
            """,
            requires_review=True,
            reviewers=[AgentRole.ARCHITECT, AgentRole.SUPPORT],
            on_success="implement_sla_tracking",
            on_failure="design_notification_revision",
        ),
        WorkflowStep(
            id="design_notification_revision",
            name="Revise Notification Design",
            agent_role=AgentRole.BUSINESS,
            task_type="design",
            description="Revise notification design based on review feedback",
            on_success="implement_sla_tracking",
        ),

        # Step 2: Implement SLA tracking
        WorkflowStep(
            id="implement_sla_tracking",
            name="Implement SLA Tracking System",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement SLA tracking for callback promises:

            Create: internal/sla/tracker.go
            - SLATracker service
            - Track lead state transitions with timestamps
            - Calculate SLA status (on_track, warning, urgent, critical, breached)

            Create: internal/sla/worker.go
            - Background worker running every 5 minutes
            - Query leads past SLA thresholds
            - Send escalation notifications
            - Update lead status

            Database changes:
            - leads.deposit_paid_at (already exists?)
            - leads.staff_acknowledged_at (new)
            - leads.first_contact_at (new)
            - leads.sla_status (new: on_track, warning, urgent, critical, breached)

            SLA thresholds (from deposit_paid_at):
            - 0-4 hours: on_track
            - 4-12 hours: warning (notify manager)
            - 12-24 hours: urgent (notify owner)
            - 24+ hours: critical/breached (escalate)

            Notification content per level:
            - warning: "Lead {name} waiting 4+ hours for callback"
            - urgent: "URGENT: Lead {name} waiting 12+ hours"
            - critical: "SLA BREACHED: Lead {name} not contacted in 24+ hours"
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS, AgentRole.QA],
            on_success="implement_transcript_forwarding",
            on_failure="implement_sla_revision",
        ),
        WorkflowStep(
            id="implement_sla_revision",
            name="Revise SLA Implementation",
            agent_role=AgentRole.CODER,
            task_type="fix",
            description="Address review feedback on SLA implementation",
            on_success="implement_transcript_forwarding",
        ),

        # Step 3: Implement transcript forwarding
        WorkflowStep(
            id="implement_transcript_forwarding",
            name="Implement Transcript Forwarding",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement conversation transcript forwarding to staff:

            Create: internal/notify/transcript.go
            - TranscriptFormatter service
            - Fetch transcript from Redis
            - Format for email (HTML) and SMS (brief summary)

            Format for email:
            - Header with lead info
            - Extracted preferences (service, timing)
            - Full message history with timestamps
            - Each message labeled (Customer/AI)

            Format for SMS (brief):
            - "New paid lead: {name} interested in {service}. Check email for details."

            Update: internal/notify/service.go
            - NotifyPaymentSuccess now includes transcript
            - Add scheduling preferences extraction
            - Use new email template with transcript

            Preferences extraction:
            - Parse conversation for service mentioned
            - Parse for preferred times/days
            - Parse for urgency indicators

            Example email content:
            ---
            NEW PAID LEAD - Action Required

            Customer: John Doe (+1234567890)
            Deposit: $50.00 paid at 2:30 PM
            Service Interest: Botox
            Preferred Time: Weekday mornings

            Conversation:
            [2:15 PM] Customer: Hi, I missed your call
            [2:15 PM] AI: Hello! I'm the virtual assistant for Glow Spa...
            ...

            [Acknowledge Lead] [View Full Details]
            ---
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS, AgentRole.SUPPORT],
            on_success="implement_acknowledgment",
        ),

        # Step 4: Implement acknowledgment flow
        WorkflowStep(
            id="implement_acknowledgment",
            name="Implement Lead Acknowledgment Flow",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement staff acknowledgment for leads:

            Create: internal/leads/acknowledgment.go
            - AcknowledgmentService
            - Generate secure one-time acknowledgment links
            - Record acknowledgment with timestamp

            Create: internal/api/handlers/acknowledge.go
            - GET /acknowledge/{token} - Handle acknowledgment click
            - Update lead.staff_acknowledged_at
            - Return confirmation page/redirect

            Token generation:
            - JWT with lead_id, org_id, expiry
            - Short expiry (72 hours)
            - One-time use (mark as used)

            Update notifications:
            - Include acknowledgment link in email
            - Include in SMS (shortened URL)

            Post-acknowledgment:
            - Update lead status to 'acknowledged'
            - Stop SLA warning notifications for this lead
            - Log to audit trail

            Confirmation page:
            - "Thank you for acknowledging this lead"
            - Lead details summary
            - Link to dashboard (when available)
            """,
            requires_review=True,
            reviewers=[AgentRole.QA, AgentRole.DEVOPS],
            on_success="implement_lead_status",
        ),

        # Step 5: Implement lead status tracking
        WorkflowStep(
            id="implement_lead_status",
            name="Implement Lead Status Tracking",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement lead lifecycle status tracking:

            Update: internal/leads/model.go
            - Add LeadStatus enum
            - Add status transition timestamps

            Lead statuses:
            - NEW: Lead created from missed call/inbound SMS
            - PAID: Deposit payment received
            - ACKNOWLEDGED: Staff has seen the lead
            - CONTACTED: Staff has called/contacted customer
            - SCHEDULED: Appointment booked
            - COMPLETED: Service delivered
            - LOST: Lead did not convert

            Create: internal/leads/status.go
            - StatusService for transitions
            - Validate allowed transitions
            - Record transition time
            - Emit events for notifications

            Transition rules:
            - NEW -> PAID (payment webhook)
            - PAID -> ACKNOWLEDGED (acknowledgment link clicked)
            - ACKNOWLEDGED -> CONTACTED (staff marks as contacted)
            - CONTACTED -> SCHEDULED (appointment created)
            - SCHEDULED -> COMPLETED (appointment completed)
            - Any -> LOST (manual mark)

            API endpoints:
            - PUT /admin/leads/{id}/status - Update status
            - GET /admin/leads/{id}/timeline - Status history

            Audit events:
            - lead.status.changed (old_status, new_status, by)
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS, AgentRole.QA],
            on_success="write_notification_tests",
        ),

        # Step 6: Write tests
        WorkflowStep(
            id="write_notification_tests",
            name="Write Notification System Tests",
            agent_role=AgentRole.QA,
            task_type="test",
            description="""Write tests for staff notification system:

            1. SLA tracking tests:
               - SLA status calculation correct
               - Worker runs and sends notifications
               - Thresholds respected
               - Acknowledgment stops notifications

            2. Transcript forwarding tests:
               - Transcript fetched from Redis
               - Formatting correct (HTML, SMS)
               - Preferences extracted accurately
               - Edge cases (empty transcript, long transcript)

            3. Acknowledgment tests:
               - Token generation secure
               - One-time use enforced
               - Expiry works
               - Lead status updated

            4. Lead status tests:
               - Valid transitions allowed
               - Invalid transitions rejected
               - Timestamps recorded
               - Events emitted

            5. Integration tests:
               - Full flow: payment -> notification -> acknowledgment -> contacted
               - SLA breach flow with escalation
               - Multiple leads concurrent processing

            6. Load tests:
               - SLA worker with 1000+ pending leads
               - Notification throughput
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS],
            on_success="deploy_notification_config",
        ),

        # Step 7: Deploy configuration
        WorkflowStep(
            id="deploy_notification_config",
            name="Create Notification Deployment Config",
            agent_role=AgentRole.DEVOPS,
            task_type="deploy",
            description="""Create deployment configuration for notification system:

            1. Environment variables:
               - SLA_WARNING_HOURS=4
               - SLA_URGENT_HOURS=12
               - SLA_CRITICAL_HOURS=24
               - SLA_WORKER_INTERVAL_MINUTES=5
               - ACKNOWLEDGMENT_TOKEN_EXPIRY_HOURS=72

            2. Database migrations:
               - Lead status columns
               - Acknowledgment tokens table

            3. Background worker:
               - SLA checker worker deployment
               - Ensure single instance (leader election)

            4. Monitoring:
               - Alert on SLA breach rate
               - Alert on notification delivery failures
               - Dashboard for SLA metrics
               - Lead funnel visualization

            5. Email templates:
               - Deploy new notification template
               - Test email rendering

            6. Runbook:
               - How to manually acknowledge lead
               - How to reset SLA for lead
               - How to investigate notification failures
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS],
            on_success=None,  # End of workflow
        ),
    ],
    initial_step="design_notification_system",
)
