# Hworker

## testing_system

Новый слой данных тестирующей системы HWorker (staging-копия): [`testing_system/`](testing_system/).

Внутри — объекты depot, SQLAlchemy-модели, `store/search`, кэш, outcome-нормализация,
change-driven `retest_*`, минимальный конвейер и нулевые тесты.

Подробности и инструкции — в [`testing_system/README.md`](testing_system/README.md).
