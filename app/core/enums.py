# common/enums.py
from enum import Enum as PyEnum

class StudentGender(PyEnum):
    male   = "male"
    female = "female"

class AttendanceStatus(PyEnum):
    present = "present"
    absent  = "absent"
    late    = "late"
    excused = "excused"

class UserTypes(PyEnum):
    super_user   = "super_user"
    normal       = "normal"
    school_owner = "school_owner"
    school_admin = "school_admin"
    teacher      = "teacher"
    student      = "student"   # for future portal access

class VerificationTokenType(PyEnum):
    email_verification  = "email_verification"   # on signup
    password_reset      = "password_reset"        # forgot password flow
    email_change        = "email_change"          # user changes their email
    two_factor_auth     = "two_factor_auth"       # 2FA OTP
    magic_link          = "magic_link"            # passwordless login