INSERT INTO categories (name) VALUES ('bug'), ('feature'), ('documentation')
ON CONFLICT (name) DO NOTHING;

UPDATE tickets SET status = 'NEW' WHERE status IS NULL;
UPDATE tickets SET created_at = CURRENT_TIMESTAMP WHERE created_at IS NULL;

ALTER TABLE tickets ALTER COLUMN status SET DEFAULT 'NEW';
ALTER TABLE tickets ALTER COLUMN status SET NOT NULL;
ALTER TABLE tickets ALTER COLUMN created_at SET DEFAULT CURRENT_TIMESTAMP;
ALTER TABLE tickets ALTER COLUMN created_at SET NOT NULL;

-- NOT VALID: новые строки проверяются, старые данные не блокируют миграцию.
ALTER TABLE tickets ADD CONSTRAINT chk_tickets_status
    CHECK (status IN ('NEW', 'IN_WORK', 'RESOLVED')) NOT VALID;
ALTER TABLE tickets ADD CONSTRAINT chk_tickets_priority
    CHECK (priority IN ('Critical', 'High', 'Medium', 'Low')) NOT VALID;
ALTER TABLE tickets ADD CONSTRAINT chk_tickets_sentiment
    CHECK (sentiment IN ('negative', 'neutral', 'positive')) NOT VALID;
ALTER TABLE tickets ADD CONSTRAINT chk_tickets_criticality
    CHECK (criticality IN ('HIGH', 'CRITICAL')) NOT VALID;

CREATE INDEX idx_tickets_status ON tickets (status);
CREATE INDEX idx_tickets_category_id ON tickets (category_id);
CREATE INDEX idx_tickets_sentiment ON tickets (sentiment);
CREATE INDEX idx_tickets_priority_created ON tickets (priority, created_at DESC);
