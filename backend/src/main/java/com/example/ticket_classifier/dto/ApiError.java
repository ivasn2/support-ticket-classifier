package com.example.ticket_classifier.dto;

import java.time.Instant;
import java.util.Map;

/** Единый формат ответа API для всех ошибок. */
public record ApiError(
        Instant timestamp,
        int status,
        String error,
        String message,
        String path,
        Map<String, String> validationErrors
) {
    public ApiError {
        validationErrors = validationErrors == null ? Map.of() : Map.copyOf(validationErrors);
    }
}
