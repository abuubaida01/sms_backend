from __future__ import annotations
from app.account.models import User
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete
from fastapi import HTTPException, status, BackgroundTasks
from app.account import schemas as sc
from app.account import utils as utl
from app.common.enums import UserTypes, VerificationTokenType
from pydantic import EmailStr
from app.account.models import VerificationToken
import random, string 
from datetime import datetime, timedelta, timezone
from app.common import utils as comm_utils

TOKEN_EXPIRY_MINUTES: dict[VerificationTokenType, int] = {
    VerificationTokenType.email_verification: 60 * 24,  # 24 hours
    VerificationTokenType.password_reset:     15,        # 15 minutes
    VerificationTokenType.email_change:       60,        # 1 hour
    VerificationTokenType.two_factor_auth:    10,        # 10 minutes
    VerificationTokenType.magic_link:         60,        # 1 hour
}

TOKEN_LENGTH = 6


def _generate_raw_token() -> str:
    """4 digits + 2 uppercase letters, shuffled. e.g. '3K9A2M'"""
    digits  = random.choices(string.digits,         k=4)
    letters = random.choices(string.ascii_uppercase, k=2)
    combined = digits + letters
    random.shuffle(combined)
    return "".join(combined)


async def create_verification_token(
    db: AsyncSession,
    user_id: int,
    token_type: VerificationTokenType,
  ) -> str:
    """
      Deletes any existing token for this user+type,
      stores plaintext token, returns it to send to user.
    """
    raw_token = _generate_raw_token()
    expiry    = TOKEN_EXPIRY_MINUTES[token_type]

    # Delete old token for this user+type (enforces one active token at a time)
    await db.execute(
        delete(VerificationToken).where(
            VerificationToken.user_id    == user_id,
            VerificationToken.token_type == token_type,
        )
    )

    db.add(VerificationToken(
        user_id    = user_id,
        token_type = token_type,
        token      = raw_token,                                              # plaintext
        expires_at = datetime.now(timezone.utc) + timedelta(minutes=expiry),
    ))

    await db.commit()
    return raw_token



async def verify_token_and_get_user_id(
    db: AsyncSession,
    token: str,
    token_type: VerificationTokenType,
  ) -> int | None:
    """
    Returns user_id if token is valid, otherwise None.
    Marks token as used on success.
    """
    result = await db.execute(
        select(VerificationToken).where(
            VerificationToken.token      == token.upper(),  # normalize input
            VerificationToken.token_type == token_type,
            VerificationToken.is_used    == False,          # noqa: E712
        )
    )
    record = result.scalar_one_or_none()

    if not record or not record.is_valid:
        return None

    record.mark_used()
    await db.commit()
    return record.user_id


def resolve_user_type(type: str) -> UserTypes:
    mapping = {
        "school_admin":  UserTypes.school_admin,
        "school_owner":  UserTypes.school_owner,
        "normal":        UserTypes.normal,
        "teacher":       UserTypes.teacher,
        "student":       UserTypes.student,
    }
    return mapping.get(type, UserTypes.normal)


async def create_user(
    session: AsyncSession,
    user: sc.sc.UserCreate,
    user_type: str = "normal",
  ) -> User:
    
    result = await session.execute(
        select(User).where(User.email == user.email)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    resolved_type = resolve_user_type(user_type)

    new_user = User(
        email=user.email,
        fullname=user.fullname,
        hashed_password=utl.hash_password(user.password),
        is_active=False,          # require email verification
        user_type=resolved_type,
    )
    session.add(new_user)
    await session.flush()         # ← flush not commit — get new_user.id
    await session.refresh(new_user)
    return new_user


async def authenticate_user(session: AsyncSession, user_login: sc.UserLogin):
  stmt = select(User).where(User.email == user_login.email)
  result = await session.scalars(stmt)
  user = result.first()

  if not user or not utl.verify_password(user_login.password, user.hashed_password):
    return None
  
  return user



async def email_verfication_send(session: AsyncSession, user: User, background_tasks: BackgroundTasks):
  code = await create_verification_token(session, user.id, VerificationTokenType.email_verification)
  
  print("\n token to send: ", code)

  await comm_utils.send_email(
        data=comm_utils.EmailData(
            subject="Verify your email",
            to_email=user.email,
            body={"code": code, "message": "Please verify your email address"},
            action="email_verification",
        ),
        background_tasks=background_tasks,
    )
  return {"msg": "Verification email sent"}



async def verify_email_token(session: AsyncSession, token: str):
  user_id = await verify_token_and_get_user_id(session, token, VerificationTokenType.email_verification)
  if not user_id:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token")
  
  stmt = select(User).where(User.id == user_id)
  result = await session.scalars(stmt)
  user = result.first()
  
  if not user: 
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
  
  user.is_verified = True
  user.is_active = True 

  session.add(user)
  await session.commit()
  return {"msg": "Email verified successfully"}



async def change_password(session: AsyncSession, user: User, data: sc.PasswordChangeRequest):
  if not utl.verify_password(data.old_password, user.hashed_password):
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Old password is incorrect")
  user.hashed_password = utl.hash_password(data.new_password)
  session.add(user)
  await session.commit()



async def password_reset_email_send(session: AsyncSession, data: sc.PasswordResetEmailRequest):
  user = await utl.get_user_by_email(session, data.email)
  if not user:
      raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
  token = await create_verification_token(session, user.id, VerificationTokenType.password_reset)
  link = f"http://localhost:8000/account/password-reset?token={token}"
  print(f"Reset your password: {link}")
  return {"msg": "Password reset link sent"}



async def verify_password_reset_token(session: AsyncSession, data: sc.PasswordResetRequest):
  user_id = await verify_token_and_get_user_id(session, data.token, VerificationTokenType.password_reset)
  
  if not user_id:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token")
  
  stmt = select(User).where(User.id == user_id)
  result = await session.scalars(stmt)
  user = result.first()

  if not user: 
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
  
  user.hashed_password = utl.hash_password(data.new_password)
  session.add(user)
  await session.commit()
  return {"msg": "Password reset successful"}



async def create_user_without_password(
    session: AsyncSession,
    user: sc.UserCreate,
    user_type: str = "normal",
  ) -> User:
    
    result = await session.execute(
        select(User).where(User.email == user.email)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    resolved_type = resolve_user_type(user_type)

    new_user = User(
        email=user.email,
        fullname=user.fullname,
        is_active=False,
        user_type=resolved_type,
    )
    session.add(new_user)
    await session.flush()         # ← flush not commit — get new_user.id
    await session.refresh(new_user)
    return new_user

