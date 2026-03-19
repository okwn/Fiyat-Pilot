from __future__ import annotations

import secrets
from typing import Optional

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials

from app.core.settings import get_settings

basic_security = HTTPBasic(auto_error=False)


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Admin auth required",
        headers={"WWW-Authenticate": "Basic"},
    )


def require_admin(
    request: Request,
    credentials: Optional[HTTPBasicCredentials] = Depends(basic_security),
) -> None:
    settings = get_settings()
    if not settings.admin_auth_enabled:
        return

    # If Basic credentials are not provided, reject.
    if credentials is None:
        raise _unauthorized()

    username_ok = secrets.compare_digest(credentials.username, settings.admin_username)
    password_ok = secrets.compare_digest(credentials.password, settings.admin_password)
    if not (username_ok and password_ok):
        raise _unauthorized()

