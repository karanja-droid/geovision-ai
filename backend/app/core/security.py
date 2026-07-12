from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from typing import Optional
import logging

security = HTTPBearer(auto_error=False)
logger = logging.getLogger("geovision.security")

# Demo auth for Phase 0/1. Replace with real JWT/OAuth in Phase 4 per DEVELOPMENT_LOOP.md.

def get_current_user(credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)) -> str:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if credentials.credentials != "demo-token":
        logger.warning("Invalid token attempt from client")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
        )
    return "demo-user"
