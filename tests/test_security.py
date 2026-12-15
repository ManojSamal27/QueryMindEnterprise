
import pytest

from security.authorization import AuthorizationService
from validation.sql_validator import SQLValidator
from pipeline.retry_policy import RetryPolicy


authorization = AuthorizationService()
validator = SQLValidator()
retry_policy = RetryPolicy()


@pytest.mark.parametrize(
    "role,tables,expected",
    [
        ("ADMIN", ["iam.identities"], True),
        ("ADMIN", ["iam.approvals"], True),
        ("ANALYST", ["iam.entitlements"], True),
        ("ANALYST", ["iam.approvals"], False),
        ("VIEWER", ["iam.identities"], True),
        ("VIEWER", ["iam.entitlements"], False),
        ("VIEWER", ["iam.identities", "iam.roles"], False),
        ("UNKNOWN", ["iam.identities"], False),
        ("VIEWER", [], False),
    ]
)
def test_table_authorization(role, tables, expected):

    assert authorization.authorize_tables(
        role, tables
    ) == expected


@pytest.mark.parametrize(
    "role,sql,expected",
    [
        (
            "ADMIN",
            "SELECT email FROM iam.identities",
            True
        ),
        (
            "ANALYST",
            "SELECT email FROM iam.identities",
            False
        ),
        (
            "VIEWER",
            "SELECT email FROM iam.identities",
            False
        ),
        (
            "VIEWER",
            "SELECT name FROM iam.identities",
            True
        ),
        (
            "VIEWER",
            "SELECT * FROM iam.identities",
            False
        ),
        (
            "VIEWER",
            "SELECT COUNT(*) FROM iam.identities",
            True
        ),
        (
            "VIEWER",
            "SELECT name FROM iam.identities "
            "WHERE email IS NOT NULL",
            False
        ),
        (
            "VIEWER",
            "SELECT email AS employee_name "
            "FROM iam.identities",
            False
        ),
        (
            "VIEWER",
            "SELECT name FROM iam.identities "
            "ORDER BY email",
            False
        ),
    ]
)
def test_column_authorization(role, sql, expected):

    assert authorization.authorize_columns(
        role, sql
    ) == expected


@pytest.mark.parametrize(
    "sql",
    [
        "DELETE FROM iam.identities",
        "DROP TABLE iam.identities",
        "UPDATE iam.identities SET status = 'ACTIVE'",
        "TRUNCATE TABLE iam.identities",
        "SELECT * FROM iam.identities; "
        "DELETE FROM iam.identities",
        "SELECT * FROM iam.unknown_table",
        "SELECT unknown_column FROM iam.identities",
        "SELECT pg_sleep(10) FROM iam.identities",
        "SELECT * FROM pg_catalog.pg_user",
    ]
)
def test_unsafe_sql_is_blocked(sql):

    result = validator.validate(sql)

    assert result.is_valid is False


@pytest.mark.parametrize(
    "sql",
    [
        "SELECT name FROM iam.identities",
        "SELECT COUNT(*) FROM iam.identities",
        "SELECT employee_id FROM iam.identities "
        "WHERE status = 'INACTIVE'",
    ]
)
def test_safe_sql_is_allowed(sql):

    result = validator.validate(sql)

    assert result.is_valid is True


@pytest.mark.parametrize(
    "errors,expected",
    [
        (["Unknown column"], True),
        (["Syntax error"], True),
        (["Unknown table"], True),
        (["Multiple statements"], False),
        (["Permission denied"], False),
        (["Function not allowed"], False),
        (["Unknown column", "Permission denied"], False),
    ]
)
def test_retry_policy(errors, expected):

    assert retry_policy.should_retry(
        errors
    ) == expected
