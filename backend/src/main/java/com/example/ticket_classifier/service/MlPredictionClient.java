package com.example.ticket_classifier.service;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.nio.charset.StandardCharsets;
import java.util.Map;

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
            Prediction prediction = restClient.post()
                    .uri("/predict")
                    .body(Map.of("text", text))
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
            // Keep ticket creation available, but log the exact cause for diagnosis.
            log.error("ML request to {} failed ({}): {}. "
                            + "Check that FastAPI is running at http://127.0.0.1:8000 "
                            + "and that /predict is available.",
                    baseUrl, exception.getClass().getSimpleName(), exception.getMessage(), exception);
            return null;
        }
    }

    public record Prediction(String category, String sentiment, String priority) {
    }
}
