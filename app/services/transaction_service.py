"""
Transaction service layer — all transaction-related database operations.

Every public function accepts a SQLAlchemy ``Session`` as its first
argument. Active records are always filtered by ``is_deleted == False``
unless the caller explicitly needs soft-deleted rows.
"""

from datetime import datetime

from app.core.exceptions import NotFoundException, BadRequestException
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.transaction import Transaction
from app.schemas.transaction import TransactionCreate, TransactionUpdate, TransactionFilter


# --------------------------------------------------------------------------- #
# Queries
# --------------------------------------------------------------------------- #

def get_transaction(db: Session, txn_id: int) -> Transaction | None:
    """Return an active (non-deleted) transaction by ID, or ``None``."""
    return (
        db.query(Transaction)
        .filter(Transaction.id == txn_id, Transaction.is_deleted == False)
        .first()
    )


def get_transaction_or_404(db: Session, txn_id: int) -> Transaction:
    """Return an active transaction or raise 404."""
    txn = get_transaction(db, txn_id)
    if txn is None:
        raise NotFoundException(f"Transaction with id {txn_id} not found")

    return txn


def get_transactions(
    db: Session,
    filters: TransactionFilter,
) -> tuple[list[Transaction], int]:
    """
    Return a filtered, paginated list of active transactions and the total count.

    Filters are applied dynamically based on which fields are not ``None``.
    """
    query = db.query(Transaction).filter(Transaction.is_deleted == False)

    if filters.txn_type:
        query = query.filter(Transaction.type == filters.txn_type)
    if filters.category:
        query = query.filter(Transaction.category.ilike(f"%{filters.category}%"))
    if filters.date_from:
        query = query.filter(Transaction.date >= filters.date_from)
    if filters.date_to:
        query = query.filter(Transaction.date <= filters.date_to)
    if filters.min_amount:
        query = query.filter(Transaction.amount >= filters.min_amount)
    if filters.max_amount:
        query = query.filter(Transaction.amount <= filters.max_amount)
    if filters.search:
        query = query.filter(Transaction.description.ilike(f"%{filters.search}%"))

    # Total count BEFORE pagination
    total = query.with_entities(func.count(Transaction.id)).scalar()

    # Paginate and order
    offset = (filters.page - 1) * filters.page_size
    transactions = (
        query.order_by(Transaction.date.desc(), Transaction.created_at.desc())
        .offset(offset)
        .limit(filters.page_size)
        .all()
    )

    return transactions, total


# --------------------------------------------------------------------------- #
# Mutations
# --------------------------------------------------------------------------- #

def create_transaction(
    db: Session,
    data: TransactionCreate,
    created_by: int,
) -> Transaction:
    """Create a new transaction owned by *created_by*."""
    txn = Transaction(**data.model_dump(by_alias=True), created_by=created_by)
    db.add(txn)
    db.commit()
    db.refresh(txn)
    return txn


def update_transaction(
    db: Session,
    txn_id: int,
    data: TransactionUpdate,
) -> Transaction:
    """
    Partially update a transaction.

    Raises 404 if not found, 400 if no fields are provided.
    """
    txn = get_transaction_or_404(db, txn_id)
    update_data = data.model_dump(exclude_none=True, by_alias=True)

    if not update_data:
        raise BadRequestException("No fields provided to update")

    for key, value in update_data.items():
        setattr(txn, key, value)

    db.commit()
    db.refresh(txn)
    return txn


def soft_delete_transaction(db: Session, txn_id: int) -> None:
    """Soft-delete a transaction (sets ``is_deleted=True``)."""
    txn = get_transaction_or_404(db, txn_id)
    txn.is_deleted = True
    txn.deleted_at = datetime.utcnow()
    db.commit()
