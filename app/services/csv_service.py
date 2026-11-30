import csv
import io
from datetime import datetime
from typing import Dict, Any, List
from sqlalchemy.orm import Session
from app.database.models import Transaction

VALID_TYPES = {"INCOME", "EXPENSE"}
VALID_PAYMENT_METHODS = {"CASH", "UPI", "CARD", "BANK_TRANSFER", "OTHER"}

class CSVImportService:
    @staticmethod
    def process_csv(db: Session, user_id: int, file_content: bytes) -> Dict[str, Any]:
        """
        Parses and validates CSV content line by line, inserting valid records for the user.
        """
        try:
            text = file_content.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = file_content.decode("latin-1")

        csv_file = io.StringIO(text)
        reader = csv.DictReader(csv_file)

        if not reader.fieldnames:
            return {
                "total_rows": 0,
                "successful_rows": 0,
                "failed_rows": 0,
                "errors": ["CSV file is empty or invalid format"]
            }

        # Normalize field names (strip whitespace and lower case)
        header_map = {name.strip().lower(): name for name in reader.fieldnames}
        
        required_cols = {"date", "amount", "type", "category"}
        if not required_cols.issubset(set(header_map.keys())):
            missing = required_cols - set(header_map.keys())
            return {
                "total_rows": 0,
                "successful_rows": 0,
                "failed_rows": 0,
                "errors": [f"Missing required columns in CSV header: {', '.join(missing)}"]
            }

        total_rows = 0
        successful_rows = 0
        failed_rows = 0
        errors: List[str] = []
        new_transactions: List[Transaction] = []

        for row_num, raw_row in enumerate(reader, start=2):  # Header is row 1
            total_rows += 1
            row = {k.strip().lower(): (v.strip() if v else "") for k, v in raw_row.items() if k}

            row_errors = []

            # 1. Date Validation
            raw_date = row.get("date", "")
            tx_date = None
            date_formats = ["%Y-%m-%d", "%d-%m-%Y", "%m/%d/%Y", "%d/%m/%Y", "%Y/%m/%d"]
            for fmt in date_formats:
                try:
                    tx_date = datetime.strptime(raw_date, fmt).date()
                    break
                except ValueError:
                    pass
            if not tx_date:
                row_errors.append(f"Invalid date format '{raw_date}' (Expected YYYY-MM-DD)")

            # 2. Type Validation
            raw_type = row.get("type", "").upper()
            if raw_type not in VALID_TYPES:
                row_errors.append(f"Invalid type '{raw_type}' (Must be INCOME or EXPENSE)")

            # 3. Amount Validation
            raw_amount = row.get("amount", "")
            amount = 0.0
            try:
                amount = float(raw_amount.replace(",", "").replace("$", "").replace("₹", ""))
                if amount <= 0:
                    row_errors.append("Amount must be greater than 0")
            except ValueError:
                row_errors.append(f"Invalid amount value '{raw_amount}'")

            # 4. Category Validation
            raw_category = row.get("category", "").title()
            if not raw_category:
                row_errors.append("Category cannot be empty")

            # 5. Payment Method & Description
            raw_pm = row.get("payment_method", "").upper()
            payment_method = raw_pm if raw_pm in VALID_PAYMENT_METHODS else "OTHER"
            description = row.get("description", "")

            if row_errors:
                failed_rows += 1
                errors.append(f"Row {row_num}: " + "; ".join(row_errors))
            else:
                successful_rows += 1
                new_transactions.append(Transaction(
                    user_id=user_id,
                    type=raw_type,
                    amount=amount,
                    category=raw_category,
                    description=description,
                    transaction_date=tx_date,
                    payment_method=payment_method,
                    source="CSV"
                ))

        if new_transactions:
            db.add_all(new_transactions)
            db.commit()

        return {
            "total_rows": total_rows,
            "successful_rows": successful_rows,
            "failed_rows": failed_rows,
            "errors": errors
        }
