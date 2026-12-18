from pydantic import BaseModel, EmailStr, Field


class LoginRequest(BaseModel):
    email: EmailStr
    password: str
    totp_code: str | None = None


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class CurrentUser(BaseModel):
    id: int
    email: EmailStr
    display_name: str
    role: str
    allowed_pages: list[str] = []
    can_view_financial: bool = False


class UserCreate(BaseModel):
    email: EmailStr
    display_name: str
    password: str = Field(min_length=8)
    role: str = "analyst"