from bank.db import SessionLocal
from bank.models import Account, AccountMember, User


def demo():
    with SessionLocal() as session:
        alice, bob = User(name="Alice"), User(name="Bob")
        joint, personal = Account(owner="Family"), Account(owner="Alice")
        joint.memberships.extend([
            AccountMember(user=alice, role="owner"),
            AccountMember(user=bob, role="viewer"),
        ])
        personal.memberships.append(AccountMember(user=alice, role="owner"))
        session.add_all([joint, personal])
        session.flush()
        session.expire_all()
        print([(m.user.name, m.role) for m in joint.memberships])
        assert {m.account.id for m in alice.memberships} == {joint.id, personal.id}
        joint.memberships.remove(next(m for m in joint.memberships if m.user is bob))
        session.flush()
        assert session.get(AccountMember, (joint.id, bob.id)) is None
        assert session.get(User, bob.id) is bob
        # Closing the session rolls back the demo data.


if __name__ == "__main__":
    demo()
