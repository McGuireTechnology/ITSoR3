import os
from typing import Any

from fastapi import APIRouter, Depends

from itsor.api.deps import AuthorizationService, CurrentUser as User, get_authorization_service, get_current_user

router = APIRouter(tags=["platform"])


@router.get("/config")
def config_info(
	current_user: User = Depends(get_current_user),
	authz: AuthorizationService = Depends(get_authorization_service),
) -> dict[str, Any]:
	authz.authorize_platform_endpoint(
		current_user=current_user,
		endpoint_name="config",
		action="read",
	)
	return {
		"environment": os.getenv("APP_ENV", "development"),
		"cors_allow_origins": os.getenv("CORS_ALLOW_ORIGINS", ""),
		"database_url_configured": bool(os.getenv("DATABASE_URL", "").strip()),
		"redis_url_configured": bool(os.getenv("REDIS_URL", "").strip()),
	}


__all__ = ["router"]
