UPDATE tickets
SET priority = CASE priority
    WHEN 'Критический' THEN 'Critical'
    WHEN 'Высокий' THEN 'High'
    WHEN 'Средний' THEN 'Medium'
    WHEN 'Низкий' THEN 'Low'
    ELSE priority
END
WHERE priority IN ('Критический', 'Высокий', 'Средний', 'Низкий');

UPDATE prioritization_results
SET priority = CASE priority
    WHEN 'Критический' THEN 'Critical'
    WHEN 'Высокий' THEN 'High'
    WHEN 'Средний' THEN 'Medium'
    WHEN 'Низкий' THEN 'Low'
    ELSE priority
END
WHERE priority IN ('Критический', 'Высокий', 'Средний', 'Низкий');
