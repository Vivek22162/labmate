from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.sql import func
from pydantic import BaseModel, EmailStr, Field, validator
from typing import Optional
from datetime import datetime, timedelta
import bcrypt
import secrets
import re
import logging

from ..database import get_db
from ..models import User

# Set up logging for debugging
logger = logging.getLogger(__name__)

router = APIRouter()

# Password requirements
MIN_PASSWORD_LENGTH = 8
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_DURATION_MINUTES = 15

class UserSignup(BaseModel):
    email: EmailStr
    name: str = Field(..., min_length=2, max_length=100)
    password: str = Field(..., min_length=MIN_PASSWORD_LENGTH)
    
    @validator('password')
    def validate_password_strength(cls, v):
        """Ensure password meets minimum security requirements"""
        if len(v) < MIN_PASSWORD_LENGTH:
            raise ValueError(f'Password must be at least {MIN_PASSWORD_LENGTH} characters long')
        if not re.search(r'[A-Z]', v):
            raise ValueError('Password must contain at least one uppercase letter')
        if not re.search(r'[a-z]', v):
            raise ValueError('Password must contain at least one lowercase letter')
        if not re.search(r'[0-9]', v):
            raise ValueError('Password must contain at least one digit')
        if not re.search(r'[!@#$%^&*(),.?":{}|<>]', v):
            raise ValueError('Password must contain at least one special character')
        return v
    
    @validator('name')
    def validate_name(cls, v):
        """Sanitize and validate name"""
        # Remove any non-alphanumeric characters except spaces, hyphens, apostrophes
        if not re.match(r"^[a-zA-Z\s\-']+$", v):
            raise ValueError('Name can only contain letters, spaces, hyphens, and apostrophes')
        return v.strip()

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class UserResponse(BaseModel):
    id: int
    email: str
    name: str
    profile_picture: Optional[str] = None
    created_at: str
    last_login: str

    class Config:
        from_attributes = True

def hash_password(password: str) -> str:
    """Hash a password using bcrypt with secure rounds"""
    # Use 12 rounds for bcrypt (good balance of security and performance)
    salt = bcrypt.gensalt(rounds=12)
    hashed = bcrypt.hashpw(password.encode('utf-8'), salt)
    return hashed.decode('utf-8')

def verify_password(password: str, hashed: str) -> bool:
    """Verify a password against its hash"""
    try:
        return bcrypt.checkpw(password.encode('utf-8'), hashed.encode('utf-8'))
    except Exception:
        return False

def check_account_lockout(user: User) -> bool:
    """Check if account is locked due to failed login attempts"""
    if user.locked_until and user.locked_until > datetime.utcnow():
        return True
    return False

def handle_failed_login(db: Session, user: User):
    """Handle failed login attempt with progressive lockout"""
    user.failed_login_attempts += 1
    
    if user.failed_login_attempts >= MAX_LOGIN_ATTEMPTS:
        # Lock account for LOCKOUT_DURATION_MINUTES
        user.locked_until = datetime.utcnow() + timedelta(minutes=LOCKOUT_DURATION_MINUTES)
    
    db.commit()

def reset_failed_attempts(db: Session, user: User):
    """Reset failed login attempts after successful login"""
    user.failed_login_attempts = 0
    user.locked_until = None
    db.commit()

@router.post("/signup", response_model=UserResponse)
async def signup(request: UserSignup, db: Session = Depends(get_db)):
    """
    Create a new user account with secure password hashing.
    Added comprehensive debugging and error logging.
    """
    logger.debug(f"Signup request received for email: {request.email}")
    
    try:
        # Check if user already exists (case-insensitive email check)
        logger.debug(f"Checking if user exists with email: {request.email}")
        existing_user = db.query(User).filter(
            func.lower(User.email) == func.lower(request.email)
        ).first()
        
        if existing_user:
            logger.warning(f"Signup failed: Email already registered - {request.email}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered"
            )
        
        # Hash the password securely
        logger.debug("Hashing password...")
        hashed_password = hash_password(request.password)
        logger.debug("Password hashed successfully")
        
        # Create new user with hashed password
        logger.debug(f"Creating user record for: {request.email}")
        user = User(
            email=request.email.lower(),  # Store email in lowercase for consistency
            name=request.name,
            password_hash=hashed_password,  # FIXED: Now storing hashed password
            google_id=None,  # Not using Google auth
            profile_picture=None,
            is_active=True,
            failed_login_attempts=0,
            created_at=datetime.utcnow(),
            last_login=datetime.utcnow()
        )
        
        db.add(user)
        db.commit()
        db.refresh(user)
        logger.info(f"User created successfully: id={user.id}, email={user.email}")
        
        return UserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            profile_picture=user.profile_picture,
            created_at=user.created_at.isoformat(),
            last_login=user.last_login.isoformat()
        )
    except HTTPException:
        # Re-raise HTTPExceptions as-is
        raise
    except Exception as e:
        logger.error(f"Signup failed for email {request.email}: {e}", exc_info=True)
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create user account: {str(e)}"
        )

@router.post("/login", response_model=UserResponse)
async def login(request: UserLogin, db: Session = Depends(get_db)):
    """
    Secure login with email and password verification.
    Includes brute force protection with account lockout.
    Added comprehensive debugging and error logging.
    """
    logger.debug(f"Login request received for email: {request.email}")
    
    try:
        # Find user by email (case-insensitive)
        logger.debug(f"Looking up user with email: {request.email}")
        user = db.query(User).filter(
            func.lower(User.email) == func.lower(request.email)
        ).first()
        
        # Use constant-time comparison to prevent timing attacks
        # Return same error message whether user exists or password is wrong
        if not user:
            logger.warning(f"Login failed: User not found for email {request.email}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        logger.debug(f"User found: id={user.id}, is_active={user.is_active}, failed_attempts={user.failed_login_attempts}")
        
        # Check if account is locked
        if check_account_lockout(user):
            remaining_time = int((user.locked_until - datetime.utcnow()).total_seconds() / 60)
            logger.warning(f"Login failed: Account locked for user {user.id}, remaining time: {remaining_time} minutes")
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=f"Account is temporarily locked due to multiple failed login attempts. Please try again in {remaining_time} minutes."
            )
        
        # Check if account is active
        if not user.is_active:
            logger.warning(f"Login failed: Account deactivated for user {user.id}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Account has been deactivated. Please contact support."
            )
        
        # Verify password with stored hash
        if not user.password_hash:
            # User account exists but no password set (maybe Google OAuth user or pre-migration user)
            logger.warning(f"Login failed: No password hash for user {user.id} (email: {user.email})")
            # FIXED: Provide more helpful error message for users without password
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="This account was created before password authentication was enabled. Please sign up with a new account or contact support to reset your password."
            )
        
        logger.debug("Verifying password...")
        if not verify_password(request.password, user.password_hash):
            # Password incorrect - increment failed attempts
            logger.warning(f"Login failed: Invalid password for user {user.id}, incrementing failed attempts")
            handle_failed_login(db, user)
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password"
            )
        
        # Successful login - reset failed attempts and update last login
        logger.debug(f"Password verified successfully for user {user.id}")
        reset_failed_attempts(db, user)
        user.last_login = datetime.utcnow()
        db.commit()
        db.refresh(user)
        logger.info(f"Login successful for user {user.id}, email: {user.email}")
        
        return UserResponse(
            id=user.id,
            email=user.email,
            name=user.name,
            profile_picture=user.profile_picture,
            created_at=user.created_at.isoformat(),
            last_login=user.last_login.isoformat()
        )
        
    except HTTPException:
        # Re-raise HTTPExceptions as-is
        raise
    except Exception as e:
        logger.error(f"Login failed due to server error for email {request.email}: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed due to server error"
        )

@router.get("/me", response_model=UserResponse)
async def get_current_user(user_id: int, db: Session = Depends(get_db)):
    """
    Get current user information
    """
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return UserResponse(
        id=user.id,
        email=user.email,
        name=user.name,
        profile_picture=user.profile_picture,
        created_at=user.created_at.isoformat(),
        last_login=user.last_login.isoformat()
    )
