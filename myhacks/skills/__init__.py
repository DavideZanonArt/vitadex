from myhacks.skills.appointment_booking import AppointmentBookingSkill
from myhacks.skills.asset_reconciliation import AssetReconciliationSkill
from myhacks.skills.complaint_management import ComplaintManagementSkill
from myhacks.skills.dashboard_digest import DashboardDigestSkill
from myhacks.skills.decision_matrix import DecisionMatrixSkill
from myhacks.skills.document_request import DocumentRequestSkill
from myhacks.skills.email_followup import EmailFollowupSkill
from myhacks.skills.housing_search import HousingSearchSkill
from myhacks.skills.purchase_research import PurchaseResearchSkill
from myhacks.skills.quote_request import QuoteRequestSkill
from myhacks.skills.travel_planning import TravelPlanningSkill

ALL_SKILLS = [
    HousingSearchSkill(),
    AssetReconciliationSkill(),
    QuoteRequestSkill(),
    TravelPlanningSkill(),
    AppointmentBookingSkill(),
    DocumentRequestSkill(),
    ComplaintManagementSkill(),
    PurchaseResearchSkill(),
    EmailFollowupSkill(),
    DecisionMatrixSkill(),
    DashboardDigestSkill(),
]
