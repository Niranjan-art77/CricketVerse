from fastapi import APIRouter

from backend.cricket.sources.cricsheet import CricsheetSource
from backend.cricket.sources.sportmonks import SportMonksClient
from backend.cricket.schemas import DataSourceRead

router = APIRouter(prefix="/data-sources", tags=["data sources"])


@router.get("", response_model=list[DataSourceRead])
def list_data_sources():
    cricsheet = CricsheetSource()
    sportmonks = SportMonksClient()
    return [
        {
            "name": cricsheet.name,
            "status": "available",
            "access_mode": "documented download and user-supplied ZIP import",
            "coverage": cricsheet.coverage,
            "attribution": cricsheet.attribution,
            "license_url": cricsheet.license_url,
            "documentation_url": "https://cricsheet.org/",
        },
        {
            "name": sportmonks.name,
            "status": (
                "credentials_configured_client_only"
                if sportmonks.configured
                else "not_configured"
            ),
            "access_mode": "documented API; account token and eligible subscription required",
            "coverage": sportmonks.coverage,
            "database_ingestion": False,
            "documentation_url": sportmonks.documentation_url,
            "account_url": sportmonks.account_url,
        },
        {
            "name": "ICC",
            "status": "not_integrated",
            "access_mode": "no public developer API/license verified",
            "coverage": "ICC public rankings pages are informational only; automated ingestion is disabled.",
            "documentation_url": "https://www.icc-cricket.com/rankings",
        },
        {
            "name": "Cricket boards",
            "status": "not_integrated",
            "access_mode": "requires an authorized, documented board feed",
            "coverage": "No board-specific endpoint is enabled without an agreement and provider documentation.",
        },
    ]
