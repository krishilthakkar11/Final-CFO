from fastapi import Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from app.core.db import get_db
from app.models.user import User
from app.services.auth_service import decode_access_token
from typing import Annotated

async def get_current_user(request: Request, db: Annotated[Session, Depends(get_db)]) -> User:
    """
    Extracts the JWT token from the httpOnly session cookie and validates the user.
    """
    token = request.cookies.get("cfo_session")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Not authenticated"
        )
    
    payload = decode_access_token(token)
    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired or invalid"
        )
    
    username: str = payload.get("sub")
    if not username:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials payload"
        )
        
    user = db.query(User).filter(User.username == username, User.is_active == True).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found or deactivated"
        )
        
    # Check if the token has been invalidated (e.g., password changed/reset)
    token_version = payload.get("token_version")
    if token_version is None or token_version != user.token_version:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session invalidated. Please log in again."
        )
        
    return user

async def get_current_admin(current_user: Annotated[User, Depends(get_current_user)]) -> User:
    """
    Validates that the current active user has admin privileges.
    """
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions"
        )
    return current_user
