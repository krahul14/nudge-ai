from datetime import datetime, timezone
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm

from app.core.database import get_database
from app.core.security import (
    create_access_token,
    get_current_user,
    get_password_hash,
    verify_password,
)
from app.models.schemas import Token, UserCreate, UserOut

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(payload: UserCreate):
    db = get_database()
    existing = await db.users.find_one({"email": payload.email.lower()})
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    now = datetime.now(timezone.utc)
    user_doc = {
        "name": payload.name,
        "email": payload.email.lower(),
        "password_hash": get_password_hash(payload.password),
        "created_at": now,
    }
    res = await db.users.insert_one(user_doc)
    user_id = str(res.inserted_id)
    token = create_access_token(data={"sub": user_id})

    return Token(
        access_token=token,
        user=UserOut(id=user_id, name=payload.name, email=user_doc["email"], created_at=now),
    )


@router.post("/login", response_model=Token)
async def login(form_data: OAuth2PasswordRequestForm = Depends()):
    db = get_database()
    user = await db.users.find_one({"email": form_data.username.lower()})
    if not user or not verify_password(form_data.password, user["password_hash"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )

    user_id = str(user["_id"])
    token = create_access_token(data={"sub": user_id})
    return Token(
        access_token=token,
        user=UserOut(
            id=user_id,
            name=user["name"],
            email=user["email"],
            created_at=user["created_at"],
        ),
    )


@router.get("/me", response_model=UserOut)
async def me(current_user: dict = Depends(get_current_user)):
    return UserOut(
        id=current_user["id"],
        name=current_user["name"],
        email=current_user["email"],
        created_at=current_user["created_at"],
    )


@router.post("/guest", response_model=Token, status_code=status.HTTP_201_CREATED)
async def guest_login():
    db = get_database()
    now = datetime.now(timezone.utc)
    guest_id = uuid.uuid4().hex[:8]
    email = f"guest_{guest_id}@nudge.local"
    user_doc = {
        "name": "Guest",
        "email": email,
        "password_hash": get_password_hash(uuid.uuid4().hex),
        "is_guest": True,
        "created_at": now,
    }
    res = await db.users.insert_one(user_doc)
    user_id = str(res.inserted_id)
    token = create_access_token(data={"sub": user_id})

    return Token(
        access_token=token,
        user=UserOut(id=user_id, name="Guest", email=email, created_at=now),
    )
