
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload, joinedload
from app.school.models import SchoolTeacher, teacher_class_association
from app.school.schemas import teacher_schemas as sc
from app.classroom.models import ClassRoom
from app.common.exceptions import NotFoundException, ConflictException, BadRequestException
from app.account.models import User
from app.account.utils import get_user_by_email, hash_password
from app.common.enums import UserTypes
import pandas as pd
import io
from typing import Dict, List
from pydantic import ValidationError
from app.account.services import email_verfication_send, verify_email_token

async def create(session: AsyncSession, data: sc.MakeUserTeacher) -> SchoolTeacher:

    stmt_assignment = select(SchoolTeacher).where(
        SchoolTeacher.user_id == data.user_id,
        SchoolTeacher.school_id == data.school_id,
    )
    existing_assignment = await session.execute(stmt_assignment)
 
    if existing_assignment.scalar_one_or_none():
        raise ConflictException("Teacher already assigned to this branch")

    stmt_classes = select(ClassRoom).where(
        ClassRoom.id.in_(data.class_ids),
        ClassRoom.school_id == data.school_id,
    )

    result = await session.execute(stmt_classes)
    fetched_classes = result.scalars().all()

    if len(fetched_classes) != len(data.class_ids):
        raise BadRequestException("Some classes were not found or belong to another school")

    assignment = SchoolTeacher(
        user_id=data.user_id,
        school_id=data.school_id,
        assigned_classes=list(fetched_classes)
    )

    session.add(assignment)
    
    await session.flush()
    
    stmt_final = (
        select(SchoolTeacher)
        .where(SchoolTeacher.id == assignment.id)
        .options(selectinload(SchoolTeacher.user), 
                 selectinload(SchoolTeacher.assigned_classes)
                )
    )
    res = await session.execute(stmt_final)
    return res.scalar_one()


async def get_by_id(session: AsyncSession, id: int) -> SchoolTeacher:
    result = await session.execute(
        select(SchoolTeacher)
        .options(joinedload(SchoolTeacher.user))
        .options(selectinload(SchoolTeacher.assigned_classes))
        .where(SchoolTeacher.id == id)
    )
    teacher = result.scalar_one_or_none()
    
    if not teacher:
        raise NotFoundException(f"Teacher {id} not found")
    
    return teacher



async def retrieve_teacher_by_user_id(session: AsyncSession, id: int) -> sc.TeacherOutV3:
    result = await session.execute(
        select(SchoolTeacher)
        .options(joinedload(SchoolTeacher.user))
        .options(selectinload(SchoolTeacher.assigned_classes))
        .where(SchoolTeacher.id == id)
    )
    teacher = result.scalar_one_or_none()
    
    if not teacher:
        raise NotFoundException(f"Teacher {id} not found")
    
    return sc.TeacherOutV3(
        id=teacher.id,
        user_id=teacher.user_id,
        user=teacher.user,
        classrooms=teacher.assigned_classes
    )   


async def list_by_school(session: AsyncSession, school_id: int) -> list[sc.TeacherOutV2]:
    stmt = (
        select(SchoolTeacher)
        .join(User)
        .where(SchoolTeacher.school_id == school_id, SchoolTeacher.is_deleted == False) # noqa
        .options(selectinload(SchoolTeacher.user))
        .options(selectinload(SchoolTeacher.assigned_classes))
    )
    query = await session.execute(stmt)
    resutls = list()
    for teacher in query.scalars().all():
        resutls.append(sc.TeacherOutV2(
            id=teacher.id,
            user_id=teacher.user_id,
            user=teacher.user,
            class_ids=[classroom.name for classroom in teacher.assigned_classes]
        ))
    return resutls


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
        data=sc.MakeUserTeacher(user_id=new_user.id, school_id=school_id, class_ids=data.class_ids),
    )
    
    return teacher_profile


async def _get_existing_context(session: AsyncSession, emails: List[str], school_id: int):
    """
    Fetches Users, their Teacher profiles, and their branch assignments 
    in one go to prevent 'N+1' query issues.
    """
    stmt = (
        select(User)
        .outerjoin(User.school_teachers)
        .options(selectinload(User.school_teachers))
        .where(User.email.in_(emails))
    )
    result = await session.execute(stmt)
    users = result.scalars().all()
    
    user_map: Dict[str, User] = {u.email.lower(): u for u in users}
    
    # Track who is already assigned to THIS specific school
    already_assigned_emails = set()
    for u in users:
        if u.school_teachers:
            for assignment in u.school_teachers:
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
    
    REQUIRED_COLUMNS = {"Fullname", "Email", "Classroom IDs (comma saperated)"}
    missing = REQUIRED_COLUMNS - set(df.columns)
    if missing:
        return sc.BulkUploadResult(total_rows=0, success=False, errors=[...], message="...")

    COLUMN_MAPPING = {"Fullname": "fullname", "Email": "email", "Classroom IDs (comma saperated)": "class_ids"}
    df = df.rename(columns=COLUMN_MAPPING)
    df["email"] = df["email"].astype(str).str.strip().str.lower()
    df["fullname"] = df["fullname"].astype(str).str.strip()
    df["class_ids"] = df["class_ids"].apply(lambda x: [int(i.strip()) for i in x.split(",") if i.strip()] if isinstance(x, str) and x.strip() else [])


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
    bulk_teachers: List[Teacher] = []

    for row_num, row_data in validated_rows:
        email = row_data.email.lower()

        if email in already_assigned:
            errors.append(sc.RowError(row=row_num, column="email", error="Already a teacher in this school"))
            continue

        target_user = user_map.get(email)
        
        if not target_user:
            target_user = User(
                email=email,
                fullname=row_data.fullname,
                user_type=UserTypes.teacher,
                is_active=True
            )
            new_users.append(target_user)
            user_map[email] = target_user
            
        # check if id of classes are valid 
        fetched_classes = None
        if row_data.class_ids:
            stmt = select(ClassRoom).where(ClassRoom.id.in_(row_data.class_ids))
            result = await session.execute(stmt)
            fetched_classes = result.scalars().all()
            valid_class_ids_set = {c.id for c in fetched_classes}
            not_found_class_ids = set(row_data.class_ids) - valid_class_ids_set

            if not_found_class_ids:
                errors.append(sc.RowError(row=row_num, column="class_ids", error=f"Invalid class IDs {not_found_class_ids}"))
                continue


        if not target_user.school_teachers:
            # User exists, but has no Teacher profile
            if fetched_classes:
                teacher_profile = SchoolTeacher(user=target_user, school_id=school_id, assigned_classes=list(fetched_classes))
            else:
                teacher_profile = SchoolTeacher(user=target_user, school_id=school_id)
            bulk_teachers.append(teacher_profile)
        

    if errors:
        return sc.BulkUploadResult(total_rows=len(df), success=False, errors=errors, message="Duplicates found")

    try:
        if new_users:
            session.add_all(new_users)
            await session.flush() 
        
        if bulk_teachers:
            session.add_all(bulk_teachers)
        
        await session.commit()
        
        return sc.BulkUploadResult(
            total_rows=len(df),
            success=True,
            errors=[],
            message=f"Successfully created/assigned {len(bulk_teachers)} teachers."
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
        select(SchoolTeacher)
        .where(
            SchoolTeacher.user_id    == user.id,
            SchoolTeacher.school_id  == request.school_id,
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


async def get_teacher_classroom_student_data(session: AsyncSession, teacher_id: int) -> sc.TeacherClassroomData:
    stmt = (
        select(SchoolTeacher)
        .where(SchoolTeacher.id == teacher_id)
        .options(
            selectinload(SchoolTeacher.user),
            selectinload(SchoolTeacher.assigned_classes).selectinload(ClassRoom.students)
        )
    )
    result = await session.execute(stmt)
    teacher = result.scalar_one_or_none()
    
    if not teacher:
        raise BadRequestException("Teacher not found")
    
    classrooms_data = [
        sc.ClassroomData(
            classroom_id=classroom.id,
            classroom_name=classroom.name,
            students=[
                sc.StudentOut(student_id=s.id, student_name=s.name)
                for s in classroom.students if not s.is_deleted
            ]
        )
        for classroom in teacher.assigned_classes if not classroom.is_deleted
    ]
    
    return sc.TeacherClassroomData(
        teacher_id=teacher.id,
        teacher_name=teacher.user.fullname,
        teacher_email=teacher.user.email,
        classrooms=classrooms_data
    )


async def get_teachers_by_classroom_and_school(
    session: AsyncSession, classroom_id: int, school_id: int
) -> list[sc.TeacherOutV2]:
    # get all teadchers where classroom_id is and school_id is found
    query = (
        select(SchoolTeacher)
        .join(
            teacher_class_association,
            teacher_class_association.c.school_teacher_id == SchoolTeacher.id
        )
        .where(
            teacher_class_association.c.class_id == classroom_id,
            SchoolTeacher.school_id == school_id,
        )
        .options(
            selectinload(SchoolTeacher.user),
            selectinload(SchoolTeacher.assigned_classes),
        )
        .order_by(SchoolTeacher.created_at.desc())
    )
    result = await session.execute(query)
    results = list()
    for teacher in result.scalars().unique().all():
        results.append(sc.TeacherOutV2(
            id=teacher.id,
            user_id=teacher.user_id,
            user=teacher.user,
            class_ids=[classroom.name for classroom in teacher.assigned_classes]
        ))
    return results

async def update_teacher_information(
    session: AsyncSession, id: int, data: sc.UpdateTeacher
) -> SchoolTeacher:

    # Fetch teacher
    result = await session.execute(
        select(SchoolTeacher)
        .where(SchoolTeacher.id == id)
        .options(
            selectinload(SchoolTeacher.user),
            selectinload(SchoolTeacher.assigned_classes),
        )
    )
    teacher = result.scalar_one_or_none()
    if not teacher:
        raise BadRequestException("Teacher not found")

    # Update user fields
    teacher.user.email = data.email
    teacher.user.fullname = data.fullname

    # Update assigned class
    if data.class_ids:
        classes_result = await session.execute(
            select(ClassRoom).where(ClassRoom.id.in_(data.class_ids))
        )
        classrooms = classes_result.scalars().all()
        if len(classrooms) != len(data.class_ids):
            raise BadRequestException("One or more classrooms not found")
        
        teacher.assigned_classes = list(classrooms)  
        
    session.add(teacher)
    await session.commit()
    await session.refresh(teacher)  
    return teacher