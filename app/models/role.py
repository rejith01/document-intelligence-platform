from enum import Enum

class Role(str, Enum):
    ADMIN = "admin"
    REVIEWER = "reviewer"
    SYSTEM = "system"