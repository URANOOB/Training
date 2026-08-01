from alembic import context
from app.db import Base
import app.models  # noqa: F401

target_metadata = Base.metadata


def run_migrations_online():
    connectable = context.config.attributes.get("connection")
    with (
        connectable.connect()
        if connectable
        else context.engine_from_config(
            context.config.get_section(context.config.config_ini_section),
            prefix="sqlalchemy.",
        ).connect() as connection
    ):
        context.configure(connection=connection, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    context.configure(
        url=context.config.get_main_option("sqlalchemy.url"),
        target_metadata=target_metadata,
    )
    context.run_migrations()
else:
    run_migrations_online()
