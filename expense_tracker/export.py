import csv
import json
from datetime import datetime
from pathlib import Path

from .entities import Transaction


def export_transactions(transactions: list[Transaction], fmt: str, export_dir: str) -> Path:
    export_path = Path(export_dir)
    export_path.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = export_path / f"transactions_{timestamp}.{fmt}"

    rows = [
        {
            "id": t.id,
            "date": t.date.isoformat(),
            "type": t.transaction_type.value,
            "category": t.category,
            "amount": t.amount,
            "description": t.description,
        }
        for t in transactions
    ]

    if fmt == "csv":
        with open(filepath, "w", encoding="utf-8", newline="") as f:
            if rows:
                writer = csv.DictWriter(f, fieldnames=rows[0].keys())
                writer.writeheader()
                writer.writerows(rows)
    elif fmt == "json":
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(rows, f, indent=2, ensure_ascii=False)
    else:
        raise ValueError(f"Непідтримуваний формат експорту: {fmt}")

    return filepath
