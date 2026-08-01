from pydantic import BaseModel


class UserPublic(BaseModel):
    # Public user response schema. Password is never included.
    id: int
    full_name: str | None = None
    email: str
    phone_number: str | None = None
    address: str | None = None
    postal_code: str | None = None
    is_admin: bool

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    full_name: str | None = None
    phone_number: str | None = None
    address: str | None = None
    postal_code: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    is_admin: bool
