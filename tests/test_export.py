import csv
import json

import pytest

from expense_tracker.export import export_transactions


def test_export_csv_writes_header_and_rows(tmp_path, sample_transactions):
    path = export_transactions(sample_transactions, "csv", str(tmp_path))

    with open(path, encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))

    assert list(rows[0].keys()) == ["id", "date", "type", "category", "amount", "description"]
    assert len(rows) == 3
    assert rows[0]["description"] == "Обід"
    assert rows[1]["type"] == "income"
    assert float(rows[2]["amount"]) == 900


def test_export_json_writes_list_of_records(tmp_path, sample_transactions):
    path = export_transactions(sample_transactions, "json", str(tmp_path))

    data = json.loads(path.read_text(encoding="utf-8"))

    assert len(data) == 3
    assert data[0] == {
        "id": 1,
        "date": "2024-03-15",
        "type": "expense",
        "category": "Food",
        "amount": 350,
        "description": "Обід",
    }


def test_export_json_keeps_unicode_readable(tmp_path, expense):
    path = export_transactions([expense], "json", str(tmp_path))
    assert "Обід" in path.read_text(encoding="utf-8")


def test_export_csv_of_empty_list_creates_empty_file(tmp_path):
    path = export_transactions([], "csv", str(tmp_path))
    assert path.exists()
    assert path.read_text(encoding="utf-8") == ""


def test_export_json_of_empty_list_is_empty_array(tmp_path):
    path = export_transactions([], "json", str(tmp_path))
    assert json.loads(path.read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("fmt", ["csv", "json"])
def test_export_filename_has_prefix_and_extension(tmp_path, expense, fmt):
    path = export_transactions([expense], fmt, str(tmp_path))
    assert path.name.startswith("transactions_")
    assert path.suffix == f".{fmt}"
    assert path.parent == tmp_path


def test_export_creates_missing_nested_directory(tmp_path, expense):
    target = tmp_path / "a" / "b" / "exports"
    path = export_transactions([expense], "csv", str(target))
    assert path.parent == target
    assert target.is_dir()


@pytest.mark.parametrize("fmt", ["xml", "", "CSV"])
def test_export_unsupported_format_raises(tmp_path, expense, fmt):
    with pytest.raises(ValueError, match="формат"):
        export_transactions([expense], fmt, str(tmp_path))
