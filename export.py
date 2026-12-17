import logging
from openpyxl import Workbook

log = logging.getLogger("registry")

HEADERS = ["ID", "Номер", "Дата закл.", "Поставщик", "ИНН",
           "Предмет", "Цена", "Срок исполнения", "Статус", "Создан"]

def export_to_excel(rows, path="export.xlsx"):
    wb = Workbook()
    ws = wb.active
    ws.title = "Контракты"
    ws.append(HEADERS)
    for row in rows:
        ws.append(list(row))
    wb.save(path)
    log.info("EXPORT %s rows -> %s", len(rows), path)