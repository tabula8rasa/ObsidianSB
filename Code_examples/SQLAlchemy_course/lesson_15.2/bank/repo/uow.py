from sqlalchemy.exc import DBAPIError

from bank.db import SessionLocal
from bank.repo.repositories import AccountRepository, PaymentRepository, TransferRepository
from bank.repo.requests import RequestRepository


class Deadlock(RuntimeError):
    pass


class UnitOfWork:
    def __init__(self, session_factory=SessionLocal):
        self.session_factory = session_factory

    def __enter__(self):
        self.transaction = self.session_factory.begin()
        session = self.transaction.__enter__()
        self.accounts = AccountRepository(session)
        self.requests = RequestRepository(session)
        self.transfers = TransferRepository(session)
        self.payments = PaymentRepository(session)
        return self

    def __exit__(self, exc_type, exc, traceback):
        try:
            result = self.transaction.__exit__(exc_type, exc, traceback)
        except DBAPIError as error:
            self.raise_if_deadlock(error)
            raise
        self.raise_if_deadlock(exc)
        return result

    @staticmethod
    def raise_if_deadlock(error):
        if isinstance(error, DBAPIError) and getattr(error.orig, "sqlstate", None) == "40P01":
            raise Deadlock("PostgreSQL deadlock") from error
