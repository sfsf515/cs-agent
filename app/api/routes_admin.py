from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.services.auth import authenticate, create_token, require_admin

router = APIRouter(prefix="/auth", tags=["auth"])


class TokenRequest(BaseModel):
    username: str
    password: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"


@router.post("/token", response_model=TokenResponse)
def issue_token(payload: TokenRequest) -> TokenResponse:
    claims = authenticate(payload.username, payload.password)
    if claims is None:
        raise HTTPException(status_code=401, detail="invalid credentials")
    return TokenResponse(access_token=create_token(claims))


@router.get("/me")
def me(user: dict = Depends(require_admin)) -> dict:
    return user