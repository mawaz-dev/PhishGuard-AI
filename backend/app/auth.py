"""Fail-closed static service authorization for a loopback research prototype."""
import hmac
import os
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

bearer = HTTPBearer(auto_error=False)


def identity(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
    reader = os.environ.get("PHISHGUARD_READER_TOKEN", "")
    analyst = os.environ.get("PHISHGUARD_ANALYST_TOKEN", "")
    if min(len(reader),len(analyst)) < 32 or reader == analyst:
        raise HTTPException(503,"Service credentials are not configured.")
    if credentials is None:
        raise HTTPException(401,"Authentication required.",headers={"WWW-Authenticate":"Bearer"})
    value = credentials.credentials.encode()
    # Both comparisons run to avoid role-dependent short-circuit timing.
    is_reader = hmac.compare_digest(value,reader.encode())
    is_analyst = hmac.compare_digest(value,analyst.encode())
    if is_analyst:
        return "analyst"
    if is_reader:
        return "reader"
    raise HTTPException(401,"Authentication required.",headers={"WWW-Authenticate":"Bearer"})


def analyst_only(role: str = Depends(identity)):
    if role != "analyst":
        raise HTTPException(403,"Analyst scope required.")
    return role
