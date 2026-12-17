import db

def test_add_and_search(tmp_path):
    conn = db.init_db(str(tmp_path / "t.db"))
    db.add_contract(conn, {
        "number": "42", "supplier": "ООО Тест", "inn": "7701234567",
        "subject": "Поставка", "price": 1000,
        "date_signed": "2026-01-10", "deadline": "2026-02-10",
        "status": "в работе",
    })
    rows = db.search_contracts(conn, "Тест")
    assert len(rows) == 1
    assert rows[0][1] == "42"

def test_update_and_delete(tmp_path):
    conn = db.init_db(str(tmp_path / "t.db"))
    cid = db.add_contract(conn, {"number": "1", "supplier": "A", "status": "в работе"})
    db.update_contract(conn, cid, {"number": "1", "supplier": "B", "status": "исполнен"})
    rows = db.get_all_contracts(conn)
    assert rows[0][3] == "B"
    db.delete_contract(conn, cid)
    assert db.get_all_contracts(conn) == []