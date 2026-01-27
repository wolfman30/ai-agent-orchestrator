"""Workflow for implementing financial safeguards (refunds, disputes, fraud prevention)."""

from ....core.agent import AgentRole
from ....core.task import Workflow, WorkflowStep

FINANCIAL_SAFEGUARDS_WORKFLOW = Workflow(
    name="financial_safeguards",
    description="""Implement comprehensive financial safeguards including:
    - Refund processing via Square API
    - Dispute/chargeback webhook handling
    - Complaint detection in customer messages
    - Velocity checks for fraud prevention
    - Staff escalation for billing issues""",
    steps=[
        # Step 1: Support agent designs the financial safeguards
        WorkflowStep(
            id="design_financial_safeguards",
            name="Design Financial Safeguards",
            agent_role=AgentRole.SUPPORT,
            task_type="design",
            description="""Design comprehensive financial safeguards:

            1. Refund Processing
               - Square Refunds API integration
               - Eligibility rules (deposit terms, time limits)
               - Idempotency handling
               - Status tracking

            2. Dispute Handling
               - Square dispute webhook events
               - Staff notification workflow
               - Evidence collection for chargeback defense

            3. Complaint Detection
               - Keywords to detect billing complaints
               - Confidence scoring
               - AI response generation for complaints

            4. Velocity Checks
               - Max deposits per phone per 24hr
               - Max refund requests per lead per week
               - Suspicious pattern detection

            5. Escalation Workflow
               - When to escalate to staff
               - What information to include
               - SLA for resolution

            Context: medspa-ai-platform Go codebase with:
            - internal/payments/service.go (RefundPayment returns ErrNotImplemented)
            - internal/payments/webhook_square.go (payment webhooks)
            - Square SDK: github.com/square/square-go-sdk
            """,
            requires_review=True,
            reviewers=[AgentRole.ARCHITECT, AgentRole.COMPLIANCE],
            on_success="implement_refund_service",
            on_failure="design_financial_safeguards_revision",
        ),
        WorkflowStep(
            id="design_financial_safeguards_revision",
            name="Revise Financial Safeguards Design",
            agent_role=AgentRole.SUPPORT,
            task_type="design",
            description="Revise financial safeguards based on review feedback",
            on_success="implement_refund_service",
        ),

        # Step 2: Implement refund service
        WorkflowStep(
            id="implement_refund_service",
            name="Implement Refund Service",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement Square refund processing:

            Update: internal/payments/service.go
            - Implement RefundPayment() method
            - Square Refunds API call
            - Idempotency key from payment ID
            - Update payment status in DB
            - Emit audit event

            Square API:
            - POST /v2/refunds
            - Requires: payment_id, amount_money, idempotency_key
            - Handle partial refunds (full deposit refund)

            Error handling:
            - Already refunded
            - Payment not found
            - Insufficient funds in Square account

            Database updates:
            - payments.status = 'refunded'
            - payments.refunded_at = NOW()
            - payments.refund_reason = ?

            Audit events:
            - payment.refund.initiated
            - payment.refund.succeeded
            - payment.refund.failed
            """,
            requires_review=True,
            reviewers=[AgentRole.SUPPORT, AgentRole.QA],
            on_success="implement_dispute_handler",
            on_failure="implement_refund_revision",
        ),
        WorkflowStep(
            id="implement_refund_revision",
            name="Revise Refund Implementation",
            agent_role=AgentRole.CODER,
            task_type="fix",
            description="Address review feedback on refund implementation",
            on_success="implement_dispute_handler",
        ),

        # Step 3: Implement dispute webhook handler
        WorkflowStep(
            id="implement_dispute_handler",
            name="Implement Dispute Webhook Handler",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement Square dispute webhook handling:

            Create: internal/payments/webhook_dispute.go
            - Handle dispute.created event
            - Handle dispute.state.updated event
            - Extract dispute details (reason, amount, due date)

            Staff notification:
            - Immediate SMS to operator
            - Email with full details
            - Include: customer phone, charge amount, dispute reason, due date

            Evidence collection:
            - Fetch conversation transcript
            - Fetch payment confirmation
            - Prepare for Square dispute evidence API

            Square events:
            - dispute.created (new dispute filed)
            - dispute.state.updated (status changed)
            - States: INQUIRY_EVIDENCE_REQUIRED, WAITING_THIRD_PARTY, WON, LOST

            Audit events:
            - payment.dispute.received
            - payment.dispute.evidence_submitted
            - payment.dispute.resolved
            """,
            requires_review=True,
            reviewers=[AgentRole.SUPPORT, AgentRole.DEVOPS],
            on_success="implement_complaint_detection",
        ),

        # Step 4: Implement complaint detection
        WorkflowStep(
            id="implement_complaint_detection",
            name="Implement Complaint Detection",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement billing complaint detection in customer messages:

            Create: internal/conversation/complaint_detector.go
            - DetectComplaint(message string) (ComplaintType, float64 confidence)
            - Complaint types: OVERCHARGE, UNAUTHORIZED, REFUND_REQUEST, DOUBLE_CHARGE

            Keywords/patterns:
            - "overcharged", "charged too much", "wrong amount"
            - "didn't authorize", "didn't approve", "fraud"
            - "refund", "money back", "cancel charge"
            - "charged twice", "duplicate charge"

            Integration with LLM service:
            - Check message before processing
            - If complaint detected, generate empathetic response
            - Escalate to staff automatically
            - Don't process as normal conversation

            AI response template:
            "I understand your concern about the charge. I've flagged this for our
            billing team who will review and contact you shortly. Is there anything
            else I can help you with?"

            Audit events:
            - complaint.detected (type, confidence, message)
            - complaint.escalated (staff notified)
            """,
            requires_review=True,
            reviewers=[AgentRole.SUPPORT, AgentRole.COMPLIANCE],
            on_success="implement_velocity_checks",
        ),

        # Step 5: Implement velocity checks
        WorkflowStep(
            id="implement_velocity_checks",
            name="Implement Velocity Checks",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement fraud prevention velocity checks:

            Create: internal/payments/velocity.go
            - VelocityChecker service
            - Redis-based rate limiting

            Limits:
            - Max 3 deposit attempts per phone number per 24 hours
            - Max 1 refund request per lead per 7 days
            - Max 5 different phone numbers per card per 24 hours (if trackable)

            Implementation:
            - Redis keys: velocity:deposit:{phone}:{date}
            - Redis INCR with EXPIRE
            - Check before creating deposit link
            - Check before processing refund

            Exceeded behavior:
            - Block deposit link generation
            - Notify staff of suspicious activity
            - Log to audit trail

            Staff notification:
            "Velocity limit exceeded: {phone} attempted {n} deposits in 24hr"

            Audit events:
            - velocity.check.passed
            - velocity.check.failed (limit, current_count)
            """,
            requires_review=True,
            reviewers=[AgentRole.QA, AgentRole.DEVOPS],
            on_success="implement_escalation_workflow",
        ),

        # Step 6: Implement escalation workflow
        WorkflowStep(
            id="implement_escalation_workflow",
            name="Implement Staff Escalation Workflow",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement comprehensive staff escalation for billing issues:

            Create: internal/support/escalation.go
            - EscalationService
            - Multiple escalation types (complaint, dispute, velocity)

            Notification content:
            1. Customer info (name, phone)
            2. Charge details (amount, date, payment ID)
            3. Complaint/issue type
            4. Conversation transcript (last 10 messages)
            5. Recommended action
            6. Direct link to admin dashboard (future)

            Channels:
            - SMS to operator (immediate)
            - Email to clinic staff (detailed)

            Priority levels:
            - HIGH: Disputes, unauthorized charge claims
            - MEDIUM: Refund requests, overcharge claims
            - LOW: General billing questions

            SLA tracking:
            - Log escalation time
            - Track acknowledgment
            - Alert if not acknowledged in 4 hours
            """,
            requires_review=True,
            reviewers=[AgentRole.SUPPORT, AgentRole.BUSINESS],
            on_success="write_financial_tests",
        ),

        # Step 7: Write tests
        WorkflowStep(
            id="write_financial_tests",
            name="Write Financial Safeguard Tests",
            agent_role=AgentRole.QA,
            task_type="test",
            description="""Write tests for financial safeguards:

            1. Refund tests:
               - Successful refund via Square API (mock)
               - Idempotency (same refund request twice)
               - Already refunded payment
               - Payment not found

            2. Dispute webhook tests:
               - Webhook signature verification
               - Staff notification triggered
               - Evidence collection works

            3. Complaint detection tests:
               - All complaint types detected
               - Confidence thresholds correct
               - Non-complaints not flagged
               - Edge cases (typos, slang)

            4. Velocity check tests:
               - Under limit passes
               - At limit passes
               - Over limit blocked
               - TTL expiry works

            5. Escalation tests:
               - Notification content correct
               - Both SMS and email sent
               - Priority levels respected

            6. Integration tests:
               - Full flow: complaint -> detection -> escalation
               - Full flow: dispute webhook -> notification
               - Full flow: refund request -> processing -> confirmation
            """,
            requires_review=True,
            reviewers=[AgentRole.SUPPORT],
            on_success="deploy_financial_config",
        ),

        # Step 8: Deploy configuration
        WorkflowStep(
            id="deploy_financial_config",
            name="Create Financial Deployment Config",
            agent_role=AgentRole.DEVOPS,
            task_type="deploy",
            description="""Create deployment configuration for financial safeguards:

            1. Square webhooks:
               - Register dispute webhook endpoint
               - Webhook signature secret in secrets manager

            2. Environment variables:
               - VELOCITY_DEPOSIT_LIMIT=3
               - VELOCITY_DEPOSIT_WINDOW_HOURS=24
               - VELOCITY_REFUND_LIMIT=1
               - VELOCITY_REFUND_WINDOW_DAYS=7

            3. Redis keys:
               - Velocity tracking keys with appropriate TTLs

            4. Monitoring:
               - Alert on refund failure rate
               - Alert on dispute rate spike
               - Alert on velocity block rate
               - Dashboard for financial metrics

            5. Runbook:
               - How to process manual refund
               - How to respond to disputes
               - How to whitelist velocity-blocked customer
            """,
            requires_review=True,
            reviewers=[AgentRole.SUPPORT],
            on_success=None,  # End of workflow
        ),
    ],
    initial_step="design_financial_safeguards",
)
