from sqlalchemy import text

from bank.db import SessionLocal, engine
from bank.models import Payment
from bank.reports import payment_report
from scripts.transactions_demo import create_pair


def explain():
    with engine.begin() as conn:
        conn.execute(text("CREATE TEMP TABLE plan_sample (status text, created_at timestamptz) ON COMMIT DROP"))
        conn.execute(text("""
            INSERT INTO plan_sample
            SELECT CASE WHEN n % 100 = 0 THEN 'pending' ELSE 'posted' END,
                   now() - n * interval '1 second'
            FROM generate_series(1, 20000) AS n
        """))
        conn.execute(text("ANALYZE plan_sample"))
        query = text("""
            EXPLAIN (ANALYZE, BUFFERS)
            SELECT created_at FROM plan_sample WHERE status = 'pending' ORDER BY created_at LIMIT 20
        """)
        print("before:\n" + "\n".join(conn.scalars(query)))
        conn.execute(text("CREATE INDEX plan_pending_idx ON plan_sample (created_at) WHERE status = 'pending'"))
        print("after:\n" + "\n".join(conn.scalars(query)))


if __name__ == "__main__":
    account_id, _ = create_pair()
    with SessionLocal.begin() as session:
        session.add_all([
            Payment(account_id=account_id, amount=amount, details={"channel": "web"}, tags=["demo"])
            for amount in (10, 20, 30)
        ])
        rows = session.execute(payment_report(account_id, channel="web", tag="demo")).all()
        totals = [row.running_total for row in rows]
        assert totals == [10, 30, 60]
        print("running totals:", totals)
    explain()
