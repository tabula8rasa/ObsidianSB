from sqlalchemy import text

from bank.db import engine


if __name__ == "__main__":
    with engine.connect() as conn:
        value = conn.execute(text("SELECT 1")).scalar_one()
        assert value == 1
        print(value, conn.execute(text("SELECT version()")).scalar_one())
