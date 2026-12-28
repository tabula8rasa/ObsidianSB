from sqlalchemy import select
from sqlalchemy.schema import CreateTable

from bank.db import engine
from bank.models import Account, Payment, Transfer


if __name__ == "__main__":
    for model in (Account, Payment, Transfer):
        print(CreateTable(model.__table__).compile(engine))
        print(select(model).compile(engine))
