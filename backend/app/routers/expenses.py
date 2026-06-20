from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import ManualExpense
from app.schemas import ManualExpenseCreate, ManualExpenseOut

router = APIRouter(prefix="/api/expenses", tags=["expenses"])


@router.get("", response_model=list[ManualExpenseOut])
def list_expenses(
    days: int = Query(365, ge=1, le=3650), db: Session = Depends(get_db)
):
    since = datetime.now(timezone.utc) - timedelta(days=days)
    rows = (
        db.query(ManualExpense)
        .filter(
            (ManualExpense.occurred_at >= since) | 
            (ManualExpense.occurred_at.isnot(None))
        )
        .order_by(ManualExpense.occurred_at.desc())
        .all()
    )
    # Filter out rows with NULL occurred_at
    rows = [r for r in rows if r.occurred_at is not None]
    return [ManualExpenseOut.model_validate(r) for r in rows]


@router.post("", response_model=ManualExpenseOut, status_code=201)
def create_expense(payload: ManualExpenseCreate, db: Session = Depends(get_db)):
    expense = ManualExpense(
        label=payload.label,
        category=payload.category,
        amount=payload.amount,
        currency=payload.currency,
        note=payload.note,
        occurred_at=payload.occurred_at or datetime.now(timezone.utc),
    )
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return ManualExpenseOut.model_validate(expense)


@router.delete("/{expense_id}", status_code=204)
def delete_expense(expense_id: int, db: Session = Depends(get_db)):
    expense = db.query(ManualExpense).filter(ManualExpense.id == expense_id).first()
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    db.delete(expense)
    db.commit()
    return None


@router.put("/{expense_id}", response_model=ManualExpenseOut)
def update_expense(
    expense_id: int, payload: ManualExpenseCreate, db: Session = Depends(get_db)
):
    expense = db.query(ManualExpense).filter(ManualExpense.id == expense_id).first()
    if not expense:
        raise HTTPException(status_code=404, detail="Expense not found")
    
    expense.label = payload.label
    expense.category = payload.category
    expense.amount = payload.amount
    expense.currency = payload.currency
    expense.note = payload.note
    expense.occurred_at = payload.occurred_at
        
    db.commit()
    db.refresh(expense)
    return ManualExpenseOut.model_validate(expense)

