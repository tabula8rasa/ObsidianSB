from sqlalchemy import event, select
from sqlalchemy.orm import Session, joinedload, selectinload

from bank.db import engine
from bank.models import Account, Payment, User


def compare():
    counts = []

    def count(conn, cursor, statement, parameters, context, executemany):
        if statement.lstrip().upper().startswith("SELECT"):
            counts[-1] += 1

    with engine.connect() as conn:
        transaction = conn.begin()
        try:
            with Session(conn, join_transaction_mode="create_savepoint") as session:
                users = [
                    User(name=f"Example {n}", accounts=[Account(owner=f"Owner {n}", payments=[Payment(amount=1)])])
                    for n in range(3)
                ]
                session.add_all(users)
                session.flush()
                ids = [user.id for user in users]
                session.commit()
            event.listen(conn, "before_cursor_execute", count)
            try:
                base = select(User).where(User.id.in_(ids))
                for stmt in (
                    base,
                    base.options(selectinload(User.accounts).selectinload(Account.payments)),
                    base.options(joinedload(User.accounts).joinedload(Account.payments)),
                ):
                    counts.append(0)
                    with Session(conn) as session:
                        users = session.scalars(stmt).unique().all()
                        assert sum(p.amount for u in users for a in u.accounts for p in a.payments) == 3
            finally:
                event.remove(conn, "before_cursor_execute", count)
        finally:
            transaction.rollback()
    return counts


if __name__ == "__main__":
    print(dict(zip(("lazy", "selectinload", "joinedload"), compare())))
