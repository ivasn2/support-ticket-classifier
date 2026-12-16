package com.example.ticket_classifier.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.util.Map;

@Service
public class MlPredictionClient {

    private final RestClient restClient;

    public MlPredictionClient(@Value("${ml.service.url:http://localhost:8000}") String baseUrl) {
        this.restClient = RestClient.builder().baseUrl(baseUrl).build();
    }

    public Prediction predict(String text) {
        try {
            return restClient.post()
                    .uri("/predict")
                    .body(Map.of("text", text))
                    .retrieve()
                    .body(Prediction.class);
        } catch (RestClientException ex) {
            return null;
        }
    }

    public record Prediction(String category, String sentiment, String priority) {
    }
}
