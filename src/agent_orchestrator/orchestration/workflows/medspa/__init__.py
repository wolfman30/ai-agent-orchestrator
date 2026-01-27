"""MedSpa-specific workflows for healthcare AI platform implementation."""

from .liability_guardrails import LIABILITY_GUARDRAILS_WORKFLOW
from .financial_safeguards import FINANCIAL_SAFEGUARDS_WORKFLOW
from .staff_notifications import STAFF_NOTIFICATIONS_WORKFLOW
from .onboarding_10dlc import ONBOARDING_10DLC_WORKFLOW
from .admin_dashboard import ADMIN_DASHBOARD_WORKFLOW

# All MedSpa workflows
MEDSPA_WORKFLOWS = {
    "liability_guardrails": LIABILITY_GUARDRAILS_WORKFLOW,
    "financial_safeguards": FINANCIAL_SAFEGUARDS_WORKFLOW,
    "staff_notifications": STAFF_NOTIFICATIONS_WORKFLOW,
    "onboarding_10dlc": ONBOARDING_10DLC_WORKFLOW,
    "admin_dashboard": ADMIN_DASHBOARD_WORKFLOW,
}


def get_medspa_workflow(name: str):
    """Get a MedSpa workflow by name."""
    return MEDSPA_WORKFLOWS.get(name)


def list_medspa_workflows() -> list[str]:
    """List available MedSpa workflow names."""
    return list(MEDSPA_WORKFLOWS.keys())


__all__ = [
    "LIABILITY_GUARDRAILS_WORKFLOW",
    "FINANCIAL_SAFEGUARDS_WORKFLOW",
    "STAFF_NOTIFICATIONS_WORKFLOW",
    "ONBOARDING_10DLC_WORKFLOW",
    "ADMIN_DASHBOARD_WORKFLOW",
    "MEDSPA_WORKFLOWS",
    "get_medspa_workflow",
    "list_medspa_workflows",
]
