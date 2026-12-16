package com.example.ticket_classifier.service;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.util.Map;

@Service
public class MlPredictionClient {

    private static final Logger log = LoggerFactory.getLogger(MlPredictionClient.class);

    private final RestClient restClient;

    public MlPredictionClient(@Value("${ml.service.url}") String baseUrl) {
        this.restClient = RestClient.builder().baseUrl(baseUrl).build();
    }

    public Prediction predict(String text) {
        try {
            return restClient.post()
                    .uri("/predict")
                    .body(Map.of("text", text))
                    .retrieve()
                    .body(Prediction.class);
        } catch (RestClientException exception) {
            // Согласно требованиям, недоступность ML не должна мешать созданию тикета.
            log.warn("ML service is unavailable; ticket will be saved without ML prediction", exception);
            return null;
        }
    }

    public record Prediction(String category, String sentiment, String priority) {
    }
}
