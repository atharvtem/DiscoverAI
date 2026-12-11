from dataclasses import dataclass
from typing import Literal


@dataclass(frozen=True)
class Issue:
    line: int | None
    code: str
    message: str
    severity: Literal["info", "warning"] = "warning"
