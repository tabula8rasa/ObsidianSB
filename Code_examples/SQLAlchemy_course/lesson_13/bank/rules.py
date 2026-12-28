class BankError(ValueError):
    pass


def check_amount(amount: int) -> None:
    if type(amount) is not int or not 0 < amount <= 2**63 - 1:
        raise BankError("amount must be a positive integer in minor units")


def check_transfer(from_id: int, to_id: int, amount: int) -> None:
    check_amount(amount)
    if from_id == to_id:
        raise BankError("source and destination must differ")
