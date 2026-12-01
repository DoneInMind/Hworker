# testing_system — тестирующая система HWorker

Рабочая (staging) копия нового слоя данных и минимального конвейера тестирования HWorker.
Это **не самостоятельный пакет**: модули рассчитаны на то, что лежат внутри HWorker и
импортируют `..depot`. Здесь они собраны вместе, чтобы их можно было ревьюить и переносить.

## Структура

| Путь | Что это | Куда ложится в HWorker |
|---|---|---|
| `ids.py` | хэши, теги, ключи объектов | `hworker/testing/ids.py` |
| `testing_src/*.py` | модули конвейера | `hworker/testing/*.py` |
| `objects.py` | объекты depot | дописать в `hworker/depot/objects.py` |
| `models.py` | SQLAlchemy-модели | дописать в `hworker/depot/database/models.py` |
| `functions.py` | store/search | заменить `hworker/depot/database/functions.py` |
| `assemble.py` | сборка рабочей копии | инструмент разработки |
| `storage_check.py` | интеграционная проверка хранилища | тест |
| `zero_test.py` | сквозной нулевой прогон | тест |
| `zero_delta_test.py` | демонстрация частичной инвалидации | тест |
| `tests/test_ids.py` | юнит-тесты ключей | тест |
| `tools/` | вспомогательные скрипты (диагностика, отчёт) | — |
| `docs/` | отчёт и диаграммы | — |

## Модули конвейера

- `package.py` — сборка/разбор `TestPackage`;
- `parse.py` — разбор посылки (`Homework`) на `ParseReport`, `TestCase`, `solution`;
- `qualify.py` — квалификация входа (`TestStatus`) и пакета (`PackageStatus`);
- `runner.py` — интерфейс раннера и `StubRunner` (эхо входа);
- `execute.py` — прогон решения с кэшем `RunResult`;
- `verdict.py` — классификация падения, сравнение, интерпретация;
- `mutation.py` — мутационное тестирование (заглушка);
- `pipeline.py` — полный проход задания, `interpret_pair` (Outcome + Verdict);
- `delta.py` — change-driven `retest_*` и статистика `DeltaStats`.

## Запуск

Нужен локальный HWorker (публичный репозиторий). `base/HWorker-main` в этот репозиторий
не входит — положите туда клон HWorker или поправьте путь в `assemble.py`.

```bash
python -m venv .venv
.venv/bin/pip install -r requirements.txt

python assemble.py        # собирает work/HWorker-main
python storage_check.py   # STORAGE OK
python zero_test.py       # ZERO OK
python zero_delta_test.py # DELTA OK
pytest -q tests/test_ids.py
```

На Windows у venv путь `.venv\bin\python.exe` (не `Scripts`), поэтому команды запускаются
через него.

## Что уже реализовано

- типизированные объекты depot и SQLAlchemy-модели (9 таблиц);
- `store`/`search`, версионные и неверсионные объекты, индексы по хэшам;
- кэш `TestStatus`, `RunResult`, `Outcome`, `Verdict`;
- outcome-нормализация: вердикт-значение отдельно, факт-вердикт отдельно;
- change-driven `retest_solution`, `retest_test`, `retest_reference`, `retest_compare`;
- минимальный конвейер: пакет → разбор → квалификация → прогон → вердикт → снимок раунда.

## Ограничения (пока)

- `StubRunner` только эхо; реальной изоляции/запуска нет;
- валидатор всегда `valid`, эталон — эхо;
- мутационное тестирование — заглушка;
- назначения тестов не хранятся графом: пул общий (все решения × все тесты);
- нет нормализации `Outcome` в отдельную модель публикации.

## Документы

- `docs/ОТЧЁТ_лёгкий_объекты_БД_хэши.docx` — лёгкий отчёт: объекты, схема БД, хэши и корректность;
- `docs/db_schema.png` — схема таблиц и колонок;
- `docs/db_storage.png` — таблица `verdict` в деталях + файл/WAL/страницы/B-tree;
- `docs/ОБЗОР_модели_данных_и_частичной_инвалидации.txt` — подробный разбор модели.
