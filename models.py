import re
from datetime import datetime

STATUSES = ["в работе", "исполнен", "расторгнут"]

def validate_contract(data: dict) -> list[str]:
    """Возвращает список ошибок. Пустой список = данные корректны."""
    errors = []

    if not data.get("number", "").strip():
        errors.append("Номер контракта обязателен")

    if not data.get("supplier", "").strip():
        errors.append("Поставщик обязателен")

    inn = data.get("inn", "").strip()
    if inn and not re.fullmatch(r"\d{10}|\d{12}", inn):
        errors.append("ИНН должен содержать 10 или 12 цифр")

    price = data.get("price")
    if price is not None:
        try:
            if float(price) < 0:
                errors.append("Цена не может быть отрицательной")
        except (TypeError, ValueError):
            errors.append("Цена должна быть числом")

    for field, label in (("date_signed", "Дата заключения"), ("deadline", "Срок исполнения")):
        value = data.get(field, "").strip()
        if value:
            try:
                datetime.strptime(value, "%Y-%m-%d")
            except ValueError:
                errors.append(f"{label}: неверный формат (ожидается ГГГГ-ММ-ДД)")

    if data.get("status") and data["status"] not in STATUSES:
        errors.append(f"Статус должен быть одним из: {', '.join(STATUSES)}")

    return errors