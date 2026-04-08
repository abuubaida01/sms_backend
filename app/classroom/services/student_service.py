from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.classroom.models import Student
from app.classroom.schemas.student_schema import CreateStudent, UpdateStudent, RowError, BulkUploadResult
from app.common.exceptions import NotFoundException, BadRequestException
from pydantic import ValidationError
import io 
import pandas as pd 
from fastapi_pagination.ext.sqlalchemy import paginate
from fastapi_pagination import Page, Params
from app.classroom.schemas import student_schema as sc


async def create(session: AsyncSession, data: CreateStudent) -> Student:
    student = Student(**data.model_dump())
    session.add(student)
    await session.flush()
    await session.refresh(student)
    return student

async def get_by_id(session: AsyncSession, id: int) -> Student:
    result = await session.execute(
        select(Student).where(Student.id == id)
    )
    student = result.scalar_one_or_none()
    if not student:
        raise NotFoundException(f"Student {id} not found")
    return student

async def list_by_class(session: AsyncSession, class_id: int, params: Params) -> Page[sc.StudentOut]:
    query = (
        select(Student)
        .where(Student.class_id == class_id, Student.is_deleted == False) # noqa 
        .order_by(Student.id)
    )
    return await paginate(session, query, params)

async def update(session: AsyncSession, id: int, data: UpdateStudent) -> Student:
    student = await get_by_id(id)
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(student, field, value)
    await session.flush()
    await session.refresh(student)
    return student

async def delete_one_student(session: AsyncSession, id: int) -> bool: 
    obj = await get_by_id(session=session, id=id)
    obj.soft_delete()
    await session.flush()
    return True

async def restore_one_student(session: AsyncSession, id: int) -> bool: 
    obj = await get_by_id(session=session, id=id)
    obj.restore()
    await session.flush()
    return True

async def bulk_upload(
    session: AsyncSession,
    file_bytes: bytes,
    filename: str,
    class_id: int,
) -> BulkUploadResult: 

    df = _parse_file(file_bytes, filename)

    REQUIRED_COLUMNS = {"Roll Number", "Fullname", "Date of Birth", "Gender", "Address"}
    missing = REQUIRED_COLUMNS - set(df.columns)

    if missing:
        return BulkUploadResult(
            total_rows=0,
            success=False,
            errors=[
                RowError(row=0, column=col, error="Column missing from sheet")
                for col in missing
            ],
            message="Sheet is missing required columns",
        )

    # Normalize column names
    COLUMN_MAPPING = {
        "Roll Number": "roll_number",
        "Fullname": "name",
        "Date of Birth": "dob",
        "Gender": "gender",
        "Address": "address",
    }
    df = df.rename(columns=COLUMN_MAPPING)

    # Ensure correct types
    df["roll_number"] = df["roll_number"].astype(str).str.strip()
    df["name"] = df["name"].astype(str).str.strip()

    errors: list[RowError] = []
    validated_rows: list[CreateStudent] = []

    # Row-level validation
    for index, row in df.iterrows():
        row_num = index + 2
        row_data = row.where(pd.notna(row), None).to_dict()
        row_data["class_id"] = class_id

        try:
            validated = CreateStudent(**row_data)
            validated_rows.append((row_num, validated))
        except ValidationError as e:
            for err in e.errors():
                errors.append(
                    RowError(
                        row=row_num,
                        column=err["loc"][0] if err["loc"] else "unknown",
                        error=err["msg"],
                    )
                )

    # Stop if validation errors exist
    if errors:
        return BulkUploadResult(
            total_rows=len(df),
            success=False,
            errors=errors,
            message=f"Validation failed on {len(errors)} error(s). No students were created.",
        )

    # Check duplicates in DB
    existing = await session.execute(
        select(Student.roll_number).where(Student.class_id == class_id)
    )
    existing_rolls = set(existing.scalars())

    duplicate_errors: list[RowError] = []
    students: list[Student] = []

    for row_num, row in validated_rows:
        if row.roll_number in existing_rolls:
            duplicate_errors.append(
                RowError(
                    row=row_num,
                    column="roll_number",
                    error="Duplicate roll_number in this class",
                )
            )
        else:
            students.append(Student(**row.model_dump()))

    if duplicate_errors:
        return BulkUploadResult(
            total_rows=len(df),
            success=False,
            errors=duplicate_errors,
            message=f"Duplicate entries found ({len(duplicate_errors)}). No students were created.",
        )

    # Bulk insert
    session.add_all(students)
    await session.flush()

    return BulkUploadResult(
        total_rows=len(df),
        success=True,
        errors=[],
        message=f"{len(students)} students successfully created.",
    )


def _parse_file(file_bytes: bytes, filename: str) -> pd.DataFrame:
    if filename.endswith(".csv"):
        return pd.read_csv(io.BytesIO(file_bytes), dtype={"Roll Number": str})
    elif filename.endswith((".xlsx", ".xls")):
        return pd.read_excel(io.BytesIO(file_bytes), dtype={"Roll Number": str})
    else:
        raise BadRequestException("Only .csv and .xlsx files are supported")