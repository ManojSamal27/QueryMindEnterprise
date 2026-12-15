# QueryMind Enterprise

### Secure AI-Powered Text-to-SQL Platform

QueryMind Enterprise is an enterprise-oriented AI platform that enables users to interact with relational databases using natural language while incorporating security, governance, business rules, and automated evaluation.

The initial implementation focuses on Identity and Access Management (IAM), allowing users to retrieve identity, application, role, entitlement, and access-related information without writing SQL manually.

## 1. Problem Statement

Enterprise databases contain complex schemas, relationships, and business rules. Retrieving information often requires technical expertise and knowledge of SQL.

Traditional LLM-based SQL generation introduces challenges such as:

- SQL hallucinations
- Unauthorized data access
- Incorrect table relationships
- Destructive SQL generation
- Sensitive data exposure
- Incorrect business rule interpretation
- Lack of auditability

QueryMind Enterprise addresses these challenges through a controlled, multi-layered Text-to-SQL architecture.

## 2. Key Features

- Natural language to SQL generation
- Dynamic database schema discovery
- Keyword-based intelligent schema retrieval
- Foreign key relationship resolution
- Business glossary and business rule engine
- LLM provider abstraction
- Google Gemini integration
- AST-based SQL validation using SQLGlot
- Automated SQL correction and retry
- Read-only PostgreSQL execution
- Role-based access control (RBAC)
- Column-level authorization
- Pre-generation and post-generation authorization
- Structured audit logging
- Token consumption and latency tracking
- FastAPI REST backend
- Streamlit conversational interface
- Automated evaluation framework

## 3. System Architecture

```mermaid
flowchart TD
    A[User] --> B[Streamlit Frontend]
    B --> C[FastAPI Backend]
    C --> D[Authentication]
    D --> E[Query Pipeline]
    E --> F[Schema Retrieval]
    F --> G[Business Rule Engine]
    G --> H[Relationship Resolver]
    H --> I[Pre-generation Authorization]
    I --> J[Context Builder]
    J --> K[Gemini LLM]
    K --> L[SQL Validation]
    L --> M{Validation Passed?}
    M -->|Correctable Error| N[SQL Correction Retry]
    N --> K
    M -->|Security Violation| O[Reject Request]
    M -->|Yes| P[Table and Column Authorization]
    P --> Q[Read-only SQL Executor]
    Q --> R[(PostgreSQL)]
    R --> S[Query Results]
    S --> B
    C --> T[Audit Logging]
```

## 4. Technology Stack

| Component | Technology |
|---|---|
| Programming Language | Python |
| Large Language Model | Google Gemini |
| LLM SDK | Google GenAI |
| Database | PostgreSQL |
| Database Hosting | Neon |
| Database Driver | Psycopg |
| SQL Parsing and Validation | SQLGlot |
| Backend | FastAPI |
| Frontend | Streamlit |
| Data Processing | Pandas |
| Testing | Pytest |
| Version Control | Git and GitHub |

## 5. IAM Database Model

The initial implementation uses ten relational tables containing synthetic IAM data.

| Table | Purpose |
|---|---|
| identities | Employee and user information |
| applications | Enterprise application information |
| application_accounts | User application accounts |
| roles | Business and technical roles |
| identity_roles | User-to-role assignments |
| entitlements | Application permissions |
| role_entitlements | Role-to-entitlement mappings |
| identity_entitlements | Direct user permissions |
| access_requests | Access request information |
| approvals | Access request approvals |

The schema contains 13 foreign key relationships.

## 6. Example Queries

Users can ask questions such as:

- How many employees are there?
- Which employees have critical access?
- Show employee IDs of inactive employees.
- How many applications are there?
- How many pending access requests are there?
- Which employees have direct access?

The system retrieves relevant schema metadata, applies applicable business rules, generates SQL, validates permissions, and executes approved queries.

## 7. Security Architecture

QueryMind Enterprise implements multiple security layers:

| Security Layer | Purpose |
|---|---|
| API Key Authentication | Authenticate demo users |
| Role-Based Authorization | Restrict accessible tables |
| Column-Level Authorization | Protect restricted columns |
| Pre-generation Authorization | Reject known unauthorized table requests before LLM invocation |
| SQL Statement Validation | Block unsupported and destructive SQL statements |
| Schema Validation | Reject unknown tables and columns |
| Function Validation | Restrict SQL functions |
| Query Row Limits | Limit returned records |
| Read-only Database User | Prevent database modifications |
| Statement Timeout | Restrict database execution time |
| Audit Logging | Record query processing outcomes |

The application supports three demonstration roles: ADMIN, ANALYST, and VIEWER.

## 8. SQL Correction Mechanism

The system supports bounded SQL correction retries.

When a correctable SQL validation error occurs, the generated SQL and validation feedback are provided to the LLM to generate a corrected query.

Security violations are not eligible for SQL correction retries.

## 9. Project Structure

```text
QueryMindEnterprise/
├── api/
├── audit/
├── config/
├── database/
├── evaluation/
├── frontend/
├── llm/
├── pipeline/
├── schema/
├── security/
├── tests/
├── validation/
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## 10. Installation and Setup

### Clone the repository

```bash
git clone https://github.com/ManojSamal27/QueryMindEnterprise.git
cd QueryMindEnterprise
```

### Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Install dependencies

```bash
pip install -r requirements.txt
```

### Configure environment variables

Create a local `.env` file using `.env.example` as a reference.

Configure:

- PostgreSQL connection details
- Read-only database credentials
- Gemini API key and model
- API authentication keys
- SQL execution limits

A PostgreSQL database containing the required IAM schema and synthetic data must be provisioned before executing queries.

### Start the backend

```bash
python -m uvicorn api.main:app --host 127.0.0.1 --port 8000
```

API documentation:

http://127.0.0.1:8000/docs

### Start the frontend

Open another terminal with the virtual environment activated.

```bash
python -m streamlit run frontend/app.py
```

Application URL:

http://localhost:8501

## 11. Testing and Evaluation

The project includes deterministic regression tests and live LLM evaluation.

| Test Category | Test Cases | Verified Result |
|---|---:|---|
| Security Regression | 37 | 37 Passed |
| Pipeline Workflow | 4 | 4 Passed |
| Live AI Evaluation | 14 | Variable across runs |
| Total | 55 | 41 deterministic tests passed |

### Run regression tests

```bash
python -m pytest tests/ -q
```

### Run live AI evaluation

```bash
python -m evaluation.evaluator
```

The live evaluation framework covers:

- Functional correctness
- Business rule compliance
- Authentication
- Table-level authorization
- Column-level authorization
- Prompt injection scenarios

Live evaluation reports capture HTTP status, execution latency, token consumption, and SQL generation attempts.

Intermittent Gemini HTTP 503 errors have been observed during live evaluation. The latest recorded live evaluation passed 10 out of 14 cases.

## 12. Observability

The application captures operational metrics including:

- LLM input tokens
- LLM output tokens
- Total reported tokens
- SQL generation latency
- Database execution latency
- End-to-end processing time
- SQL correction attempts
- Query processing status

Failed generation requests may not capture complete token and attempt metrics.

## 13. Known Limitations

- External LLM availability affects live query reliability.
- LLM-generated SQL may be semantically incorrect despite passing structural validation.
- Schema retrieval currently uses keyword-based matching.
- The current implementation uses shared demonstration API keys rather than individual enterprise identities.
- Database-level row security is not implemented.
- Audit logs are stored locally and are not tamper-resistant.
- Role-aware schema filtering is not implemented.
- The implementation has been demonstrated using ten IAM tables. Larger schema scalability requires further validation.

## 14. Future Enhancements

### QM-CR-001 — LLM Provider Reliability Enhancement

**Target Release:** v1.1

**Status:** Deferred

Planned improvements:

- Automatic retry for transient LLM API failures
- Exponential backoff with jitter
- Configurable API retry limits
- Improved upstream error classification
- Controlled service-unavailable responses
- Automated provider resilience testing

Additional future enhancements include enterprise SSO, role-aware schema filtering, database-level access isolation, centralized observability, and large-scale schema evaluation.

## 15. Project Status

Version: 1.0.0

Status: Feature-complete portfolio implementation

Domain: Identity and Access Management

Architecture: Modular, enterprise-oriented Text-to-SQL

This project demonstrates practical AI engineering, secure SQL generation, backend development, database integration, security controls, and LLM evaluation.

It uses synthetic IAM data and is intended for learning, demonstration, and portfolio purposes. It is not certified for production enterprise workloads.

## 16. Author

Manoj Kumar Samal

GitHub: https://github.com/ManojSamal27
