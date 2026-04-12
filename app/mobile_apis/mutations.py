import strawberry
from strawberry.types import Info
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import BackgroundTasks, Response, Request
from app.school.services.teacher_services import (
    send_token_to_teacher_email_for_verification, 
    verify_teacher_email_verification_token
)

from app.account.services import authenticate_user
from app.account.utils import create_tokens, verify_refresh_token
from app.account.schemas import UserLogin
from app.school.schemas.teacher_schemas import SendTokenToSeacher, VerifyToken
from app.mobile_apis.types import UserType, BaseResponse, SendTokenInput, VerifyTokenInput, LoginInput, LoginResponse

@strawberry.type
class Mutation:
    @strawberry.mutation
    async def send_token(self, info: Info, input: SendTokenInput) -> UserType:
        session: AsyncSession = info.context.get("session")
        background_tasks: BackgroundTasks = info.context.get("background_tasks")
        
        request_data = SendTokenToSeacher(
            email=input.email,
            school_id=input.school_id,
            password=input.password
        )
        
        user = await send_token_to_teacher_email_for_verification(
            session=session,
            request=request_data,
            background_tasks=background_tasks
        )
        
        return UserType(
            id=user.id,
            email=user.email,
            fullname=user.fullname
        )

    @strawberry.mutation
    async def verify_token(self, info: Info, input: VerifyTokenInput) -> BaseResponse:
        session: AsyncSession = info.context.get("session")
        
        request_data = VerifyToken(
            email=input.email,
            token=input.token
        )
        
        await verify_teacher_email_verification_token(
            session=session,
            request=request_data
        )
        
        return BaseResponse(
            success=True,
            message="Email verified successfully"
        )

    @strawberry.mutation
    async def login(self, info: Info, input: LoginInput) -> LoginResponse:
        session: AsyncSession = info.context.get("session")
        response: Response = info.context.get("response")

        user_login = UserLogin(email=input.email, password=input.password)
        user = await authenticate_user(session, user_login)

        if not user:
            return LoginResponse(
                success=False,
                message="Invalid credentials"
            )

        tokens = await create_tokens(session, user)
        
        # Set cookies exactly like the REST endpoint
        response.set_cookie(
            "access_token",
            value=tokens["access_token"],
            httponly=True,
            secure=True,
            samesite="none",
            max_age=60*60*24*7
        )
        response.set_cookie(
            "refresh_token",
            value=tokens["refresh_token"],
            httponly=True,
            secure=True,
            samesite="none",
            max_age=60*60*24*7
        )

        return LoginResponse(
            success=True,
            message="Login successful",
            user=UserType(
                id=user.id,
                email=user.email,
                fullname=user.fullname
            ),
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"]
        )

    @strawberry.mutation
    async def refresh_token(self, info: Info) -> LoginResponse:
        session: AsyncSession = info.context.get("session")
        response: Response = info.context.get("response")
        request: Request = info.context.get("request")

        token = request.cookies.get("refresh_token")
        if not token:
            return LoginResponse(
                success=False,
                message="Missing refresh token"
            )
        
        user = await verify_refresh_token(session, token)
        if not user:
            return LoginResponse(
                success=False,
                message="Invalid or expired refresh token"
            )
        
        tokens = await create_tokens(session, user)
        
        response.set_cookie(
            "access_token",
            value=tokens["access_token"],
            httponly=True,
            secure=True,
            samesite="none",
            max_age=60*60*24*7
        )
        response.set_cookie(
            "refresh_token",
            value=tokens["refresh_token"],
            httponly=True,
            secure=True,
            samesite="none",
            max_age=60*60*24*7
        )

        return LoginResponse(
            success=True,
            message="Token refreshed successfully",
            user=UserType(
                id=user.id,
                email=user.email,
                fullname=user.fullname
            ),
            access_token=tokens["access_token"],
            refresh_token=tokens["refresh_token"]
        )