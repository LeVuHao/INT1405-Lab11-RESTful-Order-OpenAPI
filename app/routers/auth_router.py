"""
Authentication Router
"""

from fastapi import APIRouter, Depends, HTTPException, status
from app.auth import create_access_token, get_current_user, verify_credentials
from app.models import LoginRequest, TokenResponse

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Obtain JWT Bearer Token",
    description="Authenticate with username and password to receive a signed JWT Bearer Token.",
    responses={
        200: {"description": "Authentication successful, JWT token returned."},
        401: {"description": "Invalid credentials supplied."},
    },
)
def login(credentials: LoginRequest):
    if not verify_credentials(credentials.username, credentials.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password. Check documentation for valid demo accounts.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(data={"sub": credentials.username})
    return TokenResponse(
        access_token=token,
        token_type="Bearer",
        username=credentials.username,
    )


@router.get(
    "/me",
    summary="Get current user profile",
    description="Verify token and return current authenticated user claims.",
    responses={
        200: {"description": "Authenticated user claims returned."},
        401: {"description": "Unauthorized - Missing or invalid Bearer token."},
    },
)
def get_profile(current_user: dict = Depends(get_current_user)):
    return {
        "username": current_user.get("sub"),
        "authenticated": True,
        "token_claims": current_user,
    }

