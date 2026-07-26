from assistant.memory.shared.validation import (
    ValidationIssue,
    ValidationReport,
    ValidationSeverity,
)


def test_report_without_issues_is_valid() -> None:
    report = ValidationReport()

    assert report.is_valid
    assert not report.has_errors
    assert report.issues == ()


def test_report_with_warning_remains_valid() -> None:
    issue = ValidationIssue(
        code="MISSING_RESOURCE_REFERENCE",
        severity=ValidationSeverity.WARNING,
        path="resource_context.vehicle_id",
        message="Vehicle reference has not been resolved.",
    )

    report = ValidationReport((issue,))

    assert report.is_valid
    assert not report.has_errors
    assert report.has_warnings


def test_report_with_error_is_invalid() -> None:
    issue = ValidationIssue(
        code="ORPHAN_ASSUMPTION_REFERENCE",
        severity=ValidationSeverity.ERROR,
        path="waste_context.total_quantity",
        message="Assumption reference does not exist.",
    )

    report = ValidationReport((issue,))

    assert not report.is_valid
    assert report.has_errors


def test_validation_issue_blank_code_is_rejected() -> None:
    try:
        ValidationIssue(
            code=" ",
            severity=ValidationSeverity.ERROR,
            path="scenario",
            message="Invalid state.",
        )
    except ValueError as error:
        assert "code" in str(error)
    else:
        raise AssertionError("Blank validation code must be rejected.")


def test_validation_issue_blank_message_is_rejected() -> None:
    try:
        ValidationIssue(
            code="INVALID_STATE",
            severity=ValidationSeverity.ERROR,
            path="scenario",
            message=" ",
        )
    except ValueError as error:
        assert "message" in str(error)
    else:
        raise AssertionError("Blank message must be rejected.")


def test_validation_report_order_is_deterministic() -> None:
    warning = ValidationIssue(
        code="WARNING_B",
        severity=ValidationSeverity.WARNING,
        path="b",
        message="Warning.",
    )
    error_b = ValidationIssue(
        code="ERROR_B",
        severity=ValidationSeverity.ERROR,
        path="b",
        message="Error B.",
    )
    error_a = ValidationIssue(
        code="ERROR_A",
        severity=ValidationSeverity.ERROR,
        path="a",
        message="Error A.",
    )

    report = ValidationReport(
        (
            warning,
            error_b,
            error_a,
        )
    )

    assert tuple(issue.code for issue in report.issues) == (
        "ERROR_A",
        "ERROR_B",
        "WARNING_B",
    )