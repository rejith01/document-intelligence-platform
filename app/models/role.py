from enum import Enum

class Role(str, Enum):
    ADMIN = "admin"
    SYSTEM = "system"
    REVIEWER = "reviewer"