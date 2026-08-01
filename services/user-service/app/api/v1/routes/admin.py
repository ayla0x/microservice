## Admin-only endpoints.
## - View all users.
## - Delete a user by user_id.
##
## These endpoints only work when the token belongs to an admin user.

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import require_admin
from app.db.session import get_db
from app.schemas.user import UserPublic
from app.services.users import delete_user_by_id, list_users
from app.models.user import User

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/users", response_model=list[UserPublic])
def admin_list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    # List all users (admin only).
    return list_users(db)


@router.delete("/users/{user_id}")
def admin_delete_user(
    user_id: int,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
):
    # Delete a user by user_id (admin only).
    ok = delete_user_by_id(db, user_id=user_id)
    if not ok:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found.",
        )
    return {"message": "User deleted successfully."}
