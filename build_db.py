import json
import os
import re
from pathlib import Path
import pypdf

os.makedirs("data", exist_ok=True)

pdf_files = list(Path(".").glob("*.pdf"))
ch16_file = next((f for f in pdf_files if "16" in f.name), None)
ch17_file = next((f for f in pdf_files if "17" in f.name), None)

ERROR_TYPES = {
    'S': 'Вызов сервисного инженера',
    'U': 'Ошибка блока',
    'Z': 'Запрос проверки настроек',
    'X': 'Замятие бумаги',
    'Y': 'Чернила / расходники',
    'W': 'Предупреждение',
    'I': 'Информация'
}
OP_LETTERS = {'1': 'S', '2': 'D', '3': 'U', '4': 'I', '5': 'M', '6': 'E'}

errors = []
if ch16_file:
    reader = pypdf.PdfReader(str(ch16_file))
    current = None
    for page_idx, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        for line in text.splitlines():
            line_clean = line.strip()
            if not line_clean:
                continue
            m = re.match(r'^([SUZXYWI]\d{3}-\d{4})\s*[:\-]?\s*(.*)', line_clean)
            if m:
                if current:
                    errors.append(current)
                code = m.group(1)
                title = m.group(2).strip()
                t_char = code[0]
                current = {
                    "code": code,
                    "type": t_char,
                    "type_name": ERROR_TYPES.get(t_char, ""),
                    "title": title,
                    "page": page_idx,
                    "pdf": ch16_file.name,
                    "body": []
                }
            elif current:
                if len(current["body"]) < 25:
                    current["body"].append(line_clean)
    if current:
        errors.append(current)

for e in errors:
    e["text"] = "\n".join(e.pop("body"))

tests = []
if ch17_file:
    reader = pypdf.PdfReader(str(ch17_file))
    seen_tests = set()
    for page_idx, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""
        for line in text.splitlines():
            line_clean = line.strip()
            m = re.match(r'^(?:[SDUIME]-)?(\d{2})-(\d)-(\d{3})\s+(.+)', line_clean)
            if m:
                cat, op, el, title = m.group(1), m.group(2), m.group(3), m.group(4).strip()
                if op in OP_LETTERS and len(title) > 2:
                    full_code = f"{OP_LETTERS[op]}-{cat}-{op}-{el}"
                    if full_code not in seen_tests:
                        seen_tests.add(full_code)
                        tests.append({
                            "code": full_code,
                            "short": f"{cat}-{op}-{el}",
                            "cat": cat,
                            "op": op,
                            "el": el,
                            "title": title,
                            "page": page_idx,
                            "pdf": ch17_file.name
                        })

db = {
    "ch16_pdf": ch16_file.name if ch16_file else "",
    "ch17_pdf": ch17_file.name if ch17_file else "",
    "errors": errors,
    "tests": tests
}

with open("data/db.js", "w", encoding="utf-8") as f:
    f.write("window.RISO_DB = " + json.dumps(db, ensure_ascii=False) + ";\n")

print(f"Extracted {len(errors)} errors and {len(tests)} test modes.")
