# Database connection: the engine (talks to PostgreSQL) and get_db() (one session per request).
from sqlalchemy import MetaData, create_engine, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app import config

if not config.DATABASE_URL:
    raise RuntimeError("DATABASE_URL is missing. Copy backend/.env.example to backend/.env and fill it in.")

# pool_pre_ping checks the connection is alive before using it
engine = create_engine(config.DATABASE_URL, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


class Base(DeclarativeBase):
    """Parent class of every table in models.py. Every table goes into the app's own schema."""
    metadata = MetaData(schema=config.DB_SCHEMA)


def get_db():
    """Gives a route its own database session and always closes it afterwards."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def create_tables():
    """Creates the schema and any missing tables (existing tables and data are left alone)."""
    from app import models  # noqa: F401  (importing registers the tables on Base)

    with engine.begin() as connection:
        connection.execute(text(f'CREATE SCHEMA IF NOT EXISTS "{config.DB_SCHEMA}"'))
    Base.metadata.create_all(bind=engine)
    allow_admin_role()
    upgrade_reports_table()
    add_appointment_sessions()
    add_student_clear_flag()


def allow_admin_role():
    """Phase 9: tables made before then only allow 'student' and 'professor' as roles. Widen that rule once.
    (create_all never changes a table that already exists, so this has to be done by hand.)"""
    from app.models import ROLES, allowed_values

    with engine.begin() as connection:
        rule = connection.execute(text(
            "SELECT pg_get_constraintdef(c.oid) FROM pg_constraint c JOIN pg_namespace n ON n.oid = c.connamespace "
            "WHERE c.conname = 'users_role_valid' AND n.nspname = :schema"), {"schema": config.DB_SCHEMA}).scalar()
        if rule is None or "admin" in rule:
            return  # already up to date
        users = f'"{config.DB_SCHEMA}".users'
        connection.execute(text(f"ALTER TABLE {users} DROP CONSTRAINT users_role_valid"))
        connection.execute(text(f"ALTER TABLE {users} ADD CONSTRAINT users_role_valid CHECK ({allowed_values('role', ROLES)})"))


def upgrade_reports_table():
    """Reports can now come from students too (F21): add "who wrote it" and "what it was about", and allow a
    report without a request (a refused booking). Done once; create_all never changes an existing table."""
    with engine.begin() as connection:
        columns = set(connection.execute(text(
            "SELECT column_name FROM information_schema.columns WHERE table_schema = :schema AND table_name = 'reports'"),
            {"schema": config.DB_SCHEMA}).scalars())
        if not columns or "user_id" in columns:
            return  # no table yet (create_all makes it new), or already upgraded
        reports, users = f'"{config.DB_SCHEMA}".reports', f'"{config.DB_SCHEMA}".users'
        connection.execute(text(f"ALTER TABLE {reports} ADD COLUMN user_id INTEGER REFERENCES {users}(id) ON DELETE CASCADE"))
        connection.execute(text(f"ALTER TABLE {reports} ADD COLUMN context TEXT"))
        connection.execute(text(f"ALTER TABLE {reports} ALTER COLUMN appointment_id DROP NOT NULL"))


def add_appointment_sessions():
    """30-minute sessions (F8): each appointment gets its own start and end time, and the double-booking rule (R5)
    moves from "one per slot" to "one per session". Older appointments keep their whole slot's times. Done once."""
    with engine.begin() as connection:
        columns = set(connection.execute(text(
            "SELECT column_name FROM information_schema.columns WHERE table_schema = :schema AND table_name = 'appointments'"),
            {"schema": config.DB_SCHEMA}).scalars())
        if not columns or "start_time" in columns:
            return  # no table yet (create_all makes it new), or already upgraded
        schema = f'"{config.DB_SCHEMA}"'
        appointments, slots = f"{schema}.appointments", f"{schema}.schedule_slots"
        connection.execute(text(f"ALTER TABLE {appointments} ADD COLUMN start_time TIME, ADD COLUMN end_time TIME"))
        connection.execute(text(f"UPDATE {appointments} a SET start_time = s.start_time, end_time = s.end_time "
                                f"FROM {slots} s WHERE s.id = a.slot_id"))
        connection.execute(text(f"ALTER TABLE {appointments} ALTER COLUMN start_time SET NOT NULL, "
                                f"ALTER COLUMN end_time SET NOT NULL, "
                                f"ADD CONSTRAINT appointments_end_after_start CHECK (end_time > start_time)"))
        connection.execute(text(f"DROP INDEX IF EXISTS {schema}.appointments_no_double_booking"))
        connection.execute(text(f"CREATE UNIQUE INDEX appointments_one_booking_per_session ON {appointments} "
                                f"(slot_id, requested_date, start_time) WHERE status IN ('pending', 'approved')"))


def add_student_clear_flag():
    """F9: students can clear past appointments from their own list. Adds the "cleared" flag once."""
    with engine.begin() as connection:
        connection.execute(text(f'ALTER TABLE "{config.DB_SCHEMA}".appointments '
                                f"ADD COLUMN IF NOT EXISTS cleared_by_student BOOLEAN NOT NULL DEFAULT false"))
