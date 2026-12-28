"""Server-side RBAC FastAPI dependencies."""

from collections.abc import Callable

from fastapi import Depends, Header, HTTPException, status

from siona_trace.api.auth import AuthenticatedUser, AuthProvider, Role
from siona_trace.core.errors import ForbiddenError

_auth_provider: AuthProvider | None = None


def set_auth_provider(provider: AuthProvider) -> None:
    global _auth_provider
    _auth_provider = provider


def get_current_user(authorization: str | None = Header(default=None)) -> AuthenticatedUser:
    if _auth_provider is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="AuthProvider not configured",
        )
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Bearer token",
        )
    token = authorization.removeprefix("Bearer ").strip()
    try:
        return _auth_provider.verify_token(token)
    except ForbiddenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=exc.message) from exc


def require_roles(*allowed_roles: Role) -> Callable[..., AuthenticatedUser]:
    """Enforce role membership server-side."""

    def _checker(user: AuthenticatedUser = Depends(get_current_user)) -> AuthenticatedUser:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Role {user.role} is not permitted for this endpoint",
            )
        return user

    return _checker


def require_site_access(user: AuthenticatedUser, site_id: str) -> None:
    """Enforce server-side site-scope membership for an authenticated user."""
    if site_id not in user.site_scope:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"User is not permitted to access site {site_id}",
        )
