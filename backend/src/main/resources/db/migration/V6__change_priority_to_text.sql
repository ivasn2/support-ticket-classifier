ALTER TABLE tickets
    ALTER COLUMN priority TYPE VARCHAR(255)
    USING CASE priority
        WHEN 3 THEN 'Критический'
        WHEN 2 THEN 'Высокий'
        WHEN 1 THEN 'Низкий'
        ELSE priority::text
    END;

ALTER TABLE prioritization_results
    ALTER COLUMN priority TYPE VARCHAR(255)
    USING CASE priority
        WHEN 3 THEN 'Критический'
        WHEN 2 THEN 'Высокий'
        WHEN 1 THEN 'Низкий'
        ELSE priority::text
    END;
