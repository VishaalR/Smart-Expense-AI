import logging
from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.database.models import User
from app.schemas.auth import UserRegister, UserLogin, Token, UserResponse
from app.core.security import hash_password, verify_password, create_access_token
from app.routers.deps import get_current_user

try:
    from slowapi import Limiter
    from slowapi.util import get_remote_address
    limiter = Limiter(key_func=get_remote_address)
    _slowapi_available = True
except ImportError:
    limiter = None
    _slowapi_available = False

logger = logging.getLogger("smartexpenseai.auth")
router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def _apply_limit(limit_str: str):
    """Decorator factory — applies slowapi rate limit if available, else no-op."""
    def decorator(func):
        if _slowapi_available and limiter:
            return limiter.limit(limit_str)(func)
        return func
    return decorator


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
@_apply_limit("10/minute")
def register_user(request: Request, user_in: UserRegister, db: Session = Depends(get_db)):
    """Registers a new user account. Rate-limited to 10 requests/minute per IP."""
    existing = db.query(User).filter(User.email == user_in.email.lower().strip()).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User with this email already exists"
        )

    if len(user_in.password.strip()) < 8:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Password must be at least 8 characters long"
        )

    user = User(
        name=user_in.name.strip(),
        email=user_in.email.lower().strip(),
        password_hash=hash_password(user_in.password)
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    logger.info(f"New user registered: {user.email}")
    return user


@router.post("/login", response_model=Token)
@_apply_limit("20/minute")
def login_user(request: Request, credentials: UserLogin, db: Session = Depends(get_db)):
    """Authenticates user and returns JWT access token. Rate-limited to 20/minute per IP."""
    user = db.query(User).filter(User.email == credentials.email.lower().strip()).first()
    if not user or not verify_password(credentials.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"}
        )

    token = create_access_token(data={"sub": str(user.id), "email": user.email})
    logger.info(f"User login: {user.email}")
    return Token(
        access_token=token,
        token_type="bearer",
        user=UserResponse.model_validate(user)
    )


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)):
    """Returns profile details of currently logged-in user."""
    return current_user
