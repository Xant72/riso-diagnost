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

function quickTranslate(t) {
  let r = t || '';
  DICT.forEach(p => { r = r.replace(p[0], m => m + ' [' + p[1] + ']'); });
  return r;
}

function fixQuery(q) {
  return q.trim().toUpperCase().split('').map(c => HOMOGLYPHS[c] || LAYOUT[c] || c).join('');
}

const DB = window.RISO_DB || { errors: [], tests: [], ch16_pdf: '', ch17_pdf: '' };
let activeTab = 'errors';

const searchInput = document.getElementById('searchInput');
const typeFilter = document.getElementById('typeFilter');
const resultList = document.getElementById('resultList');
const countLabel = document.getElementById('countLabel');
const cardArea = document.getElementById('cardArea');

function el(tag, cls, text) {
  const n = document.createElement(tag);
  if (cls) n.className = cls;
  if (text !== undefined) n.textContent = text;
  return n;
}

document.getElementById('tabsBar').addEventListener('click', e => {
  const btn = e.target.closest('.tab-btn');
  if (!btn) return;
  document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
  btn.classList.add('active');
  activeTab = btn.dataset.tab;
  typeFilter.style.display = activeTab === 'errors' ? '' : 'none';
  render();
});

searchInput.addEventListener('input', render);
typeFilter.addEventListener('change', render);

function render() {
  const rawQ = searchInput.value.trim();
  const fixedQ = fixQuery(rawQ);
  const lowQ = rawQ.toLowerCase();
  resultList.innerHTML = '';

  if ((!DB.errors || !DB.errors.length) && (!DB.tests || !DB.tests.length)) {
    countLabel.textContent = 'База пуста (0 записей)';
    cardArea.innerHTML = '';
    cardArea.appendChild(el('p', '', 'Файл data/db.js подключён успешно, но записей в нём 0. Нужно подстроить парсер PDF под формат строк.'));
    return;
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
    items = [
      { code: 'Гл. 16', title: DB.ch16_pdf, pdf: DB.ch16_pdf, page: 1 },
      { code: 'Гл. 17', title: DB.ch17_pdf, pdf: DB.ch17_pdf, page: 1 }
    ].filter(x => x.pdf);
    countLabel.textContent = 'Документов: ' + items.length;
  }

  const shown = items.slice(0, 300);
  shown.forEach((item, idx) => {
    const li = el('li', 'list-item' + (idx === 0 ? ' active' : ''));
    li.appendChild(el('span', 'item-code', item.code));
    li.appendChild(el('span', '', item.title));
    li.onclick = () => {
      document.querySelectorAll('.list-item').forEach(n => n.classList.remove('active'));
      li.classList.add('active');
      showCard(item);
    };
    resultList.appendChild(li);
  });

  if (shown.length) showCard(shown[0]);
  else {
    cardArea.innerHTML = '';
    cardArea.appendChild(el('p', 'meta', 'Ничего не найдено.'));
  }
}

function showCard(item) {
  cardArea.innerHTML = '';
  const pdfUrl = encodeURIComponent(item.pdf) + '#page=' + item.page;
  const link = el('a', 'pdf-btn', '📄 Открыть в PDF (стр. ' + item.page + ')');
  link.href = pdfUrl;
  link.target = '_blank';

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
    cardArea.appendChild(el('div', 'section-h', 'Как запустить на аппарате'));
    cardArea.appendChild(el('div', 'section-body', '1. Удерживайте [*] + [8] + [#] не менее 1 секунды.\n2. Введите сервисный пароль: 3214.\n3. Введите номер ' + item.short + ' и нажмите [Пуск].'));
  } else {
    cardArea.appendChild(el('div', 'card-title', item.title));
    cardArea.appendChild(link);
  }
}

render();
