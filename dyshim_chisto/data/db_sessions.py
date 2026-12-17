from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.orm import declarative_base, sessionmaker

Base = declarative_base()

engine = None
Session = None


def global_init(db_file):
    global engine, Session

    Path(db_file).parent.mkdir(exist_ok=True)

    engine = sa.create_engine(f"sqlite:///{db_file}",
                              connect_args={"check_same_thread": False})

    @sa.event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record):
        dbapi_connection.execute("PRAGMA foreign_keys = ON")

    Session = sessionmaker(bind=engine)

    from data import __all_models  # noqa: F401
    Base.metadata.create_all(engine)
