# BPMN Process Modeler

📬 Feedback: GitHub Issues | Telegram @zagreev

Скилл для Claude, который превращает неструктурированное описание процесса в читаемую BPMN 2.0 схему (Camunda 7, Platform) и — по запросу — в Excel-спецификацию, сверенную со схемой.

**Версия:** 2.4.0
**Автор:** Andrey Zagreev — [@zagreev](https://t.me/zagreev)
**Лицензия:** [MIT](#лицензия)
**Целевая платформа:** Camunda 7 (Platform)
**Источники правил:** Camunda Best-practices (docs.camunda.io), bpmnlint rules, Camunda 7 Platform documentation

---

## Содержание

- [Для кого](#для-кого)
- [Что делает](#что-делает)
- [Когда скилл сработает](#когда-скилл-сработает)
- [Требования](#требования)
- [Установка](#установка)
- [Типовой сценарий использования](#типовой-сценарий-использования)
- [Как работает внутри (11 шагов)](#как-работает-внутри-11-шагов)
- [Что внутри архива](#что-внутри-архива)
- [Что гарантировано](#что-гарантировано)
- [Чего скилл НЕ делает](#чего-скилл-не-делает)
- [Известные ограничения](#известные-ограничения)
- [Troubleshooting / FAQ](#troubleshooting--faq)
- [Обратная связь и итерации](#обратная-связь-и-итерации)
- [Contributing](CONTRIBUTING.md)
- [Changelog](#changelog)
- [Благодарности](#благодарности)
- [Лицензия](#лицензия)

---

## Для кого

Продуктовые менеджеры, бизнес-аналитики и процесс-оунеры, которые регулярно получают описания процессов в виде транскрибаций встреч, страниц в Confluence, писем, меморандумов. Вместо ручной отрисовки в Camunda Modeler — один запрос к Claude с этим скиллом.

## Что делает

**На входе** — произвольный текст, описывающий бизнес-процесс. Например:

> «Клиент подаёт заявку на BNPL через мобильное приложение. Скоринговая система проверяет кредитную историю и внутренние правила. Если балл выше 700 — одобряем автоматически, от 600 до 699 — ручная проверка риск-менеджером, ниже — отказ. При одобрении списываем 25% предоплаты…»

**На выходе** — рабочая BPMN-схема:

- Валидный XML, который открывается в Camunda Modeler с первого раза (без «пустого холста»)
- Все подписи на русском, продуктовые и бренд-названия сохраняются как есть
- Текстовые аннотации на схеме для SLA, регуляторных ссылок, бизнес-правил и открытых вопросов
- Автоматический выбор топологии (пулы / лэйны / плоская) и декомпозиции (иерархия с подпроцессами, если узлов больше 9)
- 7 блокирующих проверок корректности XML + 11 рекомендательных best practices перед показом

**После одобрения схемы** — Excel-спецификация:

- Лист «Спецификация» — по одной строке на каждый узел BPMN (задачи, события, шлюзы, подпроцессы)
- 9 колонок: №, Элемент BPMN, Название, Тип, Участник, Описание/Бизнес-правила, Входные данные, Выходные данные, Примечания/Compliance
- Лист «Участники» — пулы и лэйны с описанием ролей
- Лист «Открытые вопросы» — все пометки «⚠ Уточнить», сведённые в чек-лист для следующей встречи
- 9 проверок соответствия таблицы исходной схеме с явным статус-отчётом

## Когда скилл сработает

Скилл автоматически активируется на запросах вроде:

- «Нарисуй BPMN по этой транскрибации»
- «Сделай схему процесса в Camunda»
- «Смоделируй процесс одобрения BNPL»
- «Вот описание процесса, нужна диаграмма с пулами»
- «Преврати это в .bpmn файл»
- «Нужна Excel-таблица по этому BPMN»
- «Уточни процесс перед моделированием»
- «Обнови существующий BPMN»
- «Дополни BPMN»
- «Расширь схему»
- «Генерируй с допущениями»

Не сработает на запросах про UML, sequence-диаграммы, ER-диаграммы, Mermaid, Excalidraw — у них своя специфика.

В v2.3.0 режим по-прежнему один — Generate. Вход может быть двух типов:
- **Text-only**: обычное описание процесса → Clarification Wizard → генерация новой BPMN-схемы.
- **Mixed input**: текст + существующий `.bpmn` / XML → Generate with reuse-ID → сохранение прежних ID там, где смысл узлов не изменился.

## Clarification Wizard

Clarification Wizard — шаг перед генерацией BPMN. Он ищет недостающие факты по 6 категориям: topology, participants, happy_path, exception_paths, slas, data_ownership.

Если пробелов нет, скилл сообщает «Всё понятно, перехожу к генерации». Если не хватает 1–5 фактов, задаёт короткие вопросы в приоритетном порядке. Если данных слишком мало или пользователь пишет «генерируй с допущениями», скилл продолжает без интервью и явно помечает принятые defaults через `⚠ Допущение:`.

Подробные правила: [`references/clarification-wizard.md`](references/clarification-wizard.md).

## Update scenario

Если пользователь прикладывает существующий BPMN/XML и просит «обнови», «дополни», «измени» или «расширь существующий», скилл работает как Generate with reuse-ID.

Правила:
- неизменившиеся узлы сохраняют старые ID;
- переименованные узлы с тем же типом и смыслом сохраняют ID;
- новые узлы получают новые ID;
- при смене типа, например `task` → `userTask`, старый ID не переиспользуется;
- после генерации выводится diff-summary относительно исходного BPMN.

Подробные правила: [`references/reuse-id-rules.md`](references/reuse-id-rules.md).

## Требования

**Обязательно:** ничего, кроме самого скилла. В архив включён справочник Camunda 7 `references/camunda-knowledge-snapshot.md`; скилл читает его целиком в каждом запуске, с MCP или без него.

**Желательно:**
- **Встроенный `xlsx` скилл** — обычно уже активен по умолчанию в claude.ai. Нужен для выгрузки Excel-спецификации.
- **Context7 MCP** (`https://mcp.context7.com/mcp`, библиотека `/websites/camunda_manual`) — сторонний сервер документации. Скилл обращается к нему только на шаге 5 и только по элементам, которых в справочнике нет или которые описаны там кратко (ad-hoc и transaction subprocess, complex gateway, conditional events, compensation throw). За запуск не больше 3 запросов документации и 1 поиска библиотеки; в запрос идут только названия элементов BPMN и атрибутов Camunda, текст вашего процесса не уходит. Принимаются только фрагменты со страниц `docs.camunda.org/manual/7.24/` и `/manual/latest/`. Правила справочника с пометкой «проверено движком» фрагмент Context7 не отменяет.

**Как скилл сообщает об источнике.** В начале XML всегда стоит один из трёх комментариев:
- `<!-- Camunda knowledge: snapshot v1.0 (2026-04-26) + Context7 /websites/camunda_manual, queries: N (...) -->` — Context7 использован;
- `<!-- Camunda knowledge: snapshot v1.0 (2026-04-26); Context7 connected, no queries needed -->` — подключён, но справочника хватило;
- `<!-- Camunda knowledge: snapshot v1.0 (2026-04-26) only; Context7 unavailable (...) -->` — не подключён, ошибка или лимит. Скилл не останавливается и перед вопросом об одобрении схемы предупреждает, что работал только по справочнику.

### Подключение Context7

- **claude.ai:** Settings → Connectors. Найдите Context7 в каталоге коннекторов и подключите. Если в каталоге его нет: Add custom connector, URL `https://mcp.context7.com/mcp`. На плане Free можно добавить только один свой коннектор.
- **Claude Code:** `claude mcp add --scope user --transport http context7 https://mcp.context7.com/mcp`. Без ключа действует небольшой лимит по IP; с бесплатным ключом с context7.com добавьте `--header "CONTEXT7_API_KEY: <ваш ключ>"`.

**Проверка подключения.** Спросите Claude: «Context7: что делает атрибут camunda:initiator в Camunda 7? Укажи адрес страницы». В ответе должна быть страница `https://docs.camunda.org/manual/7.24/...`. Если её нет, скилл всё равно работает по встроенному справочнику.

## Установка

1. Скачайте `bpmn-process-modeler.skill`
2. В claude.ai: **Settings → Capabilities → Skills → Upload skill**
3. Выберите файл `.skill` — он развернётся автоматически
4. По желанию подключите **Context7** (см. «Подключение Context7» выше)
5. Убедитесь, что **xlsx** скилл активен (обычно включён по умолчанию)

После установки скилл будет триггериться автоматически — отдельно его вызывать не нужно.

## Типовой сценарий использования

1. Копируете транскрибацию встречи или описание процесса в чат с Claude
2. Пишете: «Смоделируй этот процесс в BPMN» или «Нарисуй схему в Camunda»
3. Claude отдаёт:
   - Классификацию (отрасль, участники, выбранная топология, выбранная декомпозиция)
   - XML-код схемы (или несколько файлов, если иерархия)
   - Отчёт о прохождении 7 валидаций + статус 11 рекомендательных best practices
   - Список открытых вопросов, которые нужно уточнить
   - Вопрос: «Схема корректна? После подтверждения могу выгрузить спецификацию в Excel»
4. Открываете XML в Camunda Modeler, проверяете
5. Если нужны правки — пишете их Claude, получаете обновлённую схему
6. Если всё ок — пишете «да» / «выгружай» / «сделай таблицу»
7. Claude генерирует `.xlsx`, прогоняет 9 проверок сверки, показывает статус-отчёт, отдаёт файл

## Как работает внутри (11 шагов)

0. **Классификация входа** — text-only, mixed input, zeebe namespace, unsupported format или invalid XML
1. **Чтение справочника Camunda 7** целиком — синтаксис BPMN, extension-элементы, паттерны пулов, аннотации, сабпроцессы; проверка, подключён ли Context7
1.5. **Clarification Wizard** — уточнение недостающих фактов или явные `⚠ Допущение:` annotations
2. **Классификация процесса** — отрасль, участники, активности, события, шлюзы, артефакты
3. **Выбор топологии** по правилу: несколько организаций → collaboration с пулами; один бизнес с ролями → пул с лэйнами; один актёр → плоский процесс
4. **Выбор декомпозиции** по правилу 7±2: больше 9 узлов или 2+ уровня вложенных шлюзов → overview + drill-down подпроцессы
5. **Генерация BPMN XML** в UTF-8, с русскими подписями, BPMN DI, Camunda extensions, текстовыми аннотациями для SLA / регуляторки / открытых вопросов
6. **Валидация XML**: 7 блокирующих проверок (well-formedness, BPMN schema, структурная целостность + infinite loop + event references + boundary events + duplicate IDs + subprocess types + data objects, message flows + collaboration, Camunda 7 executability, DI completeness, соответствие русского языка) + 11 рекомендательных best practices (technical ID naming, happy path, business vs technical errors, sentence case и др.)
7. **Показ пользователю**: классификация + XML + отчёт валидации + открытые вопросы + вопрос про Excel
8. **Excel-выгрузка** (только после одобрения схемы) в UTF-8, с цветовой кодировкой типов BPMN, скрытой колонкой `_BPMN_ID` для сверки
9. **Сверка Excel ↔ BPMN** — 9 проверок: количество узлов, ID-маппинг, названия, лэйны, правила на шлюзах, итоги на end-событиях, аннотации, порядок выполнения, UTF-8. Статус показывается перед выдачей файла

## Что внутри архива

```
bpmn-process-modeler/
├── README.md                            — это описание
├── SKILL.md                             — основная логика скилла
└── references/
    ├── bpmn-patterns.md                 — 10 готовых XML-паттернов (approval loop, 4-eyes, параллельное согласование, таймерная эскалация, компенсация, B2B-обмен сообщениями, DMN, event-based gateway, documentation pattern, glossary annotation pattern)
    ├── camunda-knowledge-snapshot.md    — основной справочник Camunda 7, читается целиком в каждом запуске, с оглавлением и пометками «проверено движком» (~1240 строк, версия 1.0 от 2026-04-26); BPMN 2.0 + Camunda 7 extensions + DI + best practices + методология построения (happy path first, explicit modeling, декомпозиция, anti-patterns)
    ├── industry-patterns/               — отраслевые паттерны, по одному файлу на domain; модель читает ТОЛЬКО соответствующий файл на Step 2
    │   ├── fintech-patterns.md          — 17 процессов: KYC / KYB / Seller KYB / BaaS onboarding / Payment auth / 3DS / P2P / Chargeback / Refund / BNPL / Collection / Leasing / Factoring / Seller lending / RBF (Merchant Cash Advance) / Settlement-payout / Regulatory reporting
    │   ├── marketplace-patterns.md      — 5 процессов: Order-to-cash / Returns / Pick-Pack-Ship / Seller discovery / Cross-border marketplace
    │   ├── project-finance-patterns.md  — 4 процесса: розничная ипотека / кредитование застройщиков (214-ФЗ) / проектное финансирование (SPV, IC) / Workout
    │   ├── healthcare-patterns.md       — приём пациента, диспансеризация
    │   ├── manufacturing-patterns.md    — производственный заказ
    │   ├── hr-patterns.md               — онбординг, отпуск
    │   ├── public-sector-patterns.md    — государственная услуга (ФЗ-210)
    │   └── it-ops-patterns.md           — incident management, change management
    ├── annotation-style-guide.md        — когда использовать textAnnotation + шаблоны фраз на русском; отдельный подраздел про особенности аннотирования шлюзов (XOR / OR / event-based / parallel, default flow, FEEL-condition, вынесение логики в DMN)
    ├── clarification-wizard.md          — правила Wizard: missing-facts categories, вопросы, assumption mode
    ├── input-classification.md          — Step 0 routing: text-only, mixed input, rejects, invalid XML
    ├── reuse-id-rules.md                — правила сохранения ID при обновлении существующего BPMN
    ├── validation-checklist.md          — 7 блокирующих проверок XML с Python-кодом + 11 рекомендательных best practices (на основе Camunda bpmnlint и docs)
    ├── excel-spec-template.md           — 9-колоночный шаблон + worked example на BNPL
    └── reconciliation-procedure.md      — 9 проверок сверки Excel и BPMN с openpyxl-кодом
```

## Что гарантировано

- **Рендерится в Modeler с первого раза** — BPMN DI есть для всех узлов, стрелок, аннотаций; корректные координаты; `isHorizontal="true"` на пулах/лэйнах, `isMarkerVisible="true"` на XOR-шлюзах
- **Подписи на русском** — для всех задач, событий, шлюзов, пулов, лэйнов, условий на стрелках (продуктовые названия из whitelist сохраняются)
- **Текстовые аннотации с источниками** — SLA, регуляторные ссылки (ФЗ-115, PSD2, GDPR, и т.д.), бизнес-правила, интеграционные детали, открытые вопросы с префиксом «⚠ Уточнить:»
- **Camunda 7 executability** — для User Tasks: `camunda:assignee` / `camunda:candidateGroups`; для Service Tasks: `camunda:type="external"` + `camunda:topic` либо `camunda:delegateExpression`; для Business Rule Tasks: `camunda:decisionRef`
- **Excel совпадает с XML byte-for-byte** — 9 проверок сверки прогоняются перед выдачей файла; любые расхождения фиксируются в статус-отчёте
- **Весь Excel на русском** — категории, приоритеты, типы элементов переведены; латиница только для whitelist (аббревиатуры, бренды, валюты, ISO durations, технические BPMN IDs в скрытых колонках)
- **Работа без внешних сервисов** — основной источник правил встроенный справочник (`references/camunda-knowledge-snapshot.md`); Context7 только сверяет редкие элементы, а без него скилл предупреждает об этом в выводе; HALT только при повреждённом архиве

## Чего скилл НЕ делает

- Не придумывает бизнес-правила, которых нет в исходном тексте — вместо этого добавляет «⚠ Уточнить» на схему
- Не выдаёт Excel без предварительного одобрения схемы
- Не скрывает расхождения между XML и Excel — если сверка нашла проблему, она в статус-отчёте
- Не даёт юридических выводов — регуляторные ссылки на схеме всегда указывают статью/пункт документа, но без трактовки
- Не генерирует XML для Camunda 8 / Zeebe — целевая платформа зафиксирована как Camunda 7 (Platform)

## Известные ограничения

- **Размер процесса.** Оптимальный: 8–25 узлов на одном уровне. Больше — DI-координаты начинают пересекаться, нужна декомпозиция (Level 0 + Level 1 + …). При 40+ узлах в плоской структуре качество layout падает.
- **Язык.** Только русский для семантических меток. Смешанные диаграммы (часть подписей на английском) не поддерживаются.
- **Платформа.** Только Camunda 7 Platform. Camunda 8 / Zeebe, Flowable, Activiti, jBPM, Bonita — не поддерживаются.
- **BPMN coverage.** Покрываются задачи (все подтипы), события (все стандартные), шлюзы (XOR / AND / OR / event-based), подпроцессы (embedded / event / call activity), data objects/stores. НЕ покрываются: BPMN Choreography diagrams, BPMN Conversations, ad-hoc subprocesses (экспериментально), transaction subprocesses.
- **Объём iterations.** Для сложных процессов (15+ узлов, 3+ уровня иерархии, 5+ пулов) — может потребоваться 2–3 итерации правок перед получением корректного результата.
- **Справочник обновляется вручную.** Context7 сверяет только отдельные редкие элементы, остальное скилл берёт из встроенного справочника (подробнее в секции «Требования»). Инструкция по обновлению ниже.

## Refresh snapshot procedure

Локальный `references/camunda-knowledge-snapshot.md` — курированная выжимка Camunda docs. Рекомендуется обновлять раз в 6 месяцев или после мажорного обновления Camunda 7.

**Как обновить:**

1. Проверить дату в шапке snapshot-файла (`snapshot_date`).
2. Если > 6 месяцев — открыть чат с Claude, где подключён Context7.
3. Сказать: «Обнови snapshot Camunda knowledge. Сохрани новую версию в `references/camunda-knowledge-snapshot.md`. Увеличь `snapshot_version` и `snapshot_date`.»
4. Claude пройдётся по разделам snapshot'а, сверит каждый с Context7 (`query-docs`, библиотека `/websites/camunda_manual`, только страницы `docs.camunda.org/manual/7.24/`), обновит изменившиеся куски и увеличит версию. Оглавление в начале файла обновляется вместе с заголовками.
5. Каждый изменённый пример XML и каждое правило с пометкой «проверено движком» перепроверить деплоем и запуском на движке Camunda 7.24 с настройками по умолчанию.
6. Пересобрать `.skill` архив и перераспространить.

Следующее плановое обновление: см. `maintenance_note` в заголовке snapshot-файла.

## Troubleshooting / FAQ

**Context7 не подключается.** Проверьте в Settings → Connectors, что URL указан точно: `https://mcp.context7.com/mcp`, и задайте контрольный вопрос из раздела «Подключение Context7». Перезапустите чат, иногда сессия коннектора истекает. **Без Context7 скилл продолжает работать по встроенному справочнику** и предупреждает об этом перед вопросом об одобрении схемы. Перед деплоем проверьте схему на тестовом движке Camunda 7 или в Camunda Modeler 7.x.

**XML не открывается в Camunda Modeler — «пустой холст».** Обычно означает проблему с BPMN DI. Запросите у Claude: «Проверь DI в XML — все ли узлы имеют BPMNShape?». Скилл пересоберёт DI-секцию. Если проблема сохраняется — приложите XML и скриншот Modeler в чат, Claude попросит фрагмент ошибки.

**Excel частично на английском.** Не должно случаться — 10-я проверка reconciliation ловит это и автоматически правит. Если всё же пролетело: укажите Claude, какие именно ячейки на английском (лист, колонка, значение) — перегенерирует с корректным переводом.

**Сгенерировался `zeebe:*` вместо `camunda:*`.** Целевая платформа захардкожена как Camunda 7, но теоретически может проскочить. Напишите Claude: «В XML есть zeebe-атрибуты. Платформа Camunda 7, замени на camunda». Скилл перегенерирует.

**Диаграмма с 30+ узлами визуально «сломана».** Скилл должен был сделать декомпозицию на Step 4, но пропустил. Попросите: «Разложи процесс на overview + drill-down подпроцессы; 5–7 фаз в overview, детали в каждом». Обычно после этого получается читаемый результат.

**Открытых вопросов «⚠ Уточнить» слишком много (10+).** Это не баг, это feature — скилл честно показывает, где в исходном тексте недостаточно деталей. Пройдитесь по листу «Открытые вопросы» в Excel с доменным экспертом, дополните, перегенерируйте.

## Обратная связь и итерации

Если скилл сработал неидеально — пропустил узел, неправильно выбрал топологию, ошибся в названии типа задачи, сгенерировал невалидный XML — напишите автору в Telegram [@zagreev](https://t.me/zagreev). Приложите:

- Текст исходника (транскрибацию / описание процесса)
- Что получилось (XML или Excel)
- Что ожидалось
- Версию скилла (см. заголовок README)

Рекомендуется итерировать на 2–3 реальных процессах из своей предметной области перед тем, как отдавать коллегам.

## Changelog

### v2.4.0 — 10 декабря 2026

Справочник Camunda 7 стал основным источником, Context7 вместо Kapa.

- Встроенный справочник `references/camunda-knowledge-snapshot.md` читается целиком на шаге 1 в каждом запуске, с MCP или без него. В начало добавлено оглавление, шапка переписана: файл больше не запасной.
- Семь правил справочника помечены «проверено движком» с названием мутации или прогона на Camunda 7.24: срок хранения истории, `calledElement`, `camunda:collection`, условия JUEL, две проверки развилок XOR, порядок аннотаций, `camunda:initiator`. Фрагмент документации их не отменяет.
- Kapa MCP (`camunda-docs.mcp.kapa.ai`) убран: он отвечал по Camunda 8. Необязательный источник теперь Context7, библиотека `/websites/camunda_manual`. Скилл обращается к нему на шаге 5 и при починке проверки 5, только по элементам, которых в справочнике нет или которые описаны кратко. За запуск не больше 3 запросов `query-docs` и 1 поиска `resolve-library-id`; в запросах только названия элементов и атрибутов; принимаются только фрагменты с `docs.camunda.org/manual/7.24/` и `/manual/latest/`.
- Три состояния источника и три комментария в начале XML: Context7 использован, подключён, но не понадобился, недоступен. Без Context7 скилл не останавливается и предупреждает об этом на шаге 7.
- Frontmatter: убраны `requires_mcp` и `snapshot_expiry`, добавлено стандартное поле `compatibility`.
- README: раздел «Требования», подключение Context7 в claude.ai и Claude Code, контрольный вопрос, процедура обновления справочника. SECURITY: угрозы стороннего источника и что уходит в Context7.
- `references/input-classification.md`: режимы Validate/Fix теперь обещаны «в следующих версиях», а не в v2.4.0 (этот релиз их не добавляет).
- Тесты: новый `tests/release/test_docs_source.py` (нет Kapa в архиве, контракт текста, пометки «проверено движком», оглавление); проверка срока снапшота в `test_metadata.py` заменена проверкой, что поля `snapshot_expiry` нет.

### v2.3.2 — 10 декабря 2026

Исправление генерации: схемы теперь разворачиваются на Camunda 7.20+ с настройками движка по умолчанию.

- Каждый `<bpmn:process>` получает `camunda:historyTimeToLive="P180D"`. Без него деплой на 7.20+ падает с ENGINE-12018. Значение выносится в лист «Допущения» с пометкой ⚠ Допущение.
- Условия на потоках только в JUEL `${…}`. Условия в FEEL (`= …`) деплоятся, но падают при выполнении. В чек-листе добавлена проверка зарезервированных слов JUEL.
- У каждого исходящего потока развилки XOR/OR, кроме потока по умолчанию (`default`), есть условие. Две ветви без условия движок отклоняет.
- Порядок дочерних элементов соответствует BPMN20.xsd, в том числе внутри узлов (ошибка cvc-complex-type.2.4.a при деплое).
- `calledElement` у Call Activity пишется без префикса `camunda:`, коллекция Multi-Instance задаётся через `camunda:collection`.
- `camunda:initiator` ставится на стартовое событие процесса, а не подпроцесса.
- Один `<bpmn:process>` на каждый моделируемый пул, вложенный подпроцесс с дочерними элементами и своей `BPMNPlane`.
- Обновлены `references/validation-checklist.md`, `camunda-knowledge-snapshot.md`, `annotation-style-guide.md`, `bpmn-patterns.md`.
- Проверено на встроенном движке Camunda 7.24 на трёх контрольных входах: деплой с настройками по умолчанию и полный проход экземпляров.

### v2.3.1 — 27 апреля 2026

Documentation hygiene patch.

- Исправлены даты snapshot Camunda docs в README: `2026-04-23` → `2026-04-26` (2 места) — соответствует фактическому `snapshot_date` в `SKILL.md` frontmatter и `references/camunda-knowledge-snapshot.md`.
- Исправлено количество BPMN-паттернов в описании архива: `8 готовых XML-паттернов` → `10` (добавлены `documentation pattern` и `glossary annotation pattern` в перечисление).
- Исправлено количество рекомендательных best practices в актуальных секциях: `10` → `11` (включён ранее пропущенный `naming and readability` — секция 8 в `validation-checklist.md`). Затронуты разделы «Что делает», «Как работает внутри» Step 6, «Типовой сценарий», Changelog v2.0. Исторические секции v1.0 / v1.1 не изменялись.
- Заголовок «Как работает внутри (9 шагов)» → «(11 шагов)» — учтены добавленные в v2.3.0 Step 0 (Input classification) и Step 1.5 (Clarification Wizard).
- Исправлена опечатка в Troubleshooting: «не все ли узлы имеют BPMNShape?» → «все ли узлы имеют BPMNShape?» (лишнее «не» меняло смысл фразы на противоположный).
- Подставлена фактическая дата релиза v2.3.0: `27 апреля 2026` (вместо placeholder `TBD`) в README и RELEASE.md.
- Добавлено 6 новых release-тестов в `tests/release/test_metadata.py`, защищающих от drift между README и source-of-truth файлами:
  - `test_changelog_release_date_is_filled` — блокирует публикацию, если дата текущей версии в changelog осталась `TBD` или `<дата...>`.
  - `test_historic_changelog_dates_are_filled` — защищает исторические секции changelog от регрессии на `TBD` после merge conflict.
  - `test_readme_snapshot_date_matches_frontmatter` — синхронизирует обе упоминания snapshot-даты в README со `snapshot_date` из `SKILL.md` frontmatter.
  - `test_readme_bpmn_patterns_count_matches_source` — синхронизирует число «N готовых XML-паттернов» в README с фактическим числом `## N.` секций в `references/bpmn-patterns.md`.
  - `test_readme_best_practices_count_matches_validation_checklist` — синхронизирует число «N рекомендательных best practices» в актуальных секциях README с числом optional-секций (≥ 8) в `references/validation-checklist.md`.
  - `test_release_md_has_current_version_section` — требует наличие pre-release checklist для текущей версии в `RELEASE.md`.
- Поведение генерации BPMN, валидации, Wizard, reuse-ID и Excel-выгрузки не изменялось.

### v2.3.0 — 27 апреля 2026

Wizard-only minor release.

- Добавлен Step 0 input classification: text-only, mixed input, Camunda 8 / `zeebe:*` reject, unsupported formats, invalid XML recovery/reject.
- Добавлен Clarification Wizard: 6 missing-facts categories, приоритет вопросов, hard limit 5 вопросов, режим генерации с допущениями.
- Добавлен Update scenario для text + existing BPMN/XML: Generate with reuse-ID и diff-summary после генерации.
- Validation checklist получил 5-level severity taxonomy: ERROR / TASK / REVIEW / WARNING / INFO.
- Добавлен новый annotation prefix `⚠ Допущение:` отдельно от `⚠ Уточнить:`.
- Excel template расширен листом «Допущения» для review принятых defaults.

### v2.2.0 — 26 апреля 2026

Rules and release-notes alignment patch.

- Добавлены правила выбора BPMN-типа задачи до навешивания Camunda extension attributes, чтобы не получать `unknown attribute` warnings в Camunda Modeler.
- Добавлены правила по naming, granularity, documentation и glossary annotations для более читаемых диаграмм.
- `validation-checklist.md`, `bpmn-patterns.md` и `camunda-knowledge-snapshot.md` синхронизированы с новой матрицей совместимости атрибутов и обновлённым fallback snapshot.
- Формат дат в changelog переведён на полный человекочитаемый вид `день месяц год` для всех видимых релизных секций.
- Поведение генерации BPMN, валидации и Excel-выгрузки не изменялось.

### v2.0.2 — 26 апреля 2026

Release hardening patch.

- Добавлен документированный release process: signing identity, различие SSH auth/deploy/signing keys, порядок tag/release, smoke-test и post-release checklist.
- Добавлен manual workflow `Release Verify` для проверки signed tag, GitHub Release и опубликованного `.skill`-артефакта.
- Усилены release-тесты: changelog должен содержать текущую версию, `.skill` должен иметь один top-level каталог и не включать `tests/`, `__pycache__`, `*.pyc`.
- Поведение повторной загрузки release asset сделано явным: `overwrite_files: true`, `fail_on_unmatched_files: true`; повторный tag push разрешён только для явного release repair без смены target commit.
- Поведение BPMN-генерации, валидации и Excel-выгрузки не изменялось.

### v2.0.1 — 26 апреля 2026

Release hygiene patch.

- Подтверждён состав `.skill`-архива: `LICENSE`, `CONTRIBUTING.md`, `SECURITY.md` присутствуют в публикуемом артефакте.
- Добавлен пакет release/package-тестов (`tests/release/`): проверка version metadata, состава архива, markdown-ссылок внутри пакета, документационного контракта, компилируемости Python-сниппетов и парсинга XML-сниппетов.
- CI-gate: новые тесты прогоняются и в `release-checks.yml`, и в `build-skill.yml` перед публикацией.
- Dry-run `.skill` прикрепляется к каждому CI-run как артефакт для визуальной проверки состава.
- Поведение BPMN-генерации, валидации и Excel-выгрузки не изменялось.

### v2.0 — 25 апреля 2026

Поддерживаемый публичный релиз с воспроизводимым `.skill`-артефактом и полной релизной документацией.

**Про нумерацию.** Версии 1.0 и 1.1 существовали как внутренние отметки в процессе разработки и ранней публикации. исторический GitHub Release v1.1.0 был создан автоматически без релизных заметок и без полного пакета метаданных. v2.0 — первая поддерживаемая публичная точка скачивания с описанным артефактом, changelog и release notes. Внутренние changelog-секции v1.0 и v1.1 сохранены ниже как история разработки.

**Что в релизе.**

Основной workflow:
- 9-шаговый pipeline: загрузка Camunda knowledge → классификация входа → выбор топологии → выбор декомпозиции → генерация BPMN 2.0 XML → валидация → показ пользователю с approval gate → Excel-выгрузка → reconciliation BPMN ↔ Excel
- Целевая платформа: Camunda 7 (Platform), все extension elements в namespace `camunda:*`
- Полная локализация: семантические метки BPMN (имена пулов, лэйнов, задач, событий, шлюзов, условий на стрелках) — на русском; продуктовые и бренд-названия из whitelist (Camunda, SBM, n11, Fibabanka и др.) сохраняются как есть; технические BPMN id остаются в латинице

Отказоустойчивость:
- Трёхступенчатый fallback при загрузке Camunda knowledge: Camunda MCP (preferred, live docs) → локальный snapshot `camunda-knowledge-snapshot.md` (~1170 строк, hybrid-выжимка Camunda 7 docs) → HALT только при повреждённой установке
- Degraded-mode warning в Step 7: при использовании snapshot — явное предупреждение пользователю с рекомендациями для prod-деплоя
- Дата обновления snapshot вынесена в H1-заголовок файла; инструкция по обновлению — в секции «Refresh snapshot procedure» README

Валидация и качество:
- 7 блокирующих проверок XML: well-formedness, BPMN schema conformance, structural integrity (10 подпунктов: sequence flows, start/end events, reachability, gateway fan-in/out, infinite loops, event references, boundary events, duplicate IDs, subprocess types, data objects), message flows и collaboration, Camunda 7 executability, DI completeness, language conformance
- 11 рекомендательных best practices (на основе Camunda bpmnlint и docs): naming and readability, technical ID naming, business-side event labels, business vs technical errors, happy path emphasis, sentence case, один executable process в collaboration, alignment имени файла с process ID, unused resources, empty process, circular call activity detection
- 9 проверок reconciliation Excel ↔ BPMN перед выдачей файла: node count parity, ID-level mapping, name parity, lane/pool parity, gateway decision rules, end event outcomes, annotation coverage, execution order sanity, UTF-8 integrity

Excel-спецификация:
- 9-колоночный лист «Спецификация»: №, Элемент BPMN, Название, Тип, Участник, Описание/Бизнес-правила, Входные данные, Выходные данные, Примечания/Compliance
- Лист «Участники»: пулы и лэйны с описанием ролей и количеством задач
- Лист «Открытые вопросы»: все аннотации «⚠ Уточнить» — сведённый чек-лист для следующей встречи с категорией и приоритетом
- Цветовая кодировка типов BPMN, скрытая колонка `_BPMN_ID` для сверки, freeze panes, wrap text
- Excel-выгрузка только после явного approval пользователем диаграммы

Покрытие отраслей (34 процесса в 8 reference-файлах):
- **fintech-patterns.md** — 17 процессов: KYC (retail) / KYB / Seller KYB / BaaS onboarding / Payment authorization / 3DS-SCA / P2P-cross-border / Chargeback / Refund / BNPL / Collection / Leasing / Factoring / Settlement-payout / Regulatory reporting / Seller lending / RBF (Merchant Cash Advance)
- **marketplace-patterns.md** — 5 процессов: Order-to-cash / Returns / Pick-Pack-Ship / Seller discovery / Cross-border marketplace
- **project-finance-patterns.md** — 4 процесса: Розничная ипотека / Кредитование застройщиков (214-ФЗ) / Проектное финансирование (SPV, IC) / Workout
- **healthcare-patterns.md** — 2 процесса: приём пациента, диспансеризация
- **manufacturing-patterns.md** — 1 процесс: производственный заказ
- **hr-patterns.md** — 2 процесса: онбординг, отпуск
- **public-sector-patterns.md** — 1 процесс: государственная услуга (210-ФЗ)
- **it-ops-patterns.md** — 2 процесса: incident management, change management

Compliance-рамка покрывает: РФ (115-ФЗ, 353-ФЗ, 161-ФЗ, 102-ФЗ, 214-ФЗ, 151-ФЗ, 230-ФЗ, 152-ФЗ, 54-ФЗ, 63-ФЗ, 210-ФЗ, ГК РФ, НК РФ, Положения ЦБ РФ 266-П, 383-П, 499-П, 590-П, 611-П, 4212-У), ЕАЭС (UZ ЗРУ-765, KZ ARDFM AEIR cap, BY), Турция (BDDK, Закон 6493, Закон 6502, Yönetmelik R.G. 31704), Эфиопия (NBE Directive ONPS/10/2025, Reg. 586/2026), США (HIPAA), ЕС (GDPR, PSD2, EHDS, Directive 2011/83/EU), международные стандарты (FATF 40 Recommendations, IFC Performance Standards, ISO 9001, IATF 16949, GMP, ITIL 4, PCI DSS).

Артефакт `bpmn-process-modeler.skill` собирается автоматически через GitHub Actions (`.github/workflows/build-skill.yml`) при push любого тега `v*` и публикуется в GitHub Release.

### v1.1 — 24 апреля 2026

Отказоустойчивость при недоступности Camunda MCP + методология построения в snapshot.

- Добавлен `references/camunda-knowledge-snapshot.md` (~1170 строк) — hybrid-выжимка Camunda 7 документации: корневая XML-структура, все 8 типов задач, все события и шлюзы с примерами, subprocesses + multi-instance, collaboration, DI с размерами и координатами, textAnnotation, error / message / timer / compensation events, best practices, FEEL reserved words, whitelist токенов, **методология построения (раздел 18): happy path first, explicit modeling, симметрия, reading direction, декомпозиция, сводный список anti-patterns**
- Дата обновления snapshot вынесена в H1-заголовок файла (заметна сразу при открытии)
- Step 1 переработан: трёхступенчатый fallback — MCP (preferred) → snapshot → HALT (только при повреждённом архиве). Скилл больше не останавливается при недоступности MCP
- Hard rule №1 обновлён соответственно: одна из двух опций (MCP или snapshot) ОБЯЗАНА успеть до генерации XML
- Step 7 получил явный warning в degraded mode — перед approval prompt выводится сообщение про использование snapshot и рекомендации для prod-деплоя
- В README добавлены секции «Refresh snapshot procedure» (инструкция ручного обновления раз в 6 месяцев) и обновлённый troubleshooting по MCP

### v1.0 — 24 апреля 2026
Первый публичный релиз.

- 9-шаговый workflow: Camunda MCP → классификация → топология → декомпозиция → XML → валидация → показ → Excel → reconciliation
- 7 блокирующих проверок XML + 10 рекомендательных best practices (на базе Camunda bpmnlint)
- 9-колоночная Excel-спецификация + лист «Участники» + лист «Открытые вопросы»
- Поддержка 24 отраслевых процессов в 8 reference-файлах (финтех, маркетплейс, проектное финансирование, и др.)
- Полная локализация: все семантические метки BPMN и все пользовательские ячейки Excel — на русском; whitelist для аббревиатур / брендов / ISO-форматов
- Camunda 7 Platform executability (`camunda:*` extensions, без `zeebe:*`)

## Благодарности

- **Camunda team** — за подробную документацию [docs.camunda.io](https://docs.camunda.io), особенно Best-practices раздел, который стал основой большинства правил скилла
- **bpmn-io team** — за open-source `bpmnlint` и `bpmn-js`, чьи правила валидации использованы в Check 3 и Check 6

## Лицензия

MIT License

Copyright (c) 2026 Andrey Zagreev

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the "Software"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.
