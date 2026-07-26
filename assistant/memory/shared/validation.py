from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Iterable


class ValidationSeverity(str, Enum):
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


_SEVERITY_ORDER = {
    ValidationSeverity.ERROR: 0,
    ValidationSeverity.WARNING: 1,
    ValidationSeverity.INFO: 2,
}


def _required_text(
    value: str,
    field_name: str,
) -> str:
    normalized = str(value).strip()

    if not normalized:
        raise ValueError(
            f"ValidationIssue {field_name} must not be blank."
        )

    return normalized


@dataclass(frozen=True, slots=True)
class ValidationIssue:
    code: str
    severity: ValidationSeverity
    path: str
    message: str
    related_references: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "code",
            _required_text(self.code, "code"),
        )
        object.__setattr__(
            self,
            "path",
            _required_text(self.path, "path"),
        )
        object.__setattr__(
            self,
            "message",
            _required_text(self.message, "message"),
        )

        normalized_references = tuple(
            _required_text(reference, "related reference")
            for reference in self.related_references
        )

        object.__setattr__(
            self,
            "related_references",
            normalized_references,
        )


@dataclass(frozen=True, slots=True)
class ValidationReport:
    issues: tuple[ValidationIssue, ...] = ()

    def __init__(
        self,
        issues: Iterable[ValidationIssue] = (),
    ) -> None:
        ordered_issues = tuple(
            sorted(
                tuple(issues),
                key=lambda issue: (
                    _SEVERITY_ORDER[issue.severity],
                    issue.path,
                    issue.code,
                    issue.message,
                ),
            )
        )

        object.__setattr__(
            self,
            "issues",
            ordered_issues,
        )

    @property
    def has_errors(self) -> bool:
        return any(
            issue.severity is ValidationSeverity.ERROR
            for issue in self.issues
        )

    @property
    def has_warnings(self) -> bool:
        return any(
            issue.severity is ValidationSeverity.WARNING
            for issue in self.issues
        )

    @property
    def is_valid(self) -> bool:
        return not self.has_errors

    def errors(self) -> tuple[ValidationIssue, ...]:
        return tuple(
            issue
            for issue in self.issues
            if issue.severity is ValidationSeverity.ERROR
        )

    def warnings(self) -> tuple[ValidationIssue, ...]:
        return tuple(
            issue
            for issue in self.issues
            if issue.severity is ValidationSeverity.WARNING
        )