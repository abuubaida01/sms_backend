from fastapi import APIRouter, HTTPException, status, Depends, Request
from app.account.schemas import PasswordChangeRequest, PasswordResetEmailRequest, PasswordResetRequest, UserCreate, UserOut, UserLogin, SchoolCreate, AdminUserCreate
from fastapi.responses import JSONResponse
from app.db.config import SessionDep
from app.account.services import change_password, create_user, authenticate_user, email_verfication_send, password_reset_email_send, verify_email_token, verify_password_reset_token, create_user_without_password
from app.account.utils import create_tokens, revoke_refresh_token, verify_refresh_token
from app.account.models import User
from app.account.deps import get_current_user, require_admin
from app.school.repository import AdminCreate, AdminRepository
from app.teacher.services import create, CreateTeacher

router = APIRouter()


@router.post("/register-superuser", response_model=UserOut)
async def register_superuser(session:SessionDep, user: UserCreate):
  return await create_user(session, user, 'super_user')

@router.post("/register-owner", response_model=UserOut)
async def register_school_owner(session:SessionDep, user: UserCreate):
  return await create_user(session, user, 'owner')

@router.post("/login")
async def login(session:SessionDep, user_login:UserLogin):
  user = await authenticate_user(session, user_login)
  if not user:
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")
  
  tokens = await create_tokens(session, user)
  response = JSONResponse(content={"message": "Login successful"})
  response.set_cookie(
    "access_token",
    value=tokens["access_token"],
    httponly=True,
    secure=True,
    samesite="lax",
    max_age=60*60*24*7
  )
  response.set_cookie(
    "refresh_token",
    value=tokens["refresh_token"],
    httponly=True,
    secure=True,
    samesite="lax",
    max_age=60*60*24*7
  )
  return response

@router.get("/me", response_model=UserOut)
async def me(user: User = Depends(get_current_user)):
  return user

@router.post("/refresh")
async def refresh_token(session: SessionDep, request: Request):
  token = request.cookies.get("refresh_token")
  if not token:
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing refresh token")
  
  user = await verify_refresh_token(session, token)
  if not user:
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token")
  
  tokens = await create_tokens(session, user)
  response = JSONResponse(content={"message": "Token refreshed successfully"})
  response.set_cookie(
      "access_token",
      value=tokens["access_token"],
      httponly=True,
      secure=True,
      samesite="lax",
      max_age=60 * 60 * 24 * 7
  )
  response.set_cookie(
      "refresh_token",
      value=tokens["refresh_token"],
      httponly=True,
      secure=True,
      samesite="lax",
      max_age=60 * 60 * 24 * 7
  )
  return response

@router.post("/send-verification-email")
async def send_verification_email(user: User = Depends(get_current_user)):
  return await email_verfication_send(user)

@router.get("/verify-email")
async def verify_email(session: SessionDep, token:str):
  return await verify_email_token(session, token)

@router.post("/change-password")
async def password_change(session: SessionDep, data: PasswordChangeRequest, user: User= Depends(get_current_user)):
  await change_password(session, user, data)
  return {"msg": "Password changed successfully"}

@router.post("/send-password-reset-email")
async def send_password_reset_email(session: SessionDep, data: PasswordResetEmailRequest):
  return await password_reset_email_send(session, data)

@router.post("/verify-password-reset-token")
async def verify_password_reset_email(session: SessionDep, data: PasswordResetRequest):
  return await verify_password_reset_token(session, data)

@router.get("/admin")
async def admin(user: User = Depends(require_admin)):
    return {"msg": f"Welcome Admin {user.email}"}

@router.post("/logout")
async def logout(session: SessionDep, request: Request, user: User = Depends(get_current_user)):
  refresh_token = request.cookies.get("refresh_token")
  if refresh_token:
    await revoke_refresh_token(session, refresh_token)
  response = JSONResponse(content={"detail": "Logged out"})
  response.delete_cookie("refresh_token")
  response.delete_cookie("access_token")
  return response


@router.post(
    "/register-admin-user/{school_id}",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
)
async def register_school_admin_user(
    school_id: int,
    payload: AdminUserCreate,
    session: SessionDep,
    current_user=Depends(get_current_user),
):
    new_user = await create_user_without_password(session=session, user=payload, user_type="school_admin")

    await AdminRepository(session).create(
        data=AdminCreate(user_id=new_user.id, school_id=school_id),
        owner_id=current_user.id,
    )
    return new_user


@router.post(
    "/register-teacher-user/{school_id}",
    response_model=UserOut,
    status_code=status.HTTP_201_CREATED,
)
async def register_teacher_user(
    school_id: int,
    payload: AdminUserCreate,
    session: SessionDep,
    current_user=Depends(get_current_user),
):
    new_user = await create_user_without_password(session=session, user=payload, user_type="teacher")

    # 2. Assign them as teacher directly via repository
    await create(
        session=session,
        data=CreateTeacher(user_id=new_user.id, school_id=school_id),
    )
    return new_user