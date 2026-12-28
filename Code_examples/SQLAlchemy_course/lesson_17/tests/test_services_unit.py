from contextlib import nullcontext
from types import SimpleNamespace

import pytest

from bank.repo.uow import Deadlock
from bank.rules import BankError
from bank.services.transfer import transfer


def test_transfer_checks_and_retry():
    rows = {1: SimpleNamespace(balance=15), 2: SimpleNamespace(balance=0)}
    calls = []

    def add(source, target, amount):
        calls.append((source, target, amount))
        return 5

    context = nullcontext(SimpleNamespace(
        accounts=SimpleNamespace(lock=lambda *ids: rows),
        transfers=SimpleNamespace(add=add),
    ))
    attempts = iter([None, context, context])

    def unit_of_work():
        result = next(attempts)
        if result is None:
            raise Deadlock("first attempt")
        return result

    assert transfer(1, 2, 10, uow_factory=unit_of_work) == 5
    with pytest.raises(BankError):
        transfer(1, 2, 6, uow_factory=unit_of_work)
    assert calls == [(1, 2, 10)]
    assert [rows[1].balance, rows[2].balance] == [5, 10]
