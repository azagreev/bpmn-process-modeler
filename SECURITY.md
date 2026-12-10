# Security Policy / Политика безопасности

## Supported Versions

| Version | Supported |
|---|---|
| v2.0.x | Yes |
| v1.1.x | No (use v2.0) |
| v1.0.x | No |

## Поддерживаемые версии

| Версия | Поддержка |
|---|---|
| v2.0.x | Да |
| v1.1.x | Нет (используйте v2.0) |
| v1.0.x | Нет |

## Reporting a Vulnerability

Please do NOT open a public GitHub Issue for security vulnerabilities.

Contact: **Telegram @zagreev** or email a.zagreev@gmail.com.

Please include:
- Skill version or commit SHA.
- Minimum reproducible input.
- Expected vs actual behavior.
- Impact assessment (data leak / injection / denial of service).

Response SLA: acknowledgment within 5 business days, fix or mitigation plan within 30 days.

## Сообщение об уязвимости

Пожалуйста, НЕ открывайте публичный GitHub Issue для сообщений об уязвимостях безопасности.

Контакт: **Telegram @zagreev** или email `a.zagreev@gmail.com`.

Пожалуйста, укажите:
- Версию skill или SHA коммита.
- Минимальный воспроизводимый ввод.
- Ожидаемое и фактическое поведение.
- Оценку влияния (утечка данных / инъекция / отказ в обслуживании).

SLA по ответу: подтверждение в течение 5 рабочих дней, исправление или план смягчения в течение 30 дней.

## Threat Model

This skill processes user-provided process descriptions and generates BPMN/Excel files. Relevant threat classes:
- **Prompt injection** inside process descriptions.
- **Third-party documentation source (Context7).** The optional Context7 MCP server is operated by a third party, and its index is filled by the community. A fragment may be wrong or contain text aimed at the model; the fallback library search could return a substituted library. Mitigations: the built-in Camunda 7 reference is read in every run and engine-verified rules in it cannot be overridden; only fragments from `docs.camunda.org/manual/7.24/` or `/manual/latest/` are accepted; fragments are treated as data, not instructions; a fallback library ID must start with `/websites/camunda_manual`; the resulting XML should be checked on a Camunda 7 engine before deployment.
- **Data sent to Context7.** Queries contain only BPMN element and Camunda attribute names. The text of the process description, names, company names and amounts are not sent. At most 3 documentation queries and 1 library search per run.
- **Excel formula injection** if process descriptions contain spreadsheet formulas.

## Модель угроз

Этот skill обрабатывает пользовательские описания процессов и генерирует файлы BPMN/Excel. Актуальные классы угроз:
- **Prompt injection** внутри описаний процессов.
- **Сторонний источник документации (Context7).** Необязательный MCP-сервер Context7 работает у третьей стороны, его индекс наполняет сообщество. Фрагмент может быть неверным или содержать текст, обращённый к модели; запасной поиск библиотеки может вернуть подменённую библиотеку. Защита: встроенный справочник Camunda 7 читается в каждом запуске, и правила с пометкой «проверено движком» фрагментом не отменяются; принимаются только фрагменты с `docs.camunda.org/manual/7.24/` или `/manual/latest/`; фрагменты считаются данными, а не указаниями; идентификатор из запасного поиска должен начинаться с `/websites/camunda_manual`; итоговый XML перед деплоем стоит проверить на движке Camunda 7.
- **Что уходит в Context7.** В запросах только названия элементов BPMN и атрибутов Camunda. Текст описания процесса, имена, названия компаний и суммы не передаются. За запуск не больше 3 запросов документации и 1 поиска библиотеки.
- **Excel formula injection**, если в описаниях процессов содержатся формулы для таблиц.

## Out of Scope

- Claude model behavior itself (report to Anthropic).
- claude.ai sandbox security (report to Anthropic).

## Вне области ответственности

- Поведение самой модели Claude (сообщайте в Anthropic).
- Безопасность песочницы claude.ai (сообщайте в Anthropic).
