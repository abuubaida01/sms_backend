from __future__ import annotations
from fastapi_mail import FastMail, MessageSchema, ConnectionConfig
from fastapi import APIRouter, status, BackgroundTasks
from app.core.settings import settings
from typing import Dict, Any
from pydantic import EmailStr, BaseModel

conf = ConnectionConfig(
    MAIL_USERNAME=settings.EMAIL_HOST_USER,
    MAIL_PASSWORD=settings.EMAIL_HOST_PASSWORD,
    MAIL_FROM=settings.EMAIL_HOST_USER,
    MAIL_PORT=settings.EMAIL_PORT,  
    MAIL_SERVER=settings.EMAIL_HOST,
    MAIL_FROM_NAME= settings.EMAIL_FROM,
    MAIL_STARTTLS=True,  
    MAIL_SSL_TLS=False,
    USE_CREDENTIALS=True,
    TEMPLATE_FOLDER='app/core/templates/' 
  )

class EmailData(BaseModel):
    subject: str
    to_email: EmailStr
    body: Dict[str, Any]  # Changed to Dict for template context
    action: str

async def send_email(data: EmailData, background_tasks: BackgroundTasks | None = None):
    select_template = {
        'email_verification': 'email_verification.html',
        'forgot_password': 'forgot_password.html',
        'admin_email': 'admin_email.html',
        'post_verified': 'post_verified.html',
        'post_satisfied': 'post_satisfied.html',
        'post_supported': 'post_supported.html',
        'verify_post': 'verify_post.html',
        'plan_expiry': 'plan_expiry.html',
        'verified_donor': 'verified_donor.html',
        'membership_request': 'membership_request.html',
    }

    template = select_template.get(data.action, 'general_email.html')

    message = MessageSchema(
        subject=data.subject,
        recipients=[data.to_email], # recipients must be a list
        template_body=data.body,
        subtype='html',
    )

    fm = FastMail(conf)
    
    if background_tasks:
        # Send in background (API returns immediately)
        background_tasks.add_task(fm.send_message, message, template_name=template)
    else:
        # Wait for mail to send (API waits until sent)
        await fm.send_message(message, template_name=template)