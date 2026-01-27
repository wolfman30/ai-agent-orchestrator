"""Workflow for implementing admin dashboard features."""

from ....core.agent import AgentRole
from ....core.task import Workflow, WorkflowStep

ADMIN_DASHBOARD_WORKFLOW = Workflow(
    name="admin_dashboard",
    description="""Implement comprehensive admin dashboard including:
    - Lead management with status tracking
    - Conversation viewer with full transcripts
    - SLA status visualization
    - Conversion funnel analytics
    - Staff action interface""",
    steps=[
        # Step 1: Business agent designs the dashboard
        WorkflowStep(
            id="design_dashboard",
            name="Design Admin Dashboard",
            agent_role=AgentRole.BUSINESS,
            task_type="design",
            description="""Design comprehensive admin dashboard:

            1. Lead Management View
               - Lead list with columns: Name, Phone, Status, SLA, Service, Created, Actions
               - Filters: status, date range, SLA status, service
               - Sort by: created, SLA urgency, status
               - Actions: acknowledge, mark contacted, view details

            2. Lead Detail View
               - Lead info (name, phone, source, created)
               - Deposit details (amount, date, status)
               - SLA status with timeline
               - Status history (transitions with timestamps)
               - Full conversation transcript
               - Quick actions (mark contacted, add note, schedule)

            3. Conversation Viewer
               - Full message history
               - Timestamps for each message
               - Speaker labels (Customer, AI, System)
               - AI response metadata (model, tokens)
               - Compliance events (PHI detected, disclaimer added)

            4. SLA Dashboard
               - Overview: leads by SLA status (on-track, warning, urgent, breached)
               - Trending: SLA compliance over time
               - Alerts: leads needing immediate attention
               - Staff performance: avg time to acknowledge, contact

            5. Analytics Dashboard
               - Conversion funnel: new -> paid -> scheduled -> completed
               - Source breakdown: missed call vs inbound SMS
               - Service popularity
               - Time of day patterns
               - Week over week comparison

            6. Staff Interface
               - Quick acknowledge from lead list
               - One-click "mark as contacted"
               - Add notes to lead
               - Calendar integration placeholder

            Context: medspa-ai-platform Go codebase with:
            - internal/clinic/dashboard.go (existing basic dashboard)
            - internal/leads/model.go (lead model)
            - Frontend: TBD (recommend React/Next.js or simple HTMX)
            """,
            requires_review=True,
            reviewers=[AgentRole.ARCHITECT, AgentRole.SUPPORT],
            on_success="implement_lead_list_api",
            on_failure="design_dashboard_revision",
        ),
        WorkflowStep(
            id="design_dashboard_revision",
            name="Revise Dashboard Design",
            agent_role=AgentRole.BUSINESS,
            task_type="design",
            description="Revise dashboard design based on review feedback",
            on_success="implement_lead_list_api",
        ),

        # Step 2: Implement lead list API
        WorkflowStep(
            id="implement_lead_list_api",
            name="Implement Lead List API",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement lead management API endpoints:

            Create: internal/leads/handler.go
            - GET /admin/leads - List leads with filters and pagination
            - GET /admin/leads/{id} - Get single lead with full details

            List endpoint features:
            - Pagination: page, page_size (default 20, max 100)
            - Filters: status, sla_status, service, date_from, date_to
            - Sort: created_at, sla_urgency (custom sort for SLA)
            - Search: name, phone (partial match)

            Response structure:
            {
              "leads": [
                {
                  "id": "uuid",
                  "name": "John Doe",
                  "phone": "+1234567890",
                  "status": "paid",
                  "sla_status": "warning",
                  "sla_hours_remaining": 8,
                  "service_interest": "Botox",
                  "deposit_amount_cents": 5000,
                  "created_at": "2024-01-15T10:30:00Z",
                  "source": "missed_call"
                }
              ],
              "pagination": {
                "total": 150,
                "page": 1,
                "page_size": 20,
                "total_pages": 8
              }
            }

            Detail endpoint includes:
            - All lead fields
            - Status history with timestamps
            - Payment details
            - Extracted preferences
            - Conversation summary (message count, last message time)

            Update: internal/leads/repository.go
            - Add query builder for filters
            - Add SLA calculation in query
            - Optimize with proper indexes

            Database indexes:
            - leads(org_id, status)
            - leads(org_id, created_at)
            - leads(org_id, sla_status)
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS, AgentRole.QA],
            on_success="implement_conversation_api",
            on_failure="implement_lead_list_revision",
        ),
        WorkflowStep(
            id="implement_lead_list_revision",
            name="Revise Lead List Implementation",
            agent_role=AgentRole.CODER,
            task_type="fix",
            description="Address review feedback on lead list API",
            on_success="implement_conversation_api",
        ),

        # Step 3: Implement conversation viewer API
        WorkflowStep(
            id="implement_conversation_api",
            name="Implement Conversation Viewer API",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement conversation transcript API:

            Create: internal/conversation/transcript_handler.go
            - GET /admin/leads/{id}/transcript - Get full conversation transcript

            Fetch from Redis:
            - Use sms_transcript_store.go to get transcript
            - Parse conversation history from conversation store

            Response structure:
            {
              "lead_id": "uuid",
              "conversation_id": "sms:org:phone",
              "messages": [
                {
                  "id": "msg-uuid",
                  "timestamp": "2024-01-15T10:30:00Z",
                  "speaker": "customer",  // customer, assistant, system
                  "content": "Hi, I missed your call",
                  "metadata": {}
                },
                {
                  "id": "msg-uuid-2",
                  "timestamp": "2024-01-15T10:30:05Z",
                  "speaker": "assistant",
                  "content": "Hello! I'm the virtual assistant...",
                  "metadata": {
                    "model": "claude-haiku",
                    "tokens": 150,
                    "disclaimer_added": true
                  }
                }
              ],
              "compliance_events": [
                {
                  "timestamp": "2024-01-15T10:35:00Z",
                  "event_type": "phi_detected",
                  "details": "Detected 'diabetes' mention"
                }
              ],
              "extracted_preferences": {
                "service": "Botox",
                "preferred_time": "weekday mornings",
                "urgency": "soon"
              }
            }

            Update: internal/conversation/sms_transcript_store.go
            - Add GetFullTranscript(conversationID) method
            - Include metadata for each message

            Compliance event retrieval:
            - Query compliance_audit_events for this conversation
            - Include in response

            Preferences extraction:
            - Re-parse or store during conversation
            - Include structured preferences
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS, AgentRole.COMPLIANCE],
            on_success="implement_lead_actions_api",
        ),

        # Step 4: Implement lead action APIs
        WorkflowStep(
            id="implement_lead_actions_api",
            name="Implement Lead Action APIs",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement staff action APIs for leads:

            Create: internal/leads/actions_handler.go

            Endpoints:
            - POST /admin/leads/{id}/acknowledge
              Mark lead as acknowledged by staff
              Updates: staff_acknowledged_at, status -> ACKNOWLEDGED

            - POST /admin/leads/{id}/contacted
              Mark lead as contacted
              Body: { "method": "phone", "notes": "Left voicemail" }
              Updates: first_contact_at, status -> CONTACTED

            - POST /admin/leads/{id}/notes
              Add note to lead
              Body: { "content": "Customer prefers afternoon appointments" }
              Creates note record

            - POST /admin/leads/{id}/status
              Update lead status (admin override)
              Body: { "status": "scheduled", "reason": "Appointment booked" }
              Validates allowed transitions

            Response for all actions:
            {
              "success": true,
              "lead": { ... updated lead object ... }
            }

            Create: internal/leads/notes.go
            - LeadNote model
            - NotesService for CRUD

            Database:
            - Create lead_notes table
            - Fields: id, lead_id, org_id, content, created_by, created_at

            Audit logging:
            - Log all status changes
            - Log notes additions
            - Include actor (staff member) when available

            Authorization:
            - All endpoints require admin auth
            - Validate org_id matches lead
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS, AgentRole.QA],
            on_success="implement_analytics_api",
        ),

        # Step 5: Implement analytics APIs
        WorkflowStep(
            id="implement_analytics_api",
            name="Implement Analytics APIs",
            agent_role=AgentRole.CODER,
            task_type="implement",
            description="""Implement analytics and metrics APIs:

            Update: internal/clinic/dashboard.go

            Endpoints:
            - GET /admin/analytics/funnel
              Conversion funnel metrics
              Params: start, end (date range)
              Response:
              {
                "period": { "start": "...", "end": "..." },
                "funnel": {
                  "total_leads": 100,
                  "paid": 30,
                  "paid_pct": 30.0,
                  "contacted": 25,
                  "contacted_pct": 83.3,
                  "scheduled": 20,
                  "scheduled_pct": 80.0,
                  "completed": 15,
                  "completed_pct": 75.0
                }
              }

            - GET /admin/analytics/sla
              SLA performance metrics
              Response:
              {
                "current": {
                  "on_track": 10,
                  "warning": 3,
                  "urgent": 1,
                  "breached": 0
                },
                "performance": {
                  "avg_time_to_acknowledge_hours": 2.5,
                  "avg_time_to_contact_hours": 8.3,
                  "sla_compliance_pct": 95.0
                },
                "trending": [
                  { "date": "2024-01-15", "compliance_pct": 93.0 },
                  { "date": "2024-01-16", "compliance_pct": 97.0 }
                ]
              }

            - GET /admin/analytics/sources
              Lead source breakdown
              Response:
              {
                "sources": [
                  { "source": "missed_call", "count": 60, "conversion_pct": 35.0 },
                  { "source": "inbound_sms", "count": 40, "conversion_pct": 25.0 }
                ]
              }

            - GET /admin/analytics/services
              Service popularity
              Response:
              {
                "services": [
                  { "service": "Botox", "leads": 45, "revenue_cents": 225000 },
                  { "service": "Fillers", "leads": 30, "revenue_cents": 150000 }
                ]
              }

            Query optimization:
            - Use materialized views for complex aggregations
            - Cache results for 5 minutes
            - Pre-aggregate daily metrics
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS, AgentRole.DEVOPS],
            on_success="write_dashboard_tests",
        ),

        # Step 6: Write tests
        WorkflowStep(
            id="write_dashboard_tests",
            name="Write Dashboard API Tests",
            agent_role=AgentRole.QA,
            task_type="test",
            description="""Write tests for dashboard APIs:

            1. Lead list tests:
               - Pagination works correctly
               - All filters work
               - Sort by SLA urgency correct
               - Search finds partial matches
               - Only returns leads for authorized org

            2. Conversation viewer tests:
               - Transcript fetched correctly
               - Messages in chronological order
               - Metadata included
               - Compliance events included
               - Preferences extracted

            3. Lead actions tests:
               - Acknowledge updates status and timestamp
               - Contacted records method and notes
               - Notes created and retrieved
               - Invalid status transitions rejected
               - Authorization enforced

            4. Analytics tests:
               - Funnel calculations correct
               - SLA metrics accurate
               - Source breakdown sums to total
               - Date range filtering works
               - Empty data handled gracefully

            5. Performance tests:
               - Lead list with 1000+ leads
               - Analytics queries under 500ms
               - Concurrent requests handled

            6. Integration tests:
               - Full flow: create lead -> acknowledge -> contact -> schedule
               - Analytics update after status changes
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS],
            on_success="deploy_dashboard_config",
        ),

        # Step 7: Deploy configuration
        WorkflowStep(
            id="deploy_dashboard_config",
            name="Create Dashboard Deployment Config",
            agent_role=AgentRole.DEVOPS,
            task_type="deploy",
            description="""Create deployment configuration for dashboard:

            1. Database migrations:
               - lead_notes table
               - Add indexes for common queries
               - Materialized views for analytics (optional)

            2. API documentation:
               - OpenAPI spec for all new endpoints
               - Example requests/responses
               - Authentication requirements

            3. Caching:
               - Redis cache for analytics (5 min TTL)
               - Cache invalidation on lead updates

            4. Monitoring:
               - API latency metrics
               - Error rate tracking
               - Dashboard usage analytics

            5. Security:
               - Rate limiting on list endpoints
               - Audit logging for all actions
               - Input validation

            6. Frontend deployment (placeholder):
               - Static file serving config
               - CDN setup
               - Environment configuration

            7. Runbook:
               - How to debug slow queries
               - How to refresh analytics cache
               - Common issues and solutions
            """,
            requires_review=True,
            reviewers=[AgentRole.BUSINESS],
            on_success=None,  # End of workflow
        ),
    ],
    initial_step="design_dashboard",
)
