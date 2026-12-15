
import os
import time
import logging

from dotenv import load_dotenv

from llm.gemini_provider import GeminiProvider
from llm.sql_generator import SQLGenerator, CannotAnswerError
from database.sql_executor import SQLExecutor
from validation.sql_validator import SQLValidator
from pipeline.retry_policy import RetryPolicy
from security.authorization import AuthorizationService



load_dotenv()

logger = logging.getLogger(__name__)


class QueryPipeline:

    def __init__(self):

        self.provider = GeminiProvider()
        self.generator = SQLGenerator(self.provider)
        self.executor = SQLExecutor()

        self.validator = SQLValidator(
            max_rows=int(os.getenv("MAX_QUERY_ROWS", "1000"))
        )

        self.retry_policy = RetryPolicy()
        self.authorization = AuthorizationService()

        self.max_attempts = int(
            os.getenv("MAX_SQL_ATTEMPTS", "3")
        )

        if not 1 <= self.max_attempts <= 3:
            raise ValueError(
                "MAX_SQL_ATTEMPTS must be 1 to 3."
            )

    def run(self, question: str, role: str):

        start_time = time.perf_counter()

        previous_sql = ""
        validation_feedback = ""

        total_input_tokens = 0
        total_output_tokens = 0
        total_tokens = 0
        total_generation_time = 0

        attempt_history = []

        if role not in self.authorization.ROLE_PERMISSIONS:

            return {
                "success": False,
                "question": question,
                "status": "ACCESS_DENIED",
                "error": "Invalid user role.",
                "attempts": 0
            }

        
        try:

            # Pre-generation authorization
            context = self.generator.context_builder.build_context(
                question
            )

            required_tables = list(context["tables"])

            if not self.authorization.authorize_tables(
                role=role,
                tables=required_tables
            ):

                return {
                    "success": False,
                    "question": question,
                    "status": "ACCESS_DENIED",
                    "error": (
                        "Your role does not have permission "
                        "to access the requested data."
                    ),
                    "tables": required_tables,
                    "attempts": 0,
                    "metrics": {
                        "input_tokens": 0,
                        "output_tokens": 0,
                        "total_tokens": 0,
                        "generation_time": 0,
                        "total_time": round(
                            time.perf_counter() - start_time, 2
                        )
                    }
                }

            for attempt in range(1, self.max_attempts + 1):


                generation = self.generator.generate_sql(
                    question=question,
                    previous_sql=previous_sql,
                    validation_feedback=validation_feedback
                )

                total_input_tokens += generation.input_tokens
                total_output_tokens += generation.output_tokens
                total_tokens += generation.total_tokens
                total_generation_time += (
                    generation.latency_seconds
                )

                validation = self.validator.validate(
                    generation.sql
                )

                attempt_history.append({
                    "attempt": attempt,
                    "valid": validation.is_valid
                })

                metrics = {
                    "provider": generation.provider,
                    "model": generation.model,
                    "input_tokens": total_input_tokens,
                    "output_tokens": total_output_tokens,
                    "total_tokens": total_tokens,
                    "generation_time": round(
                        total_generation_time, 2
                    ),
                    "total_time": round(
                        time.perf_counter() - start_time, 2
                    )
                }

                if validation.is_valid:

                    authorized = (
                        self.authorization.authorize_tables(
                            role=role,
                            tables=validation.tables
                        )
                    )

                    if not authorized:

                        return {
                            "success": False,
                            "question": question,
                            "status": "ACCESS_DENIED",
                            "error": (
                                "Your role does not have "
                                "permission to access the "
                                "requested data."
                            ),
                            "tables": validation.tables,
                            "attempts": attempt,
                            "metrics": metrics
                        }
                    if not self.authorization.authorize_columns(
                    role=role,
                    sql=validation.validated_sql
                        ):

                        return {
                        "success": False,
                        "question": question,
                        "status": "ACCESS_DENIED",
                        "error": (
                            "Your role does not have permission "
                            "to access the requested columns."
                        ),
                        "tables": validation.tables,
                        "attempts": attempt,
                        "metrics": metrics
                        }
                    execution = self.executor.execute(
                        validation.validated_sql
                    )

                    metrics["execution_time"] = (
                        execution.execution_time
                    )

                    metrics["total_time"] = round(
                        time.perf_counter() - start_time, 2
                    )

                    return {
                        "success": execution.success,
                        "question": question,
                        "status": (
                            "SUCCESS"
                            if execution.success
                            else "EXECUTION_FAILED"
                        ),
                        "generated_sql": generation.sql,
                        "validated_sql": validation.validated_sql,
                        "tables": validation.tables,
                        "columns": execution.columns,
                        "rows": execution.rows,
                        "row_count": execution.row_count,
                        "attempts": attempt,
                        "attempt_history": attempt_history,
                        "error": (
                            None if execution.success
                            else "Database execution failed."
                        ),
                        "metrics": metrics
                    }

                can_retry = self.retry_policy.should_retry(
                    validation.errors
                )

                if not can_retry or attempt == self.max_attempts:

                    return {
                        "success": False,
                        "question": question,
                        "status": "VALIDATION_FAILED",
                        "error": "SQL validation failed.",
                        "attempts": attempt,
                        "metrics": metrics
                    }

                previous_sql = generation.sql

                validation_feedback = "; ".join(
                    validation.errors
                )[:1500]
        except CannotAnswerError:

            return {
                "success": False,
                "question": question,
                "status": "VALIDATION_FAILED",
                "error": (
                    "The request cannot be processed safely "
                    "using the available database schema."
                ),
                "attempts": len(attempt_history) + 1
            }

        except CannotAnswerError as error:
            logger.warning(
                "Query cannot be answered safely. Error: %s",
                str(error)
            )

            return {
                "success": False,
                "question": question,
                "status": "PROCESSING_FAILED",
                "error": "Query processing failed.",
                "attempts": len(attempt_history)
            }


if __name__ == "__main__":

    print(
        "QueryMind security is enforced through FastAPI."
    )

    print(
        "Start the API server to execute queries."
    )
