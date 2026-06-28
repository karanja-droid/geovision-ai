from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional

security = HTTPBearer(auto_error=False)

# Very simple demo "auth" for Phase 0.
# Replace with real FastAPI Users / JWT / OAuth in Phase 4 per DEVELOPMENT_LOOP.md.

def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> str:
    if credentials is None:
        return "demo-user"  # unauthenticated demo mode for MVP
    # In real: validate token, return user id or object
    if credentials.credentials != "demo-token":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid demo token (use 'demo-token' or omit for demo mode)"
        )
    return "demo-user"
