# Классификатор обращений технической поддержки

Учебный проект: backend на Java / Spring Boot, ML-микросервис на Python / FastAPI и PostgreSQL.

## Структура

- `backend/` — REST API, бизнес-логика и работа с PostgreSQL.
- `prod/` — подготовка данных, обучение классификатора категорий и ML API.
- `docs/` — техническая спецификация, OpenAPI, архитектура и критерии приёмки.

## Запуск локально

### 0. Что установить

Python 3.11/3.12, JDK 17+, PostgreSQL 16. При первом запуске ML API скачивается ruBERT (нужен интернет).

### 1. Подготовить ML-модель (один раз)

Откройте терминал в каталоге `prod`:

```powershell
pip install -r requirements.txt
python train_model.py
```

Обученная модель сохраняется локально в `prod/models/category_model.joblib`. Каталог с моделью исключён из Git, поэтому после нового клонирования репозитория обучение нужно выполнить повторно.

### 2. Запустить ML API

В терминале из каталога `prod`:

```powershell
uvicorn api:app --reload --port 8000
```

Проверка: `http://localhost:8000/health`

Документация ML API: `http://localhost:8000/docs`

Пример запроса `POST /predict`:

```json
{
  "text": "Приложение постоянно вылетает при запуске"
}
```

Пример структуры ответа (приоритеты возвращаются на английском языке):

```json
{
  "category": "bug",
  "sentiment": "negative",
  "priority": "Critical"
}
```

### 3. Подготовить PostgreSQL

Создайте базу данных с именем `ticket_classifier_db`. По умолчанию используются пользователь PostgreSQL `postgres` и локальная база `ticket_classifier_db`.
Настройки можно переопределить переменными окружения `DB_URL`, `DB_USERNAME`, `DB_PASSWORD` и `ML_SERVICE_URL`.

### 4. Запустить Backend

Откройте второй терминал в каталоге `backend`:

```powershell
$secure = Read-Host "Пароль PostgreSQL" -AsSecureString
$env:DB_PASSWORD = [System.Net.NetworkCredential]::new("", $secure).Password
.\mvnw.cmd spring-boot:run
```

Миграции Flyway применяются при запуске приложения. Backend доступен по адресу `http://localhost:8080` и вызывает ML API по адресу `http://localhost:8000`.

## Быстрый запуск всего проекта в Windows

После установки зависимостей, обучения модели и настройки PostgreSQL откройте PowerShell в корне репозитория и выполните:

```powershell
$secure = Read-Host "Пароль PostgreSQL" -AsSecureString
$env:DB_PASSWORD = [System.Net.NetworkCredential]::new("", $secure).Password
.\start-local.ps1
```

Скрипт проверяет наличие локальной ML-модели, запускает актуальную версию ML API и затем Backend. Если на порту 8000 остался старый процесс именно этого ML API, скрипт перезапустит его. Другие приложения он не завершает.

## Windows: проверка UTF-8 и повторная классификация старых тикетов

Для проверки русскоязычного текста в Windows PowerShell (из корня репозитория, при запущенных ML API и Backend) выполни:

```powershell
.\\scripts\\demo-utf8.ps1
```

Скрипт включает UTF-8 для консоли, отправляет JSON именно в UTF-8 и сравнивает текст после сохранения в PostgreSQL и повторного чтения через API. В конце он проверяет, что ML заполнил категорию, приоритет и тональность.

Чтобы повторно классифицировать старые обращения, у которых отсутствуют результаты ML:

```powershell
.\\scripts\\reclassify-unclassified.ps1
```

Скрипт вызывает существующий `POST /tickets/{id}/classify` для каждого такого обращения и не меняет текст или статус. Если текст уже был сохранён в базе как `????`, исходные символы из этих знаков восстановить автоматически нельзя — такое обращение нужно создать заново с корректной UTF-8 передачей.

Backend принудительно использует UTF-8 для HTTP-запросов и ответов через `server.servlet.encoding.*`.

## Основные Backend endpoints

| Метод | Путь | Назначение |
|---|---|---|
| POST | `/tickets` | Создать тикет и запросить классификацию у ML |
| GET | `/tickets` | Получить список тикетов |
| GET | `/tickets?category=bug&sentiment=negative&status=NEW` | Фильтрация |
| GET | `/tickets/{id}` | Получить тикет по ID |
| PATCH | `/tickets/{id}/status` | Изменить статус |

При недоступности ML-сервиса backend сохраняет тикет без автоматически рассчитанных полей.

## Документация

- [Техническая спецификация](docs/technical-specification.md)
- [OpenAPI](docs/openapi.yaml)
- [Архитектура](docs/architecture.md)
- [Критерии приёмки и статус проверок](docs/acceptance-criteria.md)

## Результаты и ограничения

Macro F1 классификатора на независимом тесте — **0.7972** (до доработки — 0.77; целевой порог ТЗ 0.80 пока не достигнут). Accuracy тональности на независимой выборке с ручной разметкой не измерена. Производительность полной системы с ruBERT и нагрузка не измерялись. Подробности: [ML pipeline](docs/ml-pipeline.md), [тестирование](docs/testing.md), [демонстрация](docs/demo-script.md), [база данных](docs/database.md), [открытые вопросы](docs/known-gaps.md).

Последняя проверка GitHub Actions — [run #51333104512](https://github.com/ivasn2/support-ticket-classifier/actions/runs/51333104512): Backend tests, ML prioritization tests и ML tests завершились успешно; в ML-наборе — 30 passed. В том же запуске подбор C по 5-fold CV выбрал C=3 (CV Macro F1=0.8064), но holdout Macro F1 остался 0.7972. Это подтверждает автоматические наборы и повторяемость baseline, но не заменяет ручной запуск полного сценария с реальной ruBERT-моделью.

После недоступности ML обращение можно классифицировать повторно: `POST /tickets/{id}/classify`.

## Проверка ML и приоритезации

### Проверка правил приоритезации

Правила вынесены в `prod/prioritization.py`. Проверяются все 9 сочетаний трёх категорий и трёх тональностей.

Из каталога `prod` выполните:

```powershell
python -m unittest -v test_prioritization
python evaluate_priority.py
```

Второй скрипт создаёт `prod/priority_evaluation_report.md` с ожидаемыми и фактическими приоритетами.

### Оценка точности sentiment-модели

Для измерения Accuracy нужна независимая тестовая выборка с правильными метками, назначенными человеком. Сравнение ruBERT с VADER не заменяет такую разметку.

Поместите файл `prod/sentiment_test.csv` со столбцами:

- `translated_text` — текст обращения на русском языке;
- `true_sentiment` — проверенная человеком метка: `negative`, `neutral`, `positive` (допускаются также `Негативная`, `Нейтральная`, `Позитивная`).

Запуск из каталога `prod`:

```powershell
python evaluate_sentiment.py
```

При других названиях столбцов их можно передать аргументами `--text-column` и `--label-column`. Скрипт сохранит `sentiment_evaluation_report.txt` и `sentiment_predictions.csv`. Порог из ТЗ — Accuracy не ниже 0.80.

**Важно:** нельзя использовать предсказания ruBERT или VADER в качестве `true_sentiment`. Набор должен быть независимым от проверяемой модели.

## Backend: формат ошибок и валидация

Ошибки API возвращаются в едином JSON-формате с полями `timestamp`, `status`, `error`, `message`, `path` и `validationErrors`. Для неверных DTO поле `validationErrors` содержит ошибки по именам полей. Например:

```json
{
  "timestamp": "2026-12-16T12:00:00Z",
  "status": 400,
  "error": "Bad Request",
  "message": "Request validation failed",
  "path": "/tickets",
  "validationErrors": {
    "title": "Title must not be blank"
  }
}
```

`CreateTicketRequest` проверяет непустые тему и описание, длину темы до 255 символов и описания до 10000 символов. `UpdateTicketStatusRequest` требует поле `status`.

HTTP-логирование записывает метод, путь, статус и длительность запроса; тела запросов и ответов не логируются.
