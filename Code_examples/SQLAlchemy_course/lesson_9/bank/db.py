import os

from sqlalchemy import URL, create_engine
from sqlalchemy.orm import sessionmaker

from bank.config import connection_params

url = URL.create(
    "postgresql+psycopg",
    username=connection_params["user"],
    password=connection_params["password"],
    host=connection_params["host"],
    port=connection_params["port"],
    database=connection_params["dbname"],
)
engine = create_engine(
    url,
    echo=os.getenv("SQL_ECHO") == "1",
    pool_size=int(os.getenv("POOL_SIZE", "5")),
    max_overflow=int(os.getenv("MAX_OVERFLOW", "5")),
    pool_pre_ping=True,
    pool_recycle=1800,
)

SessionLocal = sessionmaker(engine)
