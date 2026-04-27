from __future__ import annotations

from dataclasses import dataclass

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from starlette.websockets import WebSocket


@dataclass(frozen=True)
class CurrentUser:
    user_id: str
    token: str


bearer_scheme = HTTPBearer(auto_error=False)
_ALLOWED_TOKENS = {
    "dev-token-user-1": "user-1",
    "dev-token-user-2": "user-2",
}


def resolve_current_user_from_authorization_header(header_value: str | None) -> CurrentUser:
    if not header_value:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing Authorization header.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    scheme, _, token = header_value.partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication scheme.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user_id = _ALLOWED_TOKENS.get(token)
    if user_id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return CurrentUser(user_id=user_id, token=token)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> CurrentUser:
    header_value = None
    if credentials is not None:
        header_value = f"{credentials.scheme} {credentials.credentials}"
    return resolve_current_user_from_authorization_header(header_value)


def get_current_user_from_websocket(websocket: WebSocket) -> CurrentUser:
    return resolve_current_user_from_authorization_header(websocket.headers.get("authorization"))
