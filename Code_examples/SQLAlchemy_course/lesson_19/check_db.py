import psycopg

from bank.config import connection_params


if __name__ == "__main__":
    with psycopg.connect(**connection_params) as conn:
        row = conn.execute("SELECT version()").fetchone()
        assert row is not None
        print(row[0])
