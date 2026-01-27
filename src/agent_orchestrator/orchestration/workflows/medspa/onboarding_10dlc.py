"""Workflow for implementing 10DLC onboarding and compliance."""

from ....core.agent import AgentRole
from ....core.task import Workflow, WorkflowStep

ONBOARDING_10DLC_WORKFLOW = Workflow(
    name="onboarding_10dlc",
    description="""Implement comprehensive 10DLC onboarding including:
    - Brand registration status polling
    - Campaign registration with pre-validation
    - LOA (Letter of Authorization) handling
    - Phone number assignment to campaigns
    - Rejection handling and re-submission""",
    steps=[
        # Step 1: Business agent designs the onboarding flow
        WorkflowStep(
            id="design_onboarding_flow",
            name="Design 10DLC Onboarding Flow",
            agent_role=AgentRole.BUSINESS,
            task_type="onboard",
            description="""Design comprehensive 10DLC onboarding workflow:

            1. Information Collection (Web Form)
               - Clinic business info (legal name, EIN, address)
               - Authorized contact for 10DLC
               - Website URL
               - Services offered
               - Expected message volume

            2. Brand Registration
               - Telnyx brand API requirements
               - Vertical: Healthcare
               - Required fields mapping
               - Status: PENDING -> APPROVED/REJECTED

            3. Campaign Registration
               - Use case: Appointment scheduling
               - Sample messages (must match AI responses)
               - Help message content
               - Stop message content
               - Message volume estimates

            4. LOA Handling
               - When needed: hosting existing numbers
               - Required signature fields
               - Digital signature capture
               - Submission to Telnyx

            5. Status Polling
               - Poll interval (hourly for brands, daily for campaigns)
               - Status change detection
               - Alert on rejection with reason

            6. Phone Number Assignment
               - Provision new number OR host existing
               - Assign to approved campaign
               - Configure messaging profile

            Context: medspa-ai-platform Go codebase with:
            - internal/http/handlers/admin_messaging.go (existing 10DLC endpoints)
            - internal/messaging/telnyxclient/client.go (Telnyx API client)
            """,
            requires_review=True,
            reviewers=[AgentRole.ARCHITECT, AgentRole.COMPLIANCE],
            on_success="implement_status_polling",
            on_failure="design_onboarding_revision",
        ),
        WorkflowStep(
            id="design_onboarding_revision",
            name="Revise Onboarding Design",
            agent_role=AgentRole.BUSINESS,
            task_type="design",
            description="Revise onboarding design based on review feedback",
            on_success="implement_status_polling",
        ),

        # Step 2: Implement status polling
        WorkflowStep(
            id="implement_status_polling",
            name="Implement 10DLC Status Polling",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement brand/campaign status polling:

            Create: internal/messaging/status_poller.go
            - StatusPollerWorker background service
            - Poll Telnyx API for brand status
            - Poll Telnyx API for campaign status
            - Detect status changes

            Polling schedule:
            - Brands: Every hour for first 7 days, then daily
            - Campaigns: Every hour for first 14 days, then daily

            Create: internal/messaging/status_handler.go
            - HandleBrandStatusChange(brandID, oldStatus, newStatus)
            - HandleCampaignStatusChange(campaignID, oldStatus, newStatus)

            On status change:
            - Update database record
            - Send notification to clinic admin
            - If rejected: include rejection reason, suggest remediation

            Database updates:
            - ten_dlc_brands.status, ten_dlc_brands.last_polled_at
            - ten_dlc_campaigns.status, ten_dlc_campaigns.last_polled_at
            - ten_dlc_brands.rejection_reason (new column)
            - ten_dlc_campaigns.rejection_reason (new column)

            Notification templates:
            - Approved: "Great news! Your {brand/campaign} has been approved."
            - Rejected: "Your {brand/campaign} was rejected. Reason: {reason}.
                        To fix: {remediation}. Contact support for help."

            Telnyx API calls:
            - GET /10dlc/brands/{id}
            - GET /10dlc/campaigns/{id}
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS, AgentRole.DEVOPS],
            on_success="implement_campaign_validation",
            on_failure="implement_polling_revision",
        ),
        WorkflowStep(
            id="implement_polling_revision",
            name="Revise Polling Implementation",
            agent_role=AgentRole.CODER,
            task_type="fix",
            description="Address review feedback on status polling",
            on_success="implement_campaign_validation",
        ),

        # Step 3: Implement campaign message pre-validation
        WorkflowStep(
            id="implement_campaign_validation",
            name="Implement Campaign Pre-Validation",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement campaign message pre-validation:

            Create: internal/messaging/campaign_validator.go
            - ValidateCampaignMessages(messages []string) []ValidationError
            - Check for common rejection reasons before submission

            Validation rules:
            1. Required elements:
               - Must mention business name
               - Must include opt-out instructions (reply STOP)
               - Must identify as automated/AI if applicable

            2. Prohibited content:
               - SHAFT content (Sex, Hate, Alcohol, Firearms, Tobacco)
               - Misleading health claims
               - Financial guarantees

            3. Best practices:
               - Keep messages under 160 chars when possible
               - Clear call to action
               - Professional tone

            4. Healthcare-specific:
               - No specific medical advice in samples
               - Include disclaimer about not being medical advice
               - Reference to provider for medical questions

            Pre-submission check:
            - Run validation on sample messages
            - Return warnings/errors
            - Block submission if critical errors

            Update: internal/http/handlers/admin_messaging.go
            - Add validation before CreateCampaign API call
            - Return validation errors to user

            Validation response:
            {
              "valid": false,
              "errors": [
                {"field": "sample_messages[0]", "error": "Missing opt-out instructions"}
              ],
              "warnings": [
                {"field": "sample_messages[1]", "warning": "Message exceeds 160 chars"}
              ]
            }
            """,
            requires_review=True,
            reviewers=[AgentRole.COMPLIANCE, AgentRole.QA],
            on_success="implement_loa_handling",
        ),

        # Step 4: Implement LOA handling
        WorkflowStep(
            id="implement_loa_handling",
            name="Implement LOA Handling",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement Letter of Authorization handling:

            Create: internal/messaging/loa_service.go
            - LOAService for managing authorization letters
            - Generate LOA document from template
            - Capture digital signature
            - Submit to Telnyx

            LOA template fields:
            - Clinic legal name
            - Authorized representative name and title
            - Phone number(s) to be ported/hosted
            - Current carrier (if known)
            - Signature
            - Date

            Create: internal/api/handlers/loa.go
            - POST /admin/10dlc/loa/generate - Generate LOA for review
            - POST /admin/10dlc/loa/sign - Capture signature and submit
            - GET /admin/10dlc/loa/{id} - Get LOA status

            Digital signature capture:
            - Use canvas-based signature pad in frontend
            - Store signature image
            - Generate signed PDF

            Database:
            - Create loa_documents table
            - Fields: org_id, phone_numbers, signer_name, signature_data,
                      submitted_at, telnyx_loa_id, status

            Telnyx integration:
            - Submit LOA via Telnyx API
            - Track LOA status (pending, approved, rejected)
            - Handle LOA rejection with reason

            Notification on status change:
            - LOA approved: "Your phone number hosting has been approved."
            - LOA rejected: "LOA rejected. Reason: {reason}. Please resubmit."
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS, AgentRole.COMPLIANCE],
            on_success="implement_number_assignment",
        ),

        # Step 5: Implement phone number assignment
        WorkflowStep(
            id="implement_number_assignment",
            name="Implement Phone Number Assignment",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement phone number to campaign assignment:

            Create: internal/messaging/number_assignment.go
            - NumberAssignmentService
            - Assign phone number to approved campaign
            - Configure messaging profile

            Assignment flow:
            1. Verify campaign is approved
            2. Verify phone number is available (owned or hosted)
            3. Create/update messaging profile
            4. Assign number to campaign
            5. Update database records

            Update: internal/messaging/telnyxclient/client.go
            - AssignNumberToCampaign(phoneNumber, campaignID)
            - UpdateMessagingProfile(phoneNumber, profileID)

            Telnyx API calls:
            - POST /messaging_profiles/{id}/phone_numbers
            - PATCH /phone_numbers/{id}

            Database updates:
            - Update phone_number record with campaign_id
            - Update messaging profile configuration

            Auto-assignment:
            - After campaign approval, automatically assign configured numbers
            - Notify clinic when assignment complete

            Error handling:
            - Campaign not approved yet
            - Phone number not owned/hosted
            - Phone number already assigned to another campaign

            Notification:
            - "Your phone number {number} is now active and ready to send messages."
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS, AgentRole.DEVOPS],
            on_success="implement_onboarding_ui",
        ),

        # Step 6: Implement onboarding UI spec
        WorkflowStep(
            id="implement_onboarding_ui",
            name="Design Onboarding UI Specification",
            agent_role=AgentRole.ARCHITECT,
            task_type="design",
            description="""Design onboarding web form UI specification:

            Multi-step wizard:

            Step 1: Business Information
            - Legal business name *
            - DBA (if different)
            - EIN/Tax ID *
            - Business address *
            - Website URL *
            - Business type (Medical Spa)

            Step 2: Contact Information
            - Authorized contact name *
            - Contact email *
            - Contact phone *
            - Role/Title *

            Step 3: Messaging Setup
            - Expected monthly message volume
            - Primary use case (pre-filled: Appointment Scheduling)
            - Sample message 1 (with AI-generated suggestion)
            - Sample message 2 (with AI-generated suggestion)
            - Help keyword response (pre-filled template)
            - Stop keyword response (pre-filled template)

            Step 4: Phone Number
            - Option A: Get new number (area code selection)
            - Option B: Port existing number (LOA required)
            - Option C: Host existing number (LOA required)

            Step 5: Review & Submit
            - Summary of all entered information
            - Terms acceptance checkbox
            - Submit button

            Progress tracking:
            - Show current step and completion status
            - Allow navigation back to previous steps
            - Save progress (resume later)

            Validation:
            - Real-time field validation
            - Pre-submission campaign validation
            - Clear error messages

            API integration:
            - POST /admin/onboarding/save-progress
            - POST /admin/onboarding/submit
            - GET /admin/onboarding/status
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS, AgentRole.QA],
            on_success="write_onboarding_tests",
        ),

        # Step 7: Write tests
        WorkflowStep(
            id="write_onboarding_tests",
            name="Write 10DLC Onboarding Tests",
            agent_role=AgentRole.QA,
            task_type="test",
            description="""Write tests for 10DLC onboarding:

            1. Status polling tests:
               - Poll interval respected
               - Status change detected
               - Notifications sent on change
               - Rejection reason captured

            2. Campaign validation tests:
               - Valid messages pass
               - Missing opt-out detected
               - Prohibited content detected
               - Healthcare compliance checked

            3. LOA handling tests:
               - LOA document generation
               - Signature capture
               - Submission to Telnyx
               - Status tracking

            4. Number assignment tests:
               - Assignment to approved campaign
               - Rejection if campaign not approved
               - Messaging profile configured
               - Duplicate assignment prevented

            5. Integration tests:
               - Full onboarding flow: info -> brand -> campaign -> number
               - Rejection and re-submission flow
               - LOA flow for hosted numbers

            6. E2E tests:
               - Complete wizard flow
               - Progress save/resume
               - Form validation
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS],
            on_success="deploy_onboarding_config",
        ),

        # Step 8: Deploy configuration
        WorkflowStep(
            id="deploy_onboarding_config",
            name="Create Onboarding Deployment Config",
            agent_role=AgentRole.DEVOPS,
            task_type="deploy",
            description="""Create deployment configuration for 10DLC onboarding:

            1. Environment variables:
               - BRAND_POLL_INTERVAL_HOURS=1
               - BRAND_POLL_SLOW_INTERVAL_HOURS=24
               - BRAND_POLL_FAST_DURATION_DAYS=7
               - CAMPAIGN_POLL_INTERVAL_HOURS=1
               - CAMPAIGN_POLL_SLOW_INTERVAL_HOURS=24
               - CAMPAIGN_POLL_FAST_DURATION_DAYS=14

            2. Database migrations:
               - ten_dlc_brands.rejection_reason
               - ten_dlc_brands.last_polled_at
               - ten_dlc_campaigns.rejection_reason
               - ten_dlc_campaigns.last_polled_at
               - loa_documents table

            3. Background workers:
               - Brand status poller
               - Campaign status poller
               - Ensure single instance

            4. Monitoring:
               - Alert on polling failures
               - Alert on high rejection rate
               - Dashboard for onboarding status
               - Time-to-approval metrics

            5. Notification templates:
               - Brand approved email
               - Brand rejected email (with remediation)
               - Campaign approved email
               - Campaign rejected email
               - LOA status emails

            6. Runbook:
               - How to manually retry failed submissions
               - How to help clinic fix rejection issues
               - Common rejection reasons and fixes
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS],
            on_success=None,  # End of workflow
        ),
    ],
    initial_step="design_onboarding_flow",
)
