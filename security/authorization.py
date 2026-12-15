
from sqlglot import parse_one, exp
from sqlglot.optimizer.scope import traverse_scope


class AuthorizationService:

    ROLE_PERMISSIONS = {

        "ADMIN": {
            "identities",
            "applications",
            "application_accounts",
            "roles",
            "identity_roles",
            "entitlements",
            "role_entitlements",
            "identity_entitlements",
            "access_requests",
            "approvals"
        },

        "ANALYST": {
            "identities",
            "applications",
            "application_accounts",
            "roles",
            "identity_roles",
            "entitlements",
            "role_entitlements",
            "identity_entitlements"
        },

        "VIEWER": {
            "identities",
            "applications"
        }
    }

    RESTRICTED_COLUMNS = {
        "ADMIN": set(),
        "ANALYST": {"email"},
        "VIEWER": {"email"}
    }

    def authorize_tables(
        self,
        role: str,
        tables: list[str]
    ) -> bool:

        allowed_tables = self.ROLE_PERMISSIONS.get(
            role, set()
        )

        requested_tables = {
            table.lower().replace('"', "").split(".")[-1]
            for table in tables
        }

        return bool(requested_tables) and (
            requested_tables.issubset(allowed_tables)
        )

    def authorize_columns(
        self,
        role: str,
        sql: str
    ) -> bool:

        if role not in self.RESTRICTED_COLUMNS:
            return False

        restricted = self.RESTRICTED_COLUMNS[role]

        if not restricted:
            return True

        try:

            statement = parse_one(
                sql,
                read="postgres"
            )

            for column in statement.find_all(exp.Column):

                if column.name.lower() in restricted:
                    return False

            for star in statement.find_all(exp.Star):

                if not isinstance(star.parent, exp.Count):
                    return False

            return True

        except Exception:

            return False
