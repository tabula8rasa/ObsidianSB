import os

from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from bank.db import url

async_engine = create_async_engine(
    url,
    echo=os.getenv("SQL_ECHO") == "1",
    pool_size=int(os.getenv("POOL_SIZE", "5")),
    max_overflow=int(os.getenv("MAX_OVERFLOW", "5")),
    pool_pre_ping=True,
    pool_recycle=1800,
)
AsyncSessionLocal = async_sessionmaker(async_engine, expire_on_commit=False)
