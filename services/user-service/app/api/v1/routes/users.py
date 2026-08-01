## User endpoints for authenticated users.
## - View own profile.
## - Complete/update profile fields.
## - Change password.
## - Delete account.

from fastapi import APIRouter, Depends, Form, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.session import get_db
from app.schemas.user import UserPublic, UserUpdate
from app.services.users import update_profile, update_password, delete_user
from app.models.user import User
from app.core.security import verify_password

router = APIRouter(prefix="/users", tags=["users"])


@router.get("/me", response_model=UserPublic)
def get_me(current_user: User = Depends(get_current_user)):
    # Return information of the currently logged-in user.
    return current_user

@router.put("/me", response_model=UserPublic)
def update_me(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),

    # Inputs are received as Form fields (not JSON).
    full_name: str | None = Form(None),
    phone_number: str | None = Form(None),
    address: str | None = Form(None),
    postal_code: str | None = Form(None),
):
    # Complete/update profile fields using form data.
    updated = update_profile(
        db,
        user=current_user,
        full_name=full_name,
        phone_number=phone_number,
        address=address,
        postal_code=postal_code,
    )
    return updated


def check_user_password(user: User, plain_password: str) -> bool:
    # Check whether the provided password matches the user's hashed password.
    return verify_password(plain_password, user.password)

@router.put("/me/password")
def change_password(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),

    old_password: str = Form(...),
    new_password: str = Form(...),
):
    # Change password:
    # - old_password must be correct.
    # - new_password must be at least 8 characters.
    # 1) Validate new password length.
    if len(new_password) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The new password must be at least 8 characters long.",
        )

    # 2) Verify old password.
    if not check_user_password(current_user, old_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Current password is incorrect.",
        )

    # 3) Apply change.
    update_password(db, user=current_user, new_password=new_password)
    return {"message": "Password changed successfully."}

@router.delete("/me")
def delete_me(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Delete the account of the currently logged-in user.
    delete_user(db, user=current_user)
    return {"message": "Your account has been deleted."}

