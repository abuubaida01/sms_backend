from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload, joinedload
from app.teacher.models import Teacher, TeacherBranchAssignment
from app.teacher import schemas as sc
from app.common.exceptions import NotFoundException, ConflictException, BadRequestException
from app.account.models import User
from app.account.utils import get_user_by_email, hash_password
from app.common.enums import UserTypes
import pandas as pd
import io
from typing import Dict, List
from pydantic import ValidationError
from app.account.services import email_verfication_send, verify_email_token

async def create(session: AsyncSession, data: sc.MakeUserTeacher) -> Teacher:
    # 1. Check if teacher profile exists for this user
    stmt = select(Teacher).where(Teacher.user_id == data.user_id)
    result = await session.execute(stmt)
    teacher = result.scalar_one_or_none()

    # 2. Create teacher profile if it doesn't exist
    if not teacher:
        teacher = Teacher(user_id=data.user_id)
        session.add(teacher)
        # Flush to get teacher.id for the assignment
        await session.flush()

    # 3. Check if assignment already exists
    stmt_assignment = select(TeacherBranchAssignment).where(
        TeacherBranchAssignment.teacher_id == teacher.id,
        TeacherBranchAssignment.school_id == data.school_id,
    )
    existing_assignment = await session.execute(stmt_assignment)
    
    if existing_assignment.scalar_one_or_none():
        raise ConflictException("Teacher already assigned to this branch")

    # 4. Create branch assignment
    assignment = TeacherBranchAssignment(
        teacher_id=teacher.id,
        school_id=data.school_id,
    )
    session.add(assignment)
    
    # Final flush to ensure everything is in the DB
    await session.flush()
    
    # IMPORTANT: Eagerly load the user relationship so it's ready for FastAPI
    # This prevents the "MissingGreenlet" error you had earlier
    stmt_final = (
        select(Teacher)
        .where(Teacher.id == teacher.id)
        .options(selectinload(Teacher.user))
    )
    res = await session.execute(stmt_final)
    return res.scalar_one()


async def get_by_id(session: AsyncSession, id: int) -> Teacher:
    result = await session.execute(
        select(Teacher)
        .options(joinedload(Teacher.user)) # <--- Add this line
        .where(Teacher.id == id)
    )
    teacher = result.scalar_one_or_none()
    
    if not teacher:
        raise NotFoundException(f"Teacher {id} not found")
        
    return teacher


async def list_by_school(session: AsyncSession, school_id: int) -> list[sc.TeacherOut]:
    stmt = (
        select(Teacher)
        .join(TeacherBranchAssignment)
        .where(TeacherBranchAssignment.school_id == school_id, Teacher.is_deleted == False) # noqa
        .options(selectinload(Teacher.user))
    )
    result = await session.execute(stmt)
    rsutls = list(result.scalars().all())
    return rsutls


async def delete_one_teacher(session: AsyncSession, obj_id: int) -> bool: 
    obj = await get_by_id(session=session, id=obj_id)
    obj.soft_delete()
    await session.flush()
    return True


async def restore_one_teacher(session: AsyncSession, obj_id: int) -> bool:

    obj = await get_by_id(session=session, id=obj_id)
    obj.restore()
    await session.flush()
    return True


async def create_user_without_password(
    session: AsyncSession,
    data: sc.CreateTeacher,
    school_id: int
) -> Teacher: # Changed return type to Teacher to include everything
    
    # 1. Check email uniqueness first
    result = await session.execute(
        select(User).where(User.email == data.email)
    )
    if result.scalar_one_or_none():
        raise ConflictException("Email already registered")

    # 2. Create and Flush User FIRST to get an ID
    new_user = User(
        email=data.email,
        fullname=data.fullname, # Ensure this matches your Pydantic model field
        is_active=False,
        user_type=UserTypes.teacher,
    )
    session.add(new_user)
    await session.flush()  # Now new_user.id is populated

    # 3. Use the new ID to create Teacher and Assignment
    teacher_profile = await create(
        session=session,
        data=sc.MakeUserTeacher(user_id=new_user.id, school_id=school_id),
    )
    
    return teacher_profile


async def _get_existing_context(session: AsyncSession, emails: List[str], school_id: int):
    """
    Fetches Users, their Teacher profiles, and their branch assignments 
    in one go to prevent 'N+1' query issues.
    """
    stmt = (
        select(User)
        .outerjoin(User.teacher)
        .options(selectinload(User.teacher).selectinload(Teacher.branch_assignments))
        .where(User.email.in_(emails))
    )
    result = await session.execute(stmt)
    users = result.scalars().all()
    
    user_map: Dict[str, User] = {u.email.lower(): u for u in users}
    
    # Track who is already assigned to THIS specific school
    already_assigned_emails = set()
    for u in users:
        if u.teacher:
            for assignment in u.teacher.branch_assignments:
                if assignment.school_id == school_id:
                    already_assigned_emails.add(u.email.lower())
                    
    return user_map, already_assigned_emails


async def bulk_upload_teachers(
    session: AsyncSession,
    file_bytes: bytes,
    filename: str,
    school_id: int,
) -> sc.BulkUploadResult:

    df = _parse_file(file_bytes, filename)
    
    REQUIRED_COLUMNS = {"Fullname", "Email"}
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        return sc.BulkUploadResult(total_rows=0, success=False, errors=[...], message="...")

    COLUMN_MAPPING = {"Fullname": "fullname", "Email": "email"}
    df = df.rename(columns=COLUMN_MAPPING)
    df["email"] = df["email"].astype(str).str.strip().str.lower()
    df["fullname"] = df["fullname"].astype(str).str.strip()

    errors: list[sc.RowError] = []
    validated_rows: list[sc.CreateTeacher] = []
    seen_emails_in_file = set()

    for index, row in df.iterrows():
        row_num = index + 2
        row_data = row.where(pd.notna(row), None).to_dict()
        
        try:
            validated = sc.CreateTeacher(**row_data)
            
            # Check for duplicates within the file itself
            if validated.email in seen_emails_in_file:
                errors.append(sc.RowError(row=row_num, column="email", error="Duplicate email in sheet"))
                continue
                
            seen_emails_in_file.add(validated.email)
            validated_rows.append((row_num, validated))
        except ValidationError as e:
            for err in e.errors():
                errors.append(sc.RowError(row=row_num, column=str(err["loc"][0]), error=err["msg"]))

    if errors:
        return sc.BulkUploadResult(total_rows=len(df), success=False, errors=errors, message="Validation failed")

    emails_in_file = [row.email.lower() for _, row in validated_rows]
    
    # 2. Fetch DB state in bulk
    user_map, already_assigned = await _get_existing_context(session, emails_in_file, school_id)

    # 3. Process Logic
    errors: List[sc.RowError] = []
    new_users: List[User] = []
    users_needing_teacher_profile: List[User] = []
    teachers_needing_branch_assignment: List[Teacher] = []

    for row_num, row_data in validated_rows:
        email = row_data.email.lower()

        # Check: Is this person already a teacher at this branch?
        if email in already_assigned:
            errors.append(sc.RowError(row=row_num, column="email", error="Already a teacher in this branch"))
            continue

        # Check: Does the User exist?
        target_user = user_map.get(email)
        
        if not target_user:
            # Case A: Brand new person
            target_user = User(
                email=email,
                fullname=row_data.fullname,
                user_type=UserTypes.normal, # Or teacher type
                is_active=True
            )
            new_users.append(target_user)
            user_map[email] = target_user # Add to map for subsequent rows
            
            # Since they are new, they definitely need a Teacher profile
            teacher_profile = Teacher(user=target_user)
            teachers_needing_branch_assignment.append(teacher_profile)
        
        elif not target_user.teacher:
            # Case B: User exists (e.g. as a Student or Admin), but has no Teacher profile
            teacher_profile = Teacher(user=target_user)
            teachers_needing_branch_assignment.append(teacher_profile)
        
        else:
            # Case C: User is already a Teacher globally, just needs the branch link
            teachers_needing_branch_assignment.append(target_user.teacher)

    if errors:
        return sc.BulkUploadResult(total_rows=len(df), success=False, errors=errors, message="Duplicates found")

    # 4. Atomic Database Saves
    try:
        # Step 1: Add new users (if any)
        if new_users:
            session.add_all(new_users)
            # Flush so they get IDs, but don't commit yet
            await session.flush() 

        # Step 2: Create Teacher profiles and Branch assignments
        # Note: 'teachers_needing_branch_assignment' contains both NEW and EXISTING Teacher objects
        branch_assignments = []
        for teacher_obj in teachers_needing_branch_assignment:
            # If the teacher_obj is brand new, adding it to assignment handles the Teacher creation too
            assignment = TeacherBranchAssignment(
                teacher=teacher_obj, 
                school_id=school_id
            )
            branch_assignments.append(assignment)
        
        session.add_all(branch_assignments)
        
        # Final Commit
        await session.commit()
        
        return sc.BulkUploadResult(
            total_rows=len(df),
            success=True,
            errors=[],
            message=f"Successfully created/assigned {len(branch_assignments)} teachers."
        )

    except Exception as e:
        await session.rollback()
        # Log error here
        return sc.BulkUploadResult(total_rows=len(df), success=False, errors=[], message=f"Critical Database Error: {str(e)}")


def _parse_file(file_bytes: bytes, filename: str) -> pd.DataFrame:
    if filename.endswith(".csv"):
        return pd.read_csv(io.BytesIO(file_bytes), dtype={"Roll Number": str})
    elif filename.endswith((".xlsx", ".xls")):
        return pd.read_excel(io.BytesIO(file_bytes), dtype={"Roll Number": str})
    else:
        raise BadRequestException("Only .csv and .xlsx files are supported")
    

async def send_token_to_teacher_email_for_verification(
    session: AsyncSession,
    request: sc.SendTokenToSeacher,
    background_tasks: BackgroundTasks,
    ) -> User:

    # 1. Resolve user
    user_result = await session.execute(
        select(User).where(User.email == request.email)
    )
    user = user_result.scalar_one_or_none()
    if not user:
        raise BadRequestException("User not found")

    if user.is_active: 
        raise BadRequestException("User is already active")
    
    # 2. Check teacher exists AND belongs to the requested school — single query
    assignment_result = await session.execute(
        select(Teacher)
        .join(TeacherBranchAssignment, TeacherBranchAssignment.teacher_id == Teacher.id)
        .where(
            Teacher.user_id                    == user.id,
            TeacherBranchAssignment.school_id  == request.school_id,
        )
    )
    teacher = assignment_result.scalar_one_or_none()
    if not teacher:
        raise BadRequestException("You are not registered with this school")

    user.hashed_password = hash_password(request.password.get_secret_value())
    session.add(user)
    await session.commit()

    resp = await email_verfication_send(session=session, user=user, background_tasks=background_tasks)
    return resp


async def verify_teacher_email_verification_token(session: AsyncSession, request: sc.VerifyToken): 
    return await verify_email_token(session=session, token=request.token)