# Security auth router - triggered reload 4
from fastapi import APIRouter, Depends, HTTPException, status, Response, Request, BackgroundTasks
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Annotated
import uuid
import hashlib
import secrets
import datetime
from app.core.config import settings
from app.core.db import get_db
from app.models.user import User
from app.models.audit_log import AuditLog
from app.services.auth_service import verify_password, create_access_token, get_password_hash
from app.services.email_service import send_reset_email
from app.api.deps import get_current_user
from app.api.rate_limiter import login_rate_limiter, IPRateLimiter

router = APIRouter()

# Rate limiters for forgot and reset password routes
forgot_password_limiter = IPRateLimiter(max_attempts=5, window_seconds=900, message="Too many forgot password requests. Please try again in 15 minutes.")
reset_password_limiter = IPRateLimiter(max_attempts=5, window_seconds=900, message="Too many password reset attempts. Please try again in 15 minutes.")

class LoginRequest(BaseModel):
    username: str
    password: str

class ForgotPasswordRequest(BaseModel):
    email: str

class ResetPasswordRequest(BaseModel):
    token: str
    password: str

class UserResponse(BaseModel):
    user_id: uuid.UUID
    username: str
    email: str
    role: str
    is_super_admin: bool
    avatar_url: str | None = None

    class Config:
        from_attributes = True

class UpdateAvatarRequest(BaseModel):
    avatar_url: str | None = None

def get_user_avatar_url(user_id: uuid.UUID, db: Session) -> str | None:
    try:
        user = db.query(User).filter(User.user_id == user_id).first()
        if user and user.avatar_url:
            return user.avatar_url
        log = db.query(AuditLog).filter(
            AuditLog.user_id == user_id,
            AuditLog.event_type == "user_avatar_url"
        ).order_by(AuditLog.timestamp.desc()).first()
        return log.details if log and log.details else None
    except Exception:
        return None

@router.put("/profile-picture", response_model=UserResponse)
async def update_profile_picture(
    payload: UpdateAvatarRequest,
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    current_user.avatar_url = payload.avatar_url
    db.commit()
    db.refresh(current_user)
    
    resp = UserResponse.model_validate(current_user)
    resp.avatar_url = current_user.avatar_url
    return resp

@router.post("/login", response_model=UserResponse)
async def login(
    request: Request,
    response: Response,
    payload: LoginRequest,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[None, Depends(login_rate_limiter)] # Enforce rate limit per IP
):
    ip_address = request.client.host if request.client else "127.0.0.1"
    
    # Try finding the user by username or email
    user = db.query(User).filter(
        (User.username == payload.username) | (User.email == payload.username)
    ).first()
    
    if not user or not user.is_active or not verify_password(payload.password, user.hashed_password):
        # Log failed login attempt
        failed_log = AuditLog(
            user_id=user.user_id if user else None,
            event_type="login_failed",
            ip_address=ip_address,
            details=f"Failed login attempt for username/email: {payload.username}"
        )
        db.add(failed_log)
        db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )
    
    # Successful login - generate token
    token = create_access_token(data={"sub": user.username, "token_version": user.token_version})
    
    # Set httpOnly cookie
    response.set_cookie(
        key="cfo_session",
        value=token,
        httponly=True,
        secure=True,
        samesite="none",
        max_age=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60, # 24 hours in seconds (86,400s)
        path="/"
    )
    
    # Log successful login
    success_log = AuditLog(
        user_id=user.user_id,
        event_type="login_success",
        ip_address=ip_address,
        details="User logged in successfully"
    )
    db.add(success_log)
    db.commit()
    
    resp = UserResponse.model_validate(user)
    resp.avatar_url = get_user_avatar_url(user.user_id, db)
    return resp

@router.post("/logout")
async def logout(response: Response, current_user: Annotated[User, Depends(get_current_user)]):
    # Clear the session cookie
    response.delete_cookie(
        key="cfo_session",
        path="/",
        secure=True,
        samesite="none"
    )
    return {"message": "Logged out successfully"}

@router.get("/me", response_model=UserResponse)
async def read_me(
    current_user: Annotated[User, Depends(get_current_user)],
    db: Annotated[Session, Depends(get_db)]
):
    resp = UserResponse.model_validate(current_user)
    resp.avatar_url = get_user_avatar_url(current_user.user_id, db)
    return resp

@router.post("/forgot-password")
async def forgot_password(
    request: Request,
    payload: ForgotPasswordRequest,
    db: Annotated[Session, Depends(get_db)],
    background_tasks: BackgroundTasks,
    _: Annotated[None, Depends(forgot_password_limiter)]
):
    ip_address = request.client.host if request.client else "127.0.0.1"
    email_clean = payload.email.strip().lower()

    # Search user by email
    user = db.query(User).filter(User.email == email_clean, User.is_active == True).first()
    
    if not user:
        # Log attempt for non-existent/inactive email
        log = AuditLog(
            user_id=None,
            event_type="forgot_password_attempt_failed",
            ip_address=ip_address,
            details=f"Password reset requested for non-existent/inactive email: {email_clean}"
        )
        db.add(log)
        db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No registered account found with this email address."
        )
    
    # Generate raw token and store SHA-256 hash in DB
    raw_token = secrets.token_urlsafe(32)
    token_hash = hashlib.sha256(raw_token.encode()).hexdigest()
    
    user.reset_token_hash = token_hash
    user.reset_token_expires_at = datetime.datetime.utcnow() + datetime.timedelta(minutes=15)
    
    # Log request event in Audit Logs
    log = AuditLog(
        user_id=user.user_id,
        event_type="forgot_password_requested",
        ip_address=ip_address,
        details=f"Password reset link requested for email: {email_clean}"
    )
    db.add(log)
    db.commit()
    
    # Send reset email asynchronously using BackgroundTasks
    base_frontend = settings.FRONTEND_URL.rstrip('/')
    reset_link = f"{base_frontend}/reset-password?token={raw_token}"
    background_tasks.add_task(send_reset_email, to_email=user.email, username=user.username, reset_link=reset_link)

    return {"message": "Password reset link has been sent to your email."}

@router.post("/reset-password")
async def reset_password(
    request: Request,
    payload: ResetPasswordRequest,
    db: Annotated[Session, Depends(get_db)],
    _: Annotated[None, Depends(reset_password_limiter)]
):
    ip_address = request.client.host if request.client else "127.0.0.1"
    
    # Hash incoming token to match against DB
    token_hash = hashlib.sha256(payload.token.encode()).hexdigest()
    
    user = db.query(User).filter(
        User.reset_token_hash == token_hash,
        User.reset_token_expires_at > datetime.datetime.utcnow(),
        User.is_active == True
    ).first()
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired password reset token"
        )
        
    # Update password and increment token_version to invalidate existing sessions
    user.hashed_password = get_password_hash(payload.password)
    user.token_version += 1
    
    # Invalidate current reset token
    user.reset_token_hash = None
    user.reset_token_expires_at = None
    
    # Audit log entry
    log = AuditLog(
        user_id=user.user_id,
        event_type="password_reset_success",
        ip_address=ip_address,
        details="Password was successfully reset"
    )
    db.add(log)
    db.commit()
    
    return {"message": "Password has been reset successfully."}
