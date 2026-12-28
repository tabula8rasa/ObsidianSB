from sqlalchemy.dialects.postgresql import insert

from bank.models import OperationRequest
from bank.rules import BankError


class RequestConflict(BankError):
    pass


class RequestRepository:
    def __init__(self, session):
        self.session = session

    def execute_once(self, key, signature, execute):
        if not key or len(key) > 128:
            raise BankError("request key must contain 1 to 128 characters")
        stmt = insert(OperationRequest).values(key=key, signature=signature)
        claimed = self.session.scalar(stmt.on_conflict_do_nothing(
            index_elements=[OperationRequest.key]
        ).returning(OperationRequest.key))
        request = self.session.get(OperationRequest, key)
        if claimed is None:
            if request.signature != signature:
                raise RequestConflict("request key already used with different parameters")
            return request.result_id
        request.result_id = execute()
        return request.result_id
