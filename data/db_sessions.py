from sqlalchemy import create_engine, event
from sqlalchemy.orm import declarative_base, sessionmaker

from config import DATABASE_URL

Base = declarative_base()
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})


@event.listens_for(engine, "connect")
def enable_foreign_keys(connection, record):
    connection.execute("PRAGMA foreign_keys = ON")


Session = sessionmaker(bind=engine, expire_on_commit=False)


def create_session():
    return Session()


def init_db():
    from . import __all_models
    Base.metadata.create_all(engine)
