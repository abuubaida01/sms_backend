from app.account.models import User
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from fastapi import HTTPException, status
from app.account.schemas import PasswordChangeRequest, PasswordResetEmailRequest, PasswordResetRequest, UserCreate, UserLogin, AdminUserCreate
from app.account.utils import create_email_verification_token, create_password_reset_token, get_user_by_email, hash_password, verify_email_token_and_get_user_id, verify_password
from app.common.enums import UserTypes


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
    user: UserCreate,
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
        hashed_password=hash_password(user.password),
        is_active=False,          # require email verification
        user_type=resolved_type,
    )
    session.add(new_user)
    await session.flush()         # ← flush not commit — get new_user.id
    await session.refresh(new_user)
    return new_user


async def authenticate_user(session: AsyncSession, user_login: UserLogin):
  stmt = select(User).where(User.email == user_login.email)
  result = await session.scalars(stmt)
  user = result.first()

  if not user or not verify_password(user_login.password, user.hashed_password):
    return None
  
  return user

async def email_verfication_send(user: User):
  token = create_email_verification_token(user.id)
  link = f"http://localhost:8000/account/verify?token={token}"
  print(f"Verify your email: {link}")
  return {"msg": "Verification email sent"}

async def verify_email_token(session: AsyncSession, token: str):
  user_id = verify_email_token_and_get_user_id(token, "verify_email")
  if not user_id:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token")
  
  stmt = select(User).where(User.id == user_id)
  result = await session.scalars(stmt)
  user = result.first()

  if not user: 
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
  
  user.is_verified = True
  session.add(user)
  await session.commit()
  return {"msg": "Email verified successfully"}

async def change_password(session: AsyncSession, user: User, data: PasswordChangeRequest):
  if not verify_password(data.old_password, user.hashed_password):
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Old password is incorrect")
  user.hashed_password = hash_password(data.new_password)
  session.add(user)
  await session.commit()

async def password_reset_email_send(session: AsyncSession, data: PasswordResetEmailRequest):
  user = await get_user_by_email(session, data.email)
  if not user:
      raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
  token = create_password_reset_token(user.id)
  link = f"http://localhost:8000/account/password-reset?token={token}"
  print(f"Reset your password: {link}")
  return {"msg": "Password reset link sent"}

async def verify_password_reset_token(session: AsyncSession, data: PasswordResetRequest):
  user_id = verify_email_token_and_get_user_id(data.token, "password_reset")
  if not user_id:
    raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid or expired token")
  
  stmt = select(User).where(User.id == user_id)
  result = await session.scalars(stmt)
  user = result.first()

  if not user: 
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found")
  
  user.hashed_password = hash_password(data.new_password)
  session.add(user)
  await session.commit()
  return {"msg": "Password reset successful"}




async def create_user_without_password(
    session: AsyncSession,
    user: AdminUserCreate,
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
        is_active=False,
        user_type=resolved_type,
    )
    session.add(new_user)
    await session.flush()         # ← flush not commit — get new_user.id
    await session.refresh(new_user)
    return new_user