"""Apply additive schema updates for existing PostgreSQL databases (create_all does not ALTER)."""

import logging

from sqlalchemy import inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.exc import ProgrammingError

logger = logging.getLogger(__name__)


def run_migrations(engine: Engine) -> None:
    dialect = engine.dialect.name
    if dialect != "postgresql":
        logger.info("Skipping SQL migrations (dialect=%s; new installs use create_all)", dialect)
        return

    # Idempotent DDL may error when columns already exist. In PostgreSQL a failed statement
    # aborts the whole transaction; AUTOCOMMIT makes each statement its own transaction.
    with engine.connect() as raw_conn:
        conn = raw_conn.execution_options(isolation_level="AUTOCOMMIT")
        insp = inspect(conn)
        if not insp.has_table("loans"):
            return

        def _add_column(sql: str, label: str) -> None:
            try:
                conn.execute(text(sql))
                logger.info("Migration: %s", label)
            except ProgrammingError as e:
                err = str(e).lower()
                if "already exists" not in err and "duplicate" not in err:
                    raise

        _add_column(
            "ALTER TABLE loans ADD COLUMN interest_rate_percent DOUBLE PRECISION NOT NULL DEFAULT 0",
            "added loans.interest_rate_percent",
        )

        insp = inspect(conn)
        cols = {c["name"] for c in insp.get_columns("loans")}
        if "total_repayable" not in cols:
            conn.execute(text("ALTER TABLE loans ADD COLUMN total_repayable DOUBLE PRECISION"))
            conn.execute(
                text(
                    """
                    UPDATE loans
                    SET total_repayable = ROUND(
                        (amount * (1 + COALESCE(interest_rate_percent, 0) / 100.0))::numeric, 2
                    )
                    WHERE total_repayable IS NULL
                    """
                )
            )
            conn.execute(text("ALTER TABLE loans ALTER COLUMN total_repayable SET NOT NULL"))
            logger.info("Migration: added loans.total_repayable (backfilled)")

        insp = inspect(conn)
        cols = {c["name"] for c in insp.get_columns("loans")}
        if "repayment_period_days" not in cols:
            conn.execute(text("ALTER TABLE loans ADD COLUMN repayment_period_days INTEGER"))
            conn.execute(text("UPDATE loans SET repayment_period_days = 30 WHERE repayment_period_days IS NULL"))
            conn.execute(text("ALTER TABLE loans ALTER COLUMN repayment_period_days SET NOT NULL"))
            logger.info("Migration: added loans.repayment_period_days")
        if "maturity_date" not in cols:
            conn.execute(
                text("ALTER TABLE loans ADD COLUMN maturity_date TIMESTAMP WITH TIME ZONE")
            )
            logger.info("Migration: added loans.maturity_date")
        if "rejected_at" not in cols:
            conn.execute(
                text("ALTER TABLE loans ADD COLUMN rejected_at TIMESTAMP WITH TIME ZONE")
            )
            logger.info("Migration: added loans.rejected_at")

        insp = inspect(conn)
        if insp.has_table("users"):
            ucols = {c["name"] for c in insp.get_columns("users")}
            if "email" not in ucols:
                conn.execute(text("ALTER TABLE users ADD COLUMN email VARCHAR(255)"))
                conn.execute(
                    text(
                        "CREATE UNIQUE INDEX IF NOT EXISTS ix_users_email_unique "
                        "ON users (email) WHERE email IS NOT NULL"
                    )
                )
                logger.info("Migration: added users.email")
