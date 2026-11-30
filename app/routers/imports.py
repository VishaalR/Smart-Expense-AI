import csv
import io
from fastapi import APIRouter, Depends, UploadFile, File, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.database.database import get_db
from app.database.models import User, Transaction
from app.services.csv_service import CSVImportService
from app.routers.deps import get_current_user

router = APIRouter(prefix="/api/import", tags=["CSV Import & Export"])

MAX_CSV_SIZE = 5 * 1024 * 1024  # 5 MB upload limit

@router.post("/csv")
async def import_transactions_csv(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Imports transactions from an uploaded CSV file.
    Validates date, type (INCOME/EXPENSE), amount (>0), and non-empty category.
    All imported records are attributed exclusively to the logged-in user.
    Max file size: 5 MB.
    """
    if not file.filename.lower().endswith(".csv"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File must be a .csv file"
        )

    content = await file.read()
    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded CSV file is empty"
        )

    if len(content) > MAX_CSV_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="CSV file exceeds the 5 MB upload limit"
        )

    result = CSVImportService.process_csv(db, current_user.id, content)
    return result


@router.get("/export/csv")
def export_transactions_csv(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Exports all transactions for the authenticated user as a downloadable CSV file.
    Only includes records belonging to the logged-in user.
    """
    txs = db.query(Transaction).filter(
        Transaction.user_id == current_user.id
    ).order_by(Transaction.transaction_date.desc()).all()

    output = io.StringIO()
    writer = csv.writer(output, quoting=csv.QUOTE_MINIMAL)
    writer.writerow(["date", "type", "category", "amount", "description", "payment_method", "source"])
    for tx in txs:
        writer.writerow([
            str(tx.transaction_date),
            tx.type,
            tx.category,
            f"{tx.amount:.2f}",
            tx.description or "",
            tx.payment_method,
            tx.source
        ])

    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=smartexpense_export_{current_user.id}.csv"}
    )
