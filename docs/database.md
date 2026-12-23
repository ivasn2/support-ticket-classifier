# База данных `ticket_classifier_db`

Схема создаётся миграциями Flyway V1–V8.

```mermaid
erDiagram
    CATEGORIES |o--o{ TICKETS : "category_id"
    TICKETS ||--o| PRIORITIZATION_RESULTS : "ticket_id"
    CATEGORIES {
        bigint id PK
        varchar name UK "NOT NULL"
    }
    TICKETS {
        bigint id PK
        varchar title "NOT NULL"
        text description "NOT NULL"
        bigint category_id FK "NULL, если ML недоступен"
        varchar sentiment "CHECK"
        varchar priority "CHECK"
        varchar criticality "CHECK"
        varchar status "NOT NULL, CHECK"
        timestamp created_at "NOT NULL"
        timestamp answered_at
    }
    PRIORITIZATION_RESULTS {
        bigint id PK
        bigint ticket_id FK,UK "NOT NULL"
        varchar sentiment
        varchar priority
        double confidence
    }
```

## Сущности из задачи №16

| Сущность в плане | Реализация |
|---|---|
| Ticket | таблица `tickets`, класс `Ticket` |
| Category | таблица `categories`, класс `Category` |
| SentimentResult | столбец `tickets.sentiment` (один результат на обращение) |
| PriorityResult | столбец `tickets.priority`; таблица `prioritization_results` создана и имеет класс `PrioritizationResult`, но приложением пока не заполняется |

## Ключи, индексы и ограничения

Первичные ключи — `id` во всех таблицах. Внешние: `tickets.category_id`, `prioritization_results.ticket_id` (уникальный).
Индексы (V8): `status`, `category_id`, `sentiment`, `(priority, created_at DESC)`.
CHECK (V8): `status`, `priority`, `sentiment`, `criticality`; добавлены как `NOT VALID`, чтобы старые строки не блокировали миграцию.
