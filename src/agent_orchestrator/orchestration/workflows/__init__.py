"""Predefined workflows."""

from .implement_feature import (
    BUG_FIX_WORKFLOW,
    CODE_REVIEW_WORKFLOW,
    IMPLEMENT_FEATURE_WORKFLOW,
    WORKFLOW_REGISTRY,
    get_workflow,
    list_workflows,
)

# MedSpa-specific workflows
from .medspa import (
    LIABILITY_GUARDRAILS_WORKFLOW,
    FINANCIAL_SAFEGUARDS_WORKFLOW,
    STAFF_NOTIFICATIONS_WORKFLOW,
    ONBOARDING_10DLC_WORKFLOW,
    ADMIN_DASHBOARD_WORKFLOW,
    MEDSPA_WORKFLOWS,
    get_medspa_workflow,
    list_medspa_workflows,
)

# Add MedSpa workflows to main registry
WORKFLOW_REGISTRY.update(MEDSPA_WORKFLOWS)

__all__ = [
    # Base workflows
    "BUG_FIX_WORKFLOW",
    "CODE_REVIEW_WORKFLOW",
    "get_workflow",
    "IMPLEMENT_FEATURE_WORKFLOW",
    "list_workflows",
    "WORKFLOW_REGISTRY",
    # MedSpa workflows
    "LIABILITY_GUARDRAILS_WORKFLOW",
    "FINANCIAL_SAFEGUARDS_WORKFLOW",
    "STAFF_NOTIFICATIONS_WORKFLOW",
    "ONBOARDING_10DLC_WORKFLOW",
    "ADMIN_DASHBOARD_WORKFLOW",
    "MEDSPA_WORKFLOWS",
    "get_medspa_workflow",
    "list_medspa_workflows",
]
