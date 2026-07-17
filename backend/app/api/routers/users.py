from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Annotated, List
import uuid
from app.core.db import get_db
from app.models.user import User
from app.models.company import Company
from app.models.user_company import UserCompanyAssociation
from app.api.deps import get_current_admin
from app.services.auth_service import get_password_hash

router = APIRouter(dependencies=[Depends(get_current_admin)])

class UserCreate(BaseModel):
    username: str
    email: EmailStr
    password: str
    role: str = "viewer"

class UserOut(BaseModel):
    user_id: uuid.UUID
    username: str
    email: str
    role: str
    is_active: bool
    is_super_admin: bool

    class Config:
        from_attributes = True

class UserCompaniesUpdate(BaseModel):
    company_ids: List[uuid.UUID]

class CompanyOut(BaseModel):
    company_id: uuid.UUID
    name: str

    class Config:
        from_attributes = True

@router.get("/", response_model=List[UserOut])
async def list_users(db: Annotated[Session, Depends(get_db)]):
    """
    Lists all users in the system. Protected: Admin only.
    """
    return db.query(User).all()

@router.post("/", response_model=UserOut, status_code=status.HTTP_201_CREATED)
async def create_user(payload: UserCreate, db: Annotated[Session, Depends(get_db)]):
    """
    Creates a new user account with hashed password. Protected: Admin only.
    """
    # Check if username or email already exists
    existing = db.query(User).filter(
        (User.username == payload.username) | (User.email == payload.email)
    ).first()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username or email already registered"
        )
    
    hashed_pwd = get_password_hash(payload.password)
    
    new_user = User(
        username=payload.username,
        email=payload.email,
        hashed_password=hashed_pwd,
        role=payload.role
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user

@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_user(
    user_id: uuid.UUID,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[User, Depends(get_current_admin)]
):
    """
    Soft-deletes a user account by setting is_active = False.
    Protected: Only Super-Admin can delete/deactivate other Admins.
    Normal Admins can only delete Viewers.
    """
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    # Only Super-Admin can delete admin accounts
    if user.role == "admin" and not current_user.is_super_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only the Main Administrator can deactivate other admin accounts."
        )
        
    user.is_active = False
    db.commit()
    return None

@router.post("/{user_id}/companies", status_code=status.HTTP_200_OK)
async def update_user_companies(
    user_id: uuid.UUID,
    payload: UserCompaniesUpdate,
    db: Annotated[Session, Depends(get_db)]
):
    """
    Updates the list of companies associated with a specific user. Protected: Admin only.
    """
    user = db.query(User).filter(User.user_id == user_id, User.is_active == True).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found or inactive"
        )
    
    # Remove existing associations
    db.query(UserCompanyAssociation).filter(UserCompanyAssociation.user_id == user_id).delete()
    
    # Add new associations
    for comp_id in payload.company_ids:
        # Validate that the company actually exists
        comp_exists = db.query(Company).filter(Company.company_id == comp_id).first()
        if not comp_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Company with ID {comp_id} does not exist"
            )
            
        assoc = UserCompanyAssociation(user_id=user_id, company_id=comp_id)
        db.add(assoc)
        
    db.commit()
    return {"message": "User company associations updated successfully"}

@router.get("/{user_id}/companies", response_model=List[CompanyOut])
async def get_user_companies(user_id: uuid.UUID, db: Annotated[Session, Depends(get_db)]):
    """
    Retrieves all companies currently associated with a specific user. Protected: Admin only.
    """
    user = db.query(User).filter(User.user_id == user_id, User.is_active == True).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found or inactive"
        )
    
    # Query companies associated with the user
    companies = db.query(Company).join(
        UserCompanyAssociation,
        Company.company_id == UserCompanyAssociation.company_id
    ).filter(UserCompanyAssociation.user_id == user_id).all()
    
    return companies
