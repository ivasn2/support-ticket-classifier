# Инструкция и сценарий демонстрации

## Подготовка (один раз)
1. Установить Python 3.11/3.12, JDK 17+, PostgreSQL 16.
2. Создать базу: `createdb -U postgres ticket_classifier_db` (или в pgAdmin).
3. `cd prod; python -m venv .venv; .\.venv\Scripts\Activate.ps1; pip install -r requirements.txt; python train_model.py`
4. Первый запуск ML API скачивает ruBERT с huggingface.co (нужен интернет).

## Запуск (из корня)
`$env:DB_PASSWORD = "<ваш пароль>"` и `.\start-local.ps1`

## Показ (5–7 минут)
1. `http://localhost:8000/docs` — `/predict` с текстом «Приложение вылетает при запуске».
2. Создать 3 обращения (ошибка, новая функция, документация) запросами из `docs/requests.http`.
3. `GET /tickets` — порядок по приоритету; затем фильтр `?category=bug`.
4. `PATCH /tickets/{id}/status` → `IN_WORK`, затем `RESOLVED` (появляется `answeredAt`).
5. Остановить ML, создать обращение: `classified=false`.
6. Запустить ML, `POST /tickets/{id}/classify`.
7. Метрики: `docs/ml-pipeline.md`; честно сказать, что Macro F1 = 0.7972 при целевом значении 0.80. Accuracy тональности не заявлять: независимая ручная разметка ещё не подготовлена.

## Статус готовности демо

Автоматические тесты Backend, ML и правил приоритезации прошли в GitHub Actions (run #51330213676). Это не является подтверждением живого end-to-end прогона с загруженной ruBERT-моделью. Перед защитой нужно вручную выполнить шаги 1–6, проверить фактические ответы API и записать результаты. Если полный сценарий не был прогнан на целевом окружении, не заявлять, что ручная демонстрация уже проверена.
