"""Typed client for the Swiss UID register public web service (UID-PublicServices V5)."""
from .client import UidRegisterClient, UidRegisterError
from .models import Company
from .uid import format_uid, is_valid_uid, parse_uid

__all__ = ["Company", "UidRegisterClient", "UidRegisterError", "format_uid", "is_valid_uid", "parse_uid"]
__version__ = "0.2.0"
