package com.example.ticket_classifier;

import com.jayway.jsonpath.JsonPath;
import com.sun.net.httpserver.HttpServer;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.http.MediaType;
import org.springframework.test.context.DynamicPropertyRegistry;
import org.springframework.test.context.DynamicPropertySource;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.web.context.WebApplicationContext;

import java.io.IOException;
import java.net.InetSocketAddress;
import java.nio.charset.StandardCharsets;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

/** Полный сценарий: REST -> сервис -> HTTP-вызов ML (заглушка) -> PostgreSQL. */
@SpringBootTest
class TicketFlowIntegrationTest {

    private static final HttpServer ML_STUB = startStub();

    @Autowired
    private WebApplicationContext context;

    private MockMvc mockMvc;

    private static HttpServer startStub() {
        try {
            HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 0), 0);
            server.createContext("/predict", exchange -> {
                exchange.getRequestBody().readAllBytes();
                byte[] body = "{\"category\":\"bug\",\"sentiment\":\"negative\",\"priority\":\"Critical\"}"
                        .getBytes(StandardCharsets.UTF_8);
                exchange.getResponseHeaders().add("Content-Type", "application/json");
                exchange.sendResponseHeaders(200, body.length);
                exchange.getResponseBody().write(body);
                exchange.close();
            });
            server.start();
            return server;
        } catch (IOException exception) {
            throw new IllegalStateException(exception);
        }
    }

    @DynamicPropertySource
    static void mlProperties(DynamicPropertyRegistry registry) {
        registry.add("ml.service.url", () -> "http://127.0.0.1:" + ML_STUB.getAddress().getPort());
    }

    @AfterAll
    static void stopStub() {
        ML_STUB.stop(0);
    }

    @BeforeEach
    void setUp() {
        mockMvc = MockMvcBuilders.webAppContextSetup(context).build();
    }

    @Test
    void createdTicketIsClassifiedStoredAndCanBeUpdated() throws Exception {
        String created = mockMvc.perform(post("/tickets")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"title\":\"Crash\",\"description\":\"App crashes on start\"}"))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.priority").value("Critical"))
                .andReturn().getResponse().getContentAsString();
        Number id = JsonPath.read(created, "$.id");

        mockMvc.perform(get("/tickets/" + id))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.category.name").value("bug"))
                .andExpect(jsonPath("$.sentiment").value("negative"))
                .andExpect(jsonPath("$.classified").value(true));

        mockMvc.perform(get("/tickets").param("category", "bug").param("status", "NEW"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].priority").value("Critical"));

        mockMvc.perform(patch("/tickets/" + id + "/status")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"status\":\"RESOLVED\"}"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.answeredAt").exists());
    }
}
