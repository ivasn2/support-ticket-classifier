package com.example.ticket_classifier.service;

import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.http.client.SimpleClientHttpRequestFactory;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;

import java.nio.charset.StandardCharsets;
import java.time.Duration;
import java.util.Map;
import java.util.Set;

@Service
public class MlPredictionClient {

    private static final Logger log = LoggerFactory.getLogger(MlPredictionClient.class);

    private static final Set<String> CATEGORIES = Set.of("bug", "feature", "documentation");
    private static final Set<String> SENTIMENTS = Set.of("negative", "neutral", "positive");
    private static final Set<String> PRIORITIES = Set.of("Critical", "High", "Medium", "Low");

    private final RestClient restClient;
    private final String baseUrl;

    public MlPredictionClient(
            @Value("${ml.service.url}") String baseUrl,
            @Value("${ml.service.connect-timeout-ms:1000}") long connectTimeoutMs,
            @Value("${ml.service.read-timeout-ms:5000}") long readTimeoutMs
    ) {
        this.baseUrl = baseUrl;
        SimpleClientHttpRequestFactory requestFactory = new SimpleClientHttpRequestFactory();
        requestFactory.setConnectTimeout(Duration.ofMillis(connectTimeoutMs));
        requestFactory.setReadTimeout(Duration.ofMillis(readTimeoutMs));
        this.restClient = RestClient.builder()
                .requestFactory(requestFactory)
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

            if (prediction == null || !isValid(prediction)) {
                log.error("ML service at {} returned an invalid prediction: {}", baseUrl, prediction);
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

    private static boolean isValid(Prediction p) {
        // Set.of не допускает contains(null), поэтому null проверяется отдельно.
        return p.category() != null && CATEGORIES.contains(p.category())
                && p.sentiment() != null && SENTIMENTS.contains(p.sentiment())
                && p.priority() != null && PRIORITIES.contains(p.priority());
    }

    public record Prediction(String category, String sentiment, String priority) {
    }
}
