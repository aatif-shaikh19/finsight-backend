"""Transaction routes — CRUD operations with role-based access."""

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.core.dependencies import get_db, get_current_user, require_role
from app.models.user import User
from app.schemas.common import MessageResponse, PaginatedResponse
from app.schemas.transaction import (
    TransactionCreate,
    TransactionFilter,
    TransactionResponse,
    TransactionUpdate,
)
from app.services import transaction_service

router = APIRouter(tags=["Transactions"])


@router.post("/", status_code=status.HTTP_201_CREATED, response_model=TransactionResponse)
async def create_transaction(
    data: TransactionCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """Create a new financial transaction. Admin only."""
    return transaction_service.create_transaction(db, data, current_user.id)


# Filters: type, category, date_from, date_to, min_amount, max_amount, search, page, page_size
@router.get("/", response_model=PaginatedResponse[TransactionResponse])
async def list_transactions(
    filters: TransactionFilter = Depends(),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """List transactions with optional filters. All authenticated users."""
    transactions, total = transaction_service.get_transactions(db, filters)
    return PaginatedResponse(
        items=transactions,
        total=total,
        page=filters.page,
        page_size=filters.page_size,
    )


@router.get("/{txn_id}", response_model=TransactionResponse)
async def get_transaction(
    txn_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Get a single transaction by ID. All authenticated users."""
    return transaction_service.get_transaction_or_404(db, txn_id)


@router.put("/{txn_id}", response_model=TransactionResponse)
async def update_transaction(
    txn_id: int,
    data: TransactionUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """Update a transaction's fields. Admin only."""
    return transaction_service.update_transaction(db, txn_id, data)


@router.delete("/{txn_id}", response_model=MessageResponse)
async def delete_transaction(
    txn_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("admin")),
):
    """Soft delete a transaction (marks as deleted, not removed from DB). Admin only."""
    transaction_service.soft_delete_transaction(db, txn_id)
    return MessageResponse(message=f"Transaction {txn_id} deleted successfully")
