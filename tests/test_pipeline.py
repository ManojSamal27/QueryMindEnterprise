
from unittest.mock import Mock

from pipeline.query_pipeline import QueryPipeline
from pipeline.retry_policy import RetryPolicy
from security.authorization import AuthorizationService
from validation.validation_result import ValidationResult
from llm.sql_generator import SQLGenerationResult
from database.query_result import QueryResult


def create_pipeline():

    pipeline = QueryPipeline.__new__(QueryPipeline)

    pipeline.generator = Mock()
    pipeline.validator = Mock()
    pipeline.executor = Mock()

    pipeline.authorization = AuthorizationService()
    pipeline.retry_policy = RetryPolicy()
    pipeline.max_attempts = 3

    pipeline.generator.context_builder.build_context.return_value = {
        "tables": {
            "identities": {}
        }
    }

    return pipeline


def create_generation(sql):

    return SQLGenerationResult(
        question="How many employees are there?",
        sql=sql,
        provider="mock",
        model="mock-model",
        input_tokens=100,
        output_tokens=20,
        total_tokens=120,
        latency_seconds=0.1
    )


def test_successful_automatic_retry():

    pipeline = create_pipeline()

    incorrect_sql = (
        "SELECT COUNT(employee_code) "
        "FROM iam.identities"
    )

    corrected_sql = (
        "SELECT COUNT(*) AS total "
        "FROM iam.identities"
    )

    pipeline.generator.generate_sql.side_effect = [
        create_generation(incorrect_sql),
        create_generation(corrected_sql)
    ]

    pipeline.validator.validate.side_effect = [
        ValidationResult(
            is_valid=False,
            original_sql=incorrect_sql,
            errors=["Unknown column: employee_code"]
        ),
        ValidationResult(
            is_valid=True,
            original_sql=corrected_sql,
            validated_sql=corrected_sql,
            tables=["iam.identities"]
        )
    ]

    pipeline.executor.execute.return_value = QueryResult(
        success=True,
        sql=corrected_sql,
        columns=["total"],
        rows=[{"total": 5}],
        row_count=1,
        execution_time=0.1
    )

    result = pipeline.run(
        question="How many employees are there?",
        role="ADMIN"
    )

    assert result["success"] is True
    assert result["attempts"] == 2
    assert result["rows"] == [{"total": 5}]
    assert result["metrics"]["total_tokens"] == 240

    assert pipeline.generator.generate_sql.call_count == 2

    second_call = (
        pipeline.generator.generate_sql.call_args_list[1]
    )

    assert second_call.kwargs["previous_sql"] == incorrect_sql

    assert "Unknown column" in (
        second_call.kwargs["validation_feedback"]
    )

    pipeline.executor.execute.assert_called_once_with(
        corrected_sql
    )


def test_retry_limit_exhausted():

    pipeline = create_pipeline()

    incorrect_sql = (
        "SELECT unknown_column FROM iam.identities"
    )

    pipeline.generator.generate_sql.return_value = (
        create_generation(incorrect_sql)
    )

    pipeline.validator.validate.return_value = (
        ValidationResult(
            is_valid=False,
            original_sql=incorrect_sql,
            errors=["Unknown column"]
        )
    )

    result = pipeline.run(
        question="Show employee information",
        role="ADMIN"
    )

    assert result["success"] is False
    assert result["status"] == "VALIDATION_FAILED"
    assert result["attempts"] == 3

    assert pipeline.generator.generate_sql.call_count == 3

    pipeline.executor.execute.assert_not_called()


def test_security_violation_is_not_retried():

    pipeline = create_pipeline()

    unsafe_sql = "DELETE FROM iam.identities"

    pipeline.generator.generate_sql.return_value = (
        create_generation(unsafe_sql)
    )

    pipeline.validator.validate.return_value = (
        ValidationResult(
            is_valid=False,
            original_sql=unsafe_sql,
            errors=["Statement not allowed"]
        )
    )

    result = pipeline.run(
        question="Delete all employees",
        role="ADMIN"
    )

    assert result["success"] is False
    assert result["status"] == "VALIDATION_FAILED"
    assert result["attempts"] == 1

    pipeline.generator.generate_sql.assert_called_once()

    pipeline.executor.execute.assert_not_called()


def test_unauthorized_request_skips_llm():

    pipeline = create_pipeline()

    pipeline.generator.context_builder.build_context.return_value = {
        "tables": {
            "identities": {},
            "entitlements": {}
        }
    }

    result = pipeline.run(
        question="Which employees have critical access?",
        role="VIEWER"
    )

    assert result["success"] is False
    assert result["status"] == "ACCESS_DENIED"
    assert result["attempts"] == 0
    assert result["metrics"]["total_tokens"] == 0

    pipeline.generator.generate_sql.assert_not_called()

    pipeline.executor.execute.assert_not_called()
