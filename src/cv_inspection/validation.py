"""Validation helpers shared by recipes, API and CLI."""
from __future__ import annotations
import re
from .errors import ValidationError
_NAME=re.compile(r"^[A-Za-z0-9][A-Za-z0-9 _.\-]{0,79}$")
def require(condition, message):
    if not condition: raise ValidationError(message)
    return True
def validate_name(name, field="name"):
    require(isinstance(name,str) and bool(_NAME.match(name.strip())), f"invalid {field}: {name!r}")
    return name.strip()
def validate_threshold(value, field="threshold"):
    require(isinstance(value,(int,float)) and 0<=value<=255, f"{field} must be 0..255")
    return int(value)
def validate_positive(value, field="value"):
    require(isinstance(value,(int,float)) and value>0, f"{field} must be > 0")
    return float(value)
def validate_non_negative(value, field="value"):
    require(isinstance(value,(int,float)) and value>=0, f"{field} must be >= 0")
    return float(value)
def validate_probability(value, field="probability"):
    require(isinstance(value,(int,float)) and 0<=value<=1, f"{field} must be 0..1")
    return float(value)
def validate_dimensions(width,height,max_dim=8192):
    require(isinstance(width,int) and isinstance(height,int), "dimensions must be integers")
    require(1<=width<=max_dim and 1<=height<=max_dim, f"dimensions 1..{max_dim}")
    return width,height
def validate_choice(value, choices, field="value"):
    require(value in choices, f"{field} must be one of {sorted(choices)}")
    return value
def clamp(value, lo, hi): return max(lo,min(hi,value))
def ensure_unique(items, field="items"):
    require(len(set(items))==len(items), f"{field} must be unique")
    return list(items)
