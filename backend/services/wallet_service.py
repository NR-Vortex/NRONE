from sqlalchemy import update
from backend.models import User, WalletTransaction


async def debit_wallet(session, user_id: int, amount: int, reference_id: str, description: str):
    if amount <= 0:
        raise ValueError("مبلغ نامعتبر است.")
    result = await session.execute(
        update(User).where(User.id == user_id, User.balance >= amount).values(balance=User.balance - amount)
    )
    if result.rowcount != 1:
        return False
    session.add(WalletTransaction(user_id=user_id, amount=-amount, transaction_type="debit", reference_id=reference_id, description=description))
    return True


async def credit_wallet(session, user_id: int, amount: int, reference_id: str, description: str):
    if amount <= 0:
        raise ValueError("مبلغ نامعتبر است.")
    await session.execute(update(User).where(User.id == user_id).values(balance=User.balance + amount))
    session.add(WalletTransaction(user_id=user_id, amount=amount, transaction_type="credit", reference_id=reference_id, description=description))
