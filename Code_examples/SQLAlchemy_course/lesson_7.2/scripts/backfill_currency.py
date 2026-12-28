from sqlalchemy import text

from bank.db import engine


def backfill(batch_size=100):
    updated = 0
    while True:
        with engine.begin() as conn:
            batch = conn.execute(text("""
                UPDATE accounts SET currency = 'RUB'
                WHERE currency IS NULL AND id IN (
                    SELECT id FROM accounts WHERE currency IS NULL
                    ORDER BY id LIMIT :size
                )
            """), {"size": batch_size}).rowcount
        updated += batch
        if batch == 0:
            return updated


if __name__ == "__main__":
    print("Обновлено счетов:", backfill())
