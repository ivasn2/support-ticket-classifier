package com.example.ticket_classifier.service;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.nio.charset.StandardCharsets;

@Service
public class MlPredictionClient {

    private static final Logger log = LoggerFactory.getLogger(MlPredictionClient.class);

    private final RestClient restClient;
    private final String baseUrl;

    public MlPredictionClient(@Value("${ml.service.url}") String baseUrl) {
        this.baseUrl = baseUrl;
        this.restClient = RestClient.builder()
                .baseUrl(baseUrl)
                .defaultHeaders(headers -> {
                    headers.setContentType(new MediaType(
                            MediaType.APPLICATION_JSON, StandardCharsets.UTF_8));
                    headers.setAccept(java.util.List.of(MediaType.APPLICATION_JSON));
                })
                .build();
    }

    public Prediction predict(String text) {
        if (text == null || text.isBlank()) {
            log.warn("ML prediction skipped: ticket description is empty");
            return null;
        }

        try {
            // Send an explicit JSON string so the request body does not depend
            // on automatic Map-to-JSON message conversion.
            String requestJson = "{\"text\":\"" + escapeJson(text) + "\"}";

            Prediction prediction = restClient.post()
                    .uri("/predict")
                    .contentType(MediaType.APPLICATION_JSON)
                    .body(requestJson)
                    .retrieve()
                    .body(Prediction.class);

            if (prediction == null
                    || prediction.category() == null
                    || prediction.sentiment() == null
                    || prediction.priority() == null) {
                log.error("ML service at {} returned an incomplete prediction: {}", baseUrl, prediction);
                return null;
            }

            log.info("ML prediction received: category={}, sentiment={}, priority={}",
                    prediction.category(), prediction.sentiment(), prediction.priority());
            return prediction;
        } catch (RestClientException exception) {
            log.error("ML request to {} failed ({}): {}",
                    baseUrl, exception.getClass().getSimpleName(), exception.getMessage(), exception);
            return null;
        }
    }

    private static String escapeJson(String value) {
        StringBuilder escaped = new StringBuilder(value.length() + 16);
        for (int i = 0; i < value.length(); i++) {
            char ch = value.charAt(i);
            switch (ch) {
                case '"' -> escaped.append("\\\"");
                case '\\' -> escaped.append("\\\\");
                case '\b' -> escaped.append("\\b");
                case '\f' -> escaped.append("\\f");
                case '\n' -> escaped.append("\\n");
                case '\r' -> escaped.append("\\r");
                case '\t' -> escaped.append("\\t");
                default -> {
                    if (ch < 0x20) {
                        escaped.append(String.format("\\u%04x", (int) ch));
                    } else {
                        escaped.append(ch);
                    }
                }
            }
        }
        return escaped.toString();
    }

    public record Prediction(String category, String sentiment, String priority) {
    }
}
