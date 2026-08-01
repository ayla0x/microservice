## Auth endpoints.
## - Register: show form (GET) and submit (POST) with email and password only.
## - Login: email and password only, issuing a 30-minute JWT access token.
##
## Validation:
## - Email must have a valid format.
## - Email must be unique.
## - Password length must be >= 8.

from fastapi import APIRouter, Depends, Form, HTTPException, status
from sqlalchemy.orm import Session
from email_validator import validate_email, EmailNotValidError

from app.db.session import get_db
from app.services.users import create_user, get_user_by_email, authenticate_user
from app.core.security import create_access_token
from app.schemas.user import TokenResponse

router = APIRouter(tags=["auth"])

@router.post("/register")
def register(
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    '''
        - Register user:
        - Only email and password are received.
        - Password is stored as a hash.
    '''
    # 1) Validate email format.
    try:
        normalized = validate_email(email)
        email = normalized.email
    except EmailNotValidError:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid email format.",
        )

    # 2) Validate password length.
    if len(password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password length must be at least 8 characters.",
        )

    # 3) Ensure email is not already registered.
    if get_user_by_email(db, email) is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This email is already registered.",
        )

    user = create_user(db, email=email, password=password)

    return {"message": "Registration completed successfully.", "user_id": user.id}


@router.post("/login", response_model=TokenResponse)
def login(
    email: str = Form(...),
    password: str = Form(...),
    db: Session = Depends(get_db),
):
    '''
        Login:
        - On success, issues a JWT access token valid for 30 minutes.
        - Token claims include is_admin and token_type.
    '''

    user = authenticate_user(db, email=email, password=password)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    token = create_access_token(subject=str(user.id), is_admin=user.is_admin)

    return TokenResponse(
        access_token=token,
        expires_in=30 * 60,
        is_admin=user.is_admin,
    )
