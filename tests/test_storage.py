import json

import pytest

from expense_tracker import storage
from expense_tracker.entities import Budget
from expense_tracker.exceptions import DataStorageError


# ---------- Транзакції ----------

def test_load_transactions_missing_file_returns_empty_triple(tmp_path):
    assert storage.load_transactions(tmp_path / "nope.json") == ([], [], [])


def test_save_and_load_transactions_roundtrip(tmp_path, sample_transactions):
    path = tmp_path / "data.json"
    storage.save_transactions(path, sample_transactions, ["Дохід"], ["Продукти"])

    loaded, income_cats, expense_cats = storage.load_transactions(path)

    assert loaded == sample_transactions
    assert income_cats == ["Дохід"]
    assert expense_cats == ["Продукти"]


def test_save_transactions_keeps_unicode_readable(tmp_path, expense):
    path = tmp_path / "data.json"
    storage.save_transactions(path, [expense])
    assert "Обід" in path.read_text(encoding="utf-8")


def test_save_transactions_without_categories_writes_empty_lists(tmp_path):
    path = tmp_path / "data.json"
    storage.save_transactions(path, [])
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data == {"income_categories": [], "expense_categories": [], "transactions": []}


def test_load_transactions_corrupted_json_raises(tmp_path):
    path = tmp_path / "data.json"
    path.write_text("{ це не json", encoding="utf-8")
    with pytest.raises(DataStorageError):
        storage.load_transactions(path)


def test_load_transactions_record_without_amount_raises(tmp_path):
    path = tmp_path / "data.json"
    path.write_text(
        json.dumps({"transactions": [{"transaction_type": "income", "category": "X"}]}),
        encoding="utf-8",
    )
    with pytest.raises(DataStorageError):
        storage.load_transactions(path)


def test_save_transactions_to_missing_directory_raises(tmp_path, expense):
    with pytest.raises(DataStorageError):
        storage.save_transactions(tmp_path / "no_such_dir" / "data.json", [expense])


# ---------- Бюджети ----------

def test_load_budgets_missing_file_returns_empty_dict(tmp_path):
    assert storage.load_budgets(tmp_path / "nope.json") == {}


def test_save_and_load_budgets_roundtrip(tmp_path):
    path = tmp_path / "budgets.json"
    budgets = {"Food": Budget("Food", 1000, 250, id=1), "Fun": Budget("Fun", 300)}

    storage.save_budgets(path, budgets)

    assert storage.load_budgets(path) == budgets


def test_load_budgets_corrupted_json_raises(tmp_path):
    path = tmp_path / "budgets.json"
    path.write_text("[[[", encoding="utf-8")
    with pytest.raises(DataStorageError):
        storage.load_budgets(path)


def test_save_budgets_to_missing_directory_raises(tmp_path):
    with pytest.raises(DataStorageError):
        storage.save_budgets(tmp_path / "no_such_dir" / "b.json", {"Food": Budget("Food", 1)})
