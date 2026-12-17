from models import validate_contract

def test_valid_contract():
    assert validate_contract({
        "number": "1", "supplier": "ООО А", "inn": "7701234567",
        "price": 100, "date_signed": "2026-01-10",
        "deadline": "2026-02-10", "status": "в работе"
    }) == []

def test_empty_number():
    assert "Номер контракта обязателен" in validate_contract({"number": "", "supplier": "X"})

def test_empty_supplier():
    assert "Поставщик обязателен" in validate_contract({"number": "1", "supplier": ""})

def test_bad_inn():
    assert any("ИНН" in e for e in validate_contract(
        {"number": "1", "supplier": "X", "inn": "123"}))

def test_negative_price():
    assert any("Цена" in e for e in validate_contract(
        {"number": "1", "supplier": "X", "price": -5}))

def test_bad_date():
    assert any("формат" in e for e in validate_contract(
        {"number": "1", "supplier": "X", "deadline": "10.02.2026"}))