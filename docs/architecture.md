# Архитектура системы

## Компоненты

- **Клиент / Swagger UI** — отправляет запросы в REST API backend.
- **Backend (Java 17, Spring Boot)** — принимает обращения, вызывает ML-сервис, сохраняет тикеты и предоставляет операции просмотра и изменения статуса.
- **ML-сервис (Python, FastAPI)** — определяет категорию обращения, тональность и приоритет.
- **PostgreSQL** — хранит обращения, категории и результаты обработки.

## Диаграмма взаимодействия

```mermaid
flowchart LR
    U[Пользователь / оператор] -->|HTTP REST| B[Backend<br/>Spring Boot]
    B -->|POST /predict| M[ML-сервис<br/>FastAPI]
    M -->|category, sentiment, priority| B
    B -->|JPA / SQL| DB[(PostgreSQL)]
    DB -->|Данные тикетов| B
    B -->|JSON response| U
```

## Сценарий создания обращения

1. Клиент отправляет `POST /tickets` с темой, описанием и необязательной критичностью.
2. Backend передаёт описание в ML-сервис: `POST /predict`.
3. ML-сервис возвращает категорию, тональность и текстовый приоритет.
4. Backend сохраняет тикет и связь с категорией в PostgreSQL.
5. Если ML-сервис недоступен, тикет всё равно сохраняется без результатов классификации.

## Локальные адреса

- Backend: `http://localhost:8080`
- ML API: `http://localhost:8000`
- ML Swagger: `http://localhost:8000/docs`
- ML health check: `http://localhost:8000/health`

Backend использует настройку `ml.service.url` из `application.properties`.

## Надёжность
Таймауты вызова ML: соединение 1 с, ответ 5 с (`ML_CONNECT_TIMEOUT_MS`, `ML_READ_TIMEOUT_MS`). При ошибке или недопустимом ответе тикет сохраняется с `classified=false`; повтор — `POST /tickets/{id}/classify`. В ML передаются тема и описание.
