from enum import Enum
from typing import Tuple


# Point and Line typing annotation
class PointTyping:
    POINT = Tuple[int, int]
    LINE = Tuple[Tuple[int, int], Tuple[int, int]]


# Input file type enum
class AnalyzeType(str, Enum):
    PHOTO = 1
    VIDEO = 2
