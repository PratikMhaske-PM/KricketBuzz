from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token, hash_password, verify_password
from app.models.prediction import Prediction, PredictionStatus
from app.models.user import User, UserRole
from app.schemas.auth import AuthResponse, LoginRequest, SignupRequest, UserOut


async def signup_user(db: AsyncSession, payload: SignupRequest) -> AuthResponse:
    """
    Register a new user.
    SECURITY: Role is ALWAYS forced to FAN server-side, ignoring any untrusted client fields.
    """
    normalized_email = payload.email.lower().strip()
    normalized_username = payload.username.strip()

    existing = await db.execute(
        select(User).where(
            (func.lower(User.email) == normalized_email)
            | (func.lower(User.username) == normalized_username.lower())
        )
    )
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with that email or username already exists.",
        )

    user = User(
        username=normalized_username,
        email=normalized_email,
        password_hash=hash_password(payload.password),
        role=UserRole.FAN,
    )
    db.add(user)
    await db.commit()
    await db.refresh(user)

    token = create_access_token(
        subject=str(user.id),
        role=user.role.value,
        username=user.username,
    )
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


async def login_user(db: AsyncSession, payload: LoginRequest) -> AuthResponse:
    normalized_email = payload.email.lower().strip()
    result = await db.execute(select(User).where(func.lower(User.email) == normalized_email))
    user = result.scalar_one_or_none()

    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This account has been deactivated.",
        )

    token = create_access_token(
        subject=str(user.id),
        role=user.role.value,
        username=user.username,
    )
    return AuthResponse(access_token=token, user=UserOut.model_validate(user))


async def get_user_profile(db: AsyncSession, user: User) -> dict:
    result = await db.execute(
        select(Prediction)
        .where(Prediction.user_id == user.id)
        .order_by(Prediction.created_at.desc())
        .limit(20)
    )
    recent = list(result.scalars().all())

    count_res = await db.execute(
        select(Prediction).where(Prediction.user_id == user.id)
    )
    all_preds = list(count_res.scalars().all())
    settled = [p for p in all_preds if p.status == PredictionStatus.SETTLED]
    exact = sum(1 for p in settled if p.points_awarded == 10)
    adjacent = sum(1 for p in settled if p.points_awarded == 3)
    accuracy = round((exact / len(settled)) * 100, 1) if settled else 0.0

    return {
        "user": UserOut.model_validate(user),
        "total_predictions": len(all_preds),
        "settled_predictions": len(settled),
        "exact_hits": exact,
        "adjacent_hits": adjacent,
        "accuracy_pct": accuracy,
        "recent_predictions": [
            {
                "id": str(p.id),
                "match_id": p.match_id,
                "innings_number": p.innings_number,
                "over_number": p.over_number,
                "bucket": p.bucket,
                "actual_runs": p.actual_runs,
                "actual_bucket": p.actual_bucket,
                "points_awarded": p.points_awarded,
                "status": p.status.value,
                "created_at": p.created_at.isoformat(),
            }
            for p in recent
        ],
    }


async def ensure_seed_admin(db: AsyncSession) -> None:
    """Create the initial ADMIN account from environment configuration if missing."""
    admin_email = settings.ADMIN_EMAIL.lower().strip()
    existing = await db.execute(select(User).where(func.lower(User.email) == admin_email))
    if existing.scalar_one_or_none() is not None:
        return

    admin = User(
        username=settings.ADMIN_USERNAME,
        email=admin_email,
        password_hash=hash_password(settings.ADMIN_PASSWORD),
        role=UserRole.ADMIN,
    )
    db.add(admin)
    await db.commit()
