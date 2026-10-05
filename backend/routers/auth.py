"""
Auth Router — Real authentication using Supabase.
Tokens are verified with Supabase.
"""

from fastapi import APIRouter, HTTPException, Depends, Header
from pydantic import BaseModel, EmailStr
import os
import httpx
from typing import Optional
from dotenv import load_dotenv

load_dotenv()

router = APIRouter()

SUPABASE_URL = os.getenv("SUPABASE_URL", "")
SUPABASE_ANON_KEY = os.getenv("SUPABASE_ANON_KEY", "")
SUPABASE_SERVICE_KEY = os.getenv("SUPABASE_SERVICE_KEY", "")


class LoginRequest(BaseModel):
    email: str
    password: str


class SignupRequest(BaseModel):
    name: str
    email: str
    password: str


def _check_supabase_config():
    """Verify Supabase is configured."""
    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        raise HTTPException(
            status_code=503,
            detail={
                "code": "AUTH_UNAVAILABLE",
                "message": "Authentication service is not configured. Set SUPABASE_URL and SUPABASE_ANON_KEY."
            }
        )


async def get_current_user(authorization: Optional[str] = Header(None)) -> dict:
    """
    Verify JWT token with Supabase and return user info.
    Use as a dependency for protected endpoints.
    """
    if not authorization:
        raise HTTPException(status_code=401, detail={"code": "MISSING_TOKEN", "message": "Authorization header required."})

    if not authorization.startswith("Bearer "):
        raise HTTPException(401, detail={"code": "INVALID_TOKEN", "message": "Bearer token required."})
    token = authorization[7:].strip()
    if not token:
        raise HTTPException(status_code=401, detail={"code": "INVALID_TOKEN", "message": "Invalid authorization token."})

    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        raise HTTPException(status_code=503, detail={"code": "AUTH_UNAVAILABLE", "message": "Auth service not configured."})

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.get(
                f"{SUPABASE_URL}/auth/v1/user",
                headers={
                    "apikey": SUPABASE_ANON_KEY,
                    "Authorization": f"Bearer {token}",
                },
                timeout=10.0,
            )

        if resp.status_code == 200:
            user_data = resp.json()
            if not user_data.get("id"):
                raise HTTPException(401, detail={"code": "INVALID_USER", "message": "Invalid session."})
            return {
                "id": user_data.get("id"),
                "email": user_data.get("email"),
                "role": user_data.get("app_metadata", {}).get("role", "user"),
                "user_metadata": user_data.get("user_metadata", {}),
            }
        elif resp.status_code >= 500:
            raise HTTPException(status_code=503, detail={"code": "AUTH_UNAVAILABLE", "message": "Authentication provider unavailable."})
        else:
            raise HTTPException(status_code=401, detail={"code": "TOKEN_INVALID", "message": "Token verification failed."})

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=503, detail={"code": "AUTH_ERROR", "message": "Authentication verification error."})


@router.post("/signup")
async def signup(req: SignupRequest):
    """Register a new user via Supabase Auth."""
    _check_supabase_config()

    if len(req.password) < 6:
        raise HTTPException(status_code=400, detail={"code": "WEAK_PASSWORD", "message": "Password must be at least 6 characters."})

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{SUPABASE_URL}/auth/v1/signup",
                json={
                    "email": req.email,
                    "password": req.password,
                    "data": {"name": req.name},
                },
                headers={
                    "apikey": SUPABASE_ANON_KEY,
                    "Content-Type": "application/json",
                },
                timeout=15.0,
            )

        body = resp.json()

        if resp.status_code in (200, 201):
            user = body.get("user", body)
            session = body if body.get("access_token") else body.get("session")
            return {
                "success": True,
                "message": "Account created successfully.",
                "user": {
                    "id": user.get("id"),
                    "email": user.get("email"),
                    "name": req.name,
                },
                "session": {
                    "access_token": session.get("access_token") if session else None,
                    "refresh_token": session.get("refresh_token") if session else None,
                    "expires_in": session.get("expires_in") if session else None,
                } if session else None,
            }
        elif resp.status_code == 422 or "already registered" in str(body).lower():
            raise HTTPException(status_code=409, detail={"code": "USER_EXISTS", "message": "A user with this email already exists."})
        else:
            msg = body.get("msg") or body.get("message") or body.get("error_description") or "Signup failed."
            raise HTTPException(status_code=400, detail={"code": "SIGNUP_FAILED", "message": str(msg)})

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail={"code": "SIGNUP_ERROR", "message": "An error occurred during signup."})


@router.post("/login")
async def login(req: LoginRequest):
    """Authenticate user via Supabase Auth."""
    _check_supabase_config()

    if not req.email or not req.password:
        raise HTTPException(status_code=400, detail={"code": "MISSING_CREDENTIALS", "message": "Email and password are required."})

    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                f"{SUPABASE_URL}/auth/v1/token?grant_type=password",
                json={
                    "email": req.email,
                    "password": req.password,
                },
                headers={
                    "apikey": SUPABASE_ANON_KEY,
                    "Content-Type": "application/json",
                },
                timeout=15.0,
            )

        body = resp.json()

        if resp.status_code == 200:
            user = body.get("user", {})
            return {
                "success": True,
                "token": body.get("access_token"),
                "refresh_token": body.get("refresh_token"),
                "expires_in": body.get("expires_in"),
                "user": {
                    "id": user.get("id"),
                    "email": user.get("email"),
                    "name": user.get("user_metadata", {}).get("name", ""),
                    "role": user.get("role", "user"),
                },
            }
        elif resp.status_code == 400:
            raise HTTPException(status_code=401, detail={"code": "INVALID_CREDENTIALS", "message": "Invalid email or password."})
        else:
            raise HTTPException(status_code=401, detail={"code": "LOGIN_FAILED", "message": "Authentication failed."})

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail={"code": "LOGIN_ERROR", "message": "An error occurred during login."})


@router.get("/me")
async def get_me(user: dict = Depends(get_current_user)):
    """Get current authenticated user info."""
    return {"success": True, "user": user}


@router.post("/logout")
async def logout(user=Depends(get_current_user), authorization: str = Header(...)):
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            response = await client.post(f"{SUPABASE_URL}/auth/v1/logout", headers={"apikey": SUPABASE_ANON_KEY, "Authorization": authorization})
        if response.status_code not in (200, 204):
            raise HTTPException(503, {"code": "LOGOUT_FAILED", "message": "Session revocation could not be confirmed."})
    except httpx.HTTPError:
        raise HTTPException(503, {"code": "AUTH_UNAVAILABLE", "message": "Authentication provider unavailable."})
    return {"success": True}
