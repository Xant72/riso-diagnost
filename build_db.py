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
html_code = """<!DOCTYPE html>
<html lang="ru">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>RISO ComColor GD — Справочник диагностики</title>
<style>
  :root { --bg: #f3f5f8; --surface: #ffffff; --border: #dce1e8; --primary: #005fb8; --primary-light: #eef5fc; --text: #1b2028; --muted: #5c6675; }
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body { font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: var(--bg); color: var(--text); height: 100vh; display: flex; flex-direction: column; overflow: hidden; }
  header { background: var(--surface); border-bottom: 1px solid var(--border); padding: 10px 16px; display: flex; flex-direction: column; gap: 10px; }
  .top-bar { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px; }
  .brand { font-weight: 700; font-size: 16px; color: var(--primary); }
  .tabs { display: flex; gap: 6px; }
  .tab-btn { border: 1px solid var(--border); background: var(--bg); padding: 6px 12px; border-radius: 6px; font-size: 13px; font-weight: 500; cursor: pointer; }
  .tab-btn.active { background: var(--primary); color: #fff; border-color: var(--primary); }
  .search-bar { display: flex; gap: 8px; }
  #searchInput { flex: 1; padding: 8px 12px; border: 1px solid var(--border); border-radius: 6px; font-size: 14px; outline: none; }
  #typeFilter { padding: 8px 10px; border: 1px solid var(--border); border-radius: 6px; font-size: 13px; background: var(--surface); }
  .main { display: flex; flex: 1; overflow: hidden; }
  .sidebar { width: 38%; min-width: 280px; max-width: 500px; background: var(--surface); border-right: 1px solid var(--border); display: flex; flex-direction: column; }
  .list-header { padding: 8px 14px; font-size: 12px; font-weight: 600; color: var(--muted); background: #f9fafb; border-bottom: 1px solid var(--border); }
  #resultList { flex: 1; overflow-y: auto; list-style: none; }
  .list-item { padding: 9px 14px; border-bottom: 1px solid #eef1f5; cursor: pointer; display: flex; gap: 8px; font-size: 13px; }
  .list-item:hover { background: #f4f7fb; }
  .list-item.active { background: var(--primary-light); border-left: 3px solid var(--primary); padding-left: 11px; }
  .item-code { font-family: Consolas, monospace; font-weight: 700; color: var(--primary); white-space: nowrap; }
  .content { flex: 1; overflow-y: auto; padding: 22px 26px; background: var(--surface); }
  .card-title { font-size: 19px; font-weight: 700; margin-bottom: 8px; }
  .meta { font-size: 13px; color: var(--muted); margin-bottom: 14px; }
  .pdf-btn { display: inline-block; background: var(--primary-light); color: var(--primary); border: 1px solid #c2dcf7; padding: 8px 14px; border-radius: 6px; text-decoration: none; font-size: 13px; font-weight: 600; margin-bottom: 16px; }
  .section-h { font-size: 12px; font-weight: 700; text-transform: uppercase; color: var(--primary); margin: 14px 0 6px; border-bottom: 1px solid #edf0f5; padding-bottom: 4px; }
  .section-body { font-size: 14px; line-height: 1.55; white-space: pre-line; }
  .ru-box { background: #f0f7ff; border-left: 3px solid var(--primary); padding: 10px 14px; border-radius: 4px; margin-bottom: 14px; font-size: 14px; }
</style>
</head>
<body>
<header>
  <div class="top-bar">
    <div class="brand">RISO ComColor GD — Справочник диагностики</div>
    <div class="tabs" id="tabsBar">
      <button class="tab-btn active" data-tab="errors">Ошибки (Гл. 16)</button>
      <button class="tab-btn" data-tab="tests">Тест-режимы (Гл. 17)</button>
      <button class="tab-btn" data-tab="docs">Документация PDF</button>
    </div>
  </div>
  <div class="search-bar">
    <input type="text" id="searchInput" placeholder="Поиск по коду (S036, Ы036, 2045, 05-2-001) или слову..." autocomplete="off">
    <select id="typeFilter">
      <option value="ALL">Все типы ошибок</option>
      <option value="S">S — Сервисный инженер</option>
      <option value="U">U — Ошибка блока</option>
      <option value="Z">Z — Проверка настроек</option>
      <option value="X">X — Замятие бумаги</option>
      <option value="Y">Y — Чернила / расходники</option>
      <option value="W">W — Предупреждение</option>
      <option value="I">I — Информация</option>
    </select>
  </div>
</header>
<div class="main">
  <div class="sidebar">
    <div class="list-header" id="countLabel">Загрузка базы...</div>
    <ul id="resultList"></ul>
  </div>
  <div class="content" id="cardArea"></div>
</div>
<script src="data/db.js"></script>
<script>
const HOMOGLYPHS = {'А':'A','В':'W','Е':'E','Ё':'E','З':'Z','И':'I','К':'K','М':'M','Н':'H','О':'O','Р':'P','С':'S','Т':'T','У':'U','Х':'X','Э':'E'};
const LAYOUT = {'Й':'Q','Ц':'W','У':'E','К':'R','Е':'T','Н':'Y','Г':'U','Ш':'I','Щ':'O','З':'P','Ф':'A','Ы':'S','В':'D','А':'F','П':'G','Р':'H','О':'J','Л':'K','Д':'L','Я':'Z','Ч':'X','С':'C','М':'V','И':'B','Т':'N','Ь':'M'};
const DICT = [
  [/transfer belt/gi, 'лента переноса'], [/paper feed/gi, 'подача бумаги'], [/registration/gi, 'регистрация'],
  [/ejection/gi, 'выброс бумаги'], [/switchback/gi, 'реверс (дуплекс)'], [/print head/gi, 'печатающая головка'],
  [/negative pressure/gi, 'отрицательное давление'], [/ink tank/gi, 'чернильный танк'], [/ink flow/gi, 'подача чернил'],
  [/waste ink/gi, 'отработанные чернила'], [/sensor/gi, 'датчик'], [/motor/gi, 'двигатель'],
  [/clutch/gi, 'муфта'], [/solenoid/gi, 'соленоид'], [/fan/gi, 'вентилятор'],
  [/jam/gi, 'замятие'], [/cover open/gi, 'открыта крышка'], [/communication error/gi, 'ошибка связи'],
  [/temperature/gi, 'температура'], [/abnormal/gi, 'отклонение / сбой'], [/failure/gi, 'неисправность'],
  [/finisher/gi, 'финишер'], [/scanner/gi, 'сканер'], [/tray/gi, 'лоток'], [/roller/gi, 'ролик']
];
function quickTranslate(t) { let r = t || ''; DICT.forEach(p => { r = r.replace(p[0], m => m + ' [' + p[1] + ']'); }); return r; }
function fixQuery(q) { return q.trim().toUpperCase().split('').map(c => HOMOGLYPHS[c] || LAYOUT[c] || c).join(''); }
const DB = window.RISO_DB || { errors: [], tests: [], ch16_pdf: '', ch17_pdf: '' };
let activeTab = 'errors';
const searchInput = document.getElementById('searchInput');
const typeFilter = document.getElementById('typeFilter');
const resultList = document.getElementById('resultList');
const countLabel = document.getElementById('countLabel');
const cardArea = document.getElementById('cardArea');
function el(tag, cls, text) { const n = document.createElement(tag); if (cls) n.className = cls; if (text !== undefined) n.textContent = text; return n; }
document.getElementById('tabsBar').addEventListener('click', e => {
  const btn = e.target.closest('.tab-btn'); if (!btn) return;
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active')); btn.classList.add('active');
  activeTab = btn.dataset.tab; typeFilter.style.display = activeTab === 'errors' ? '' : 'none'; render();
});
searchInput.addEventListener('input', render);
typeFilter.addEventListener('change', render);
function render() {
  const rawQ = searchInput.value.trim(), fixedQ = fixQuery(rawQ), lowQ = rawQ.toLowerCase();
  resultList.innerHTML = '';
  if ((!DB.errors || !DB.errors.length) && (!DB.tests || !DB.tests.length)) {
    countLabel.textContent = 'База пуста (0 записей)';
    cardArea.innerHTML = ''; cardArea.appendChild(el('p', '', 'Файл data/db.js пуст. Нужно подстроить парсер PDF.')); return;
  }
  let items = [];
  if (activeTab === 'errors') {
    const tf = typeFilter.value;
    items = DB.errors.filter(e => (tf === 'ALL' || e.type === tf) && (!rawQ || e.code.includes(fixedQ) || e.title.toLowerCase().includes(lowQ) || e.text.toLowerCase().includes(lowQ)));
    countLabel.textContent = 'Ошибок найдено: ' + items.length;
  } else if (activeTab === 'tests') {
    items = DB.tests.filter(t => !rawQ || t.code.includes(fixedQ) || t.short.includes(fixedQ) || t.title.toLowerCase().includes(lowQ));
    countLabel.textContent = 'Тест-режимов найдено: ' + items.length;
  } else {
    items = [{ code: 'Гл. 16', title: DB.ch16_pdf, pdf: DB.ch16_pdf, page: 1 }, { code: 'Гл. 17', title: DB.ch17_pdf, pdf: DB.ch17_pdf, page: 1 }].filter(x => x.pdf);
    countLabel.textContent = 'Документов: ' + items.length;
  }
  const shown = items.slice(0, 300);
  shown.forEach((item, idx) => {
    const li = el('li', 'list-item' + (idx === 0 ? ' active' : ''));
    li.appendChild(el('span', 'item-code', item.code)); li.appendChild(el('span', '', item.title));
    li.onclick = () => { document.querySelectorAll('.list-item').forEach(n => n.classList.remove('active')); li.classList.add('active'); showCard(item); };
    resultList.appendChild(li);
  });
  if (shown.length) showCard(shown[0]); else { cardArea.innerHTML = ''; cardArea.appendChild(el('p', 'meta', 'Ничего не найдено.')); }
}
function showCard(item) {
  cardArea.innerHTML = '';
  const pdfUrl = encodeURIComponent(item.pdf) + '#page=' + item.page;
  const link = el('a', 'pdf-btn', '📄 Открыть в PDF (стр. ' + item.page + ')'); link.href = pdfUrl; link.target = '_blank';
  if (activeTab === 'errors') {
    cardArea.appendChild(el('div', 'card-title', item.code + ' — ' + item.title));
    cardArea.appendChild(el('div', 'meta', 'Тип: ' + item.type_name + '  |  Страница в PDF: ' + item.page));
    cardArea.appendChild(link);
    cardArea.appendChild(el('div', 'ru-box', 'Подсказка перевода: ' + quickTranslate(item.title)));
    cardArea.appendChild(el('div', 'section-h', 'Описание и действия из мануала'));
    cardArea.appendChild(el('div', 'section-body', quickTranslate(item.text)));
  } else if (activeTab === 'tests') {
    cardArea.appendChild(el('div', 'card-title', item.code + ' — ' + item.title));
    cardArea.appendChild(el('div', 'meta', 'Код на панели: ' + item.short + '  |  Страница в PDF: ' + item.page));
    cardArea.appendChild(link);
    cardArea.appendChild(el('div', 'ru-box', 'Перевод названия: ' + quickTranslate(item.title)));

with open("data/db.js", "w", encoding="utf-8") as f:
    f.write("window.RISO_DB = " + json.dumps(db, ensure_ascii=False) + ";\n")

print(f"Extracted {len(errors)} errors and {len(tests)} test modes.")
