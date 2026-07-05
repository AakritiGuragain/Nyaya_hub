# src/domain/models/enums.py
from enum import Enum

class DocumentType(str, Enum):
    KARAR = "Karar"                 # Binding Contract under Act 2056
    SAHARITAMA = "Saharitama"       # Non-binding mutual understanding / MOU
    BHARPAI = "Bharpai"             # A basic monetary receipt lacking structural penal clauses
    UNKNOWN = "Unknown"

class UrgencyLevel(str, Enum):
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"           # Triggered if Hadh-myad is expiring soon