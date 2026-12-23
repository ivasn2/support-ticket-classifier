package com.example.ticket_classifier.controller;

import com.example.ticket_classifier.entity.Ticket;
import com.example.ticket_classifier.entity.TicketStatus;
import com.example.ticket_classifier.exception.GlobalExceptionHandler;
import com.example.ticket_classifier.service.TicketService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;
import org.springframework.validation.beanvalidation.LocalValidatorFactoryBean;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;

import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@ExtendWith(MockitoExtension.class)
class TicketControllerTest {

    @Mock
    private TicketService ticketService;

    private MockMvc mockMvc;
    private LocalValidatorFactoryBean validator;

    @BeforeEach
    void setUp() throws Exception {
        validator = new LocalValidatorFactoryBean();
        validator.afterPropertiesSet();

        mockMvc = MockMvcBuilders.standaloneSetup(new TicketController(ticketService))
                .setControllerAdvice(new GlobalExceptionHandler())
                .setValidator(validator)
                .build();
    }

    @Test
    void create_shouldReturnCreatedAndDelegateRequest() throws Exception {
        Ticket ticket = new Ticket();
        ticket.setId(1L);
        ticket.setTitle("Login problem");
        ticket.setDescription("Cannot log in");
        when(ticketService.create(any())).thenReturn(ticket);

        mockMvc.perform(post("/tickets")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "title": "Login problem",
                                  "description": "Cannot log in"
                                }
                                """))
                .andExpect(status().isCreated())
                .andExpect(jsonPath("$.id").value(1))
                .andExpect(jsonPath("$.title").value("Login problem"));

        verify(ticketService).create(argThat(request ->
                "Login problem".equals(request.getTitle())
                        && "Cannot log in".equals(request.getDescription())
        ));
    }

    @Test
    void getAll_shouldReturnTicketsAndPassFilters() throws Exception {
        Ticket ticket = new Ticket();
        ticket.setId(2L);
        ticket.setTitle("Application error");
        when(ticketService.getAll(TicketStatus.NEW, "bug", "negative"))
                .thenReturn(List.of(ticket));

        mockMvc.perform(get("/tickets")
                        .param("status", "NEW")
                        .param("category", "bug")
                        .param("sentiment", "negative"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$[0].id").value(2))
                .andExpect(jsonPath("$[0].title").value("Application error"));

        verify(ticketService).getAll(TicketStatus.NEW, "bug", "negative");
    }

    @Test
    void getById_shouldReturnTicket() throws Exception {
        Ticket ticket = new Ticket();
        ticket.setId(7L);
        ticket.setTitle("Payment issue");
        when(ticketService.getById(7L)).thenReturn(ticket);

        mockMvc.perform(get("/tickets/7"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.id").value(7))
                .andExpect(jsonPath("$.title").value("Payment issue"));

        verify(ticketService).getById(7L);
    }

    @Test
    void updateStatus_shouldPassRequestedStatusToService() throws Exception {
        Ticket ticket = new Ticket();
        ticket.setId(5L);
        ticket.setStatus(TicketStatus.IN_WORK);
        when(ticketService.updateStatus(5L, TicketStatus.IN_WORK)).thenReturn(ticket);

        mockMvc.perform(patch("/tickets/5/status")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {"status":"IN_WORK"}
                                """))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.id").value(5))
                .andExpect(jsonPath("$.status").value("IN_WORK"));

        verify(ticketService).updateStatus(5L, TicketStatus.IN_WORK);
    }
    @Test
    void create_shouldReturnUnifiedValidationErrorWhenFieldsAreBlank() throws Exception {
        mockMvc.perform(post("/tickets")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("""
                                {
                                  "title": "   ",
                                  "description": ""
                                }
                                """))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.status").value(400))
                .andExpect(jsonPath("$.error").value("Bad Request"))
                .andExpect(jsonPath("$.message").value("Request validation failed"))
                .andExpect(jsonPath("$.path").value("/tickets"))
                .andExpect(jsonPath("$.validationErrors.title").exists())
                .andExpect(jsonPath("$.validationErrors.description").exists());

        verifyNoInteractions(ticketService);
    }

    @Test
    void updateStatus_shouldReturnUnifiedValidationErrorWhenStatusIsMissing() throws Exception {
        mockMvc.perform(patch("/tickets/5/status")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{}"))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.status").value(400))
                .andExpect(jsonPath("$.validationErrors.status").exists());

        verifyNoInteractions(ticketService);
    }

    @Test
    void getById_shouldReturnUnifiedNotFoundError() throws Exception {
        when(ticketService.getById(999L)).thenThrow(
                new ResponseStatusException(HttpStatus.NOT_FOUND, "Ticket not found")
        );

        mockMvc.perform(get("/tickets/999"))
                .andExpect(status().isNotFound())
                .andExpect(jsonPath("$.status").value(404))
                .andExpect(jsonPath("$.error").value("Not Found"))
                .andExpect(jsonPath("$.message").value("Ticket not found"))
                .andExpect(jsonPath("$.path").value("/tickets/999"));
    }

    @Test
    void create_shouldRejectTitleLongerThan255Characters() throws Exception {
        String tooLongTitle = "T".repeat(256);
        String requestBody = "{\"title\":\"" + tooLongTitle
                + "\",\"description\":\"Valid description\"}";

        mockMvc.perform(post("/tickets")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content(requestBody))
                .andExpect(status().isBadRequest())
                .andExpect(jsonPath("$.validationErrors.title").exists());

        verifyNoInteractions(ticketService);
    }

    @Test
    void getById_shouldHideUnexpectedExceptionDetails() throws Exception {
        when(ticketService.getById(7L)).thenThrow(new IllegalStateException("database password leaked"));

        mockMvc.perform(get("/tickets/7"))
                .andExpect(status().isInternalServerError())
                .andExpect(jsonPath("$.status").value(500))
                .andExpect(jsonPath("$.message").value("Internal server error"))
                .andExpect(jsonPath("$.message").value(org.hamcrest.Matchers.not("database password leaked")));
    }


    @Test
    void getAll_shouldRejectUnknownCategory() throws Exception {
        mockMvc.perform(get("/tickets").param("category", "other"))
                .andExpect(status().isBadRequest());
        verifyNoInteractions(ticketService);
    }

    @Test
    void updateStatus_shouldRejectReturnToNew() throws Exception {
        mockMvc.perform(patch("/tickets/5/status")
                        .contentType(MediaType.APPLICATION_JSON)
                        .content("{\"status\":\"NEW\"}"))
                .andExpect(status().isBadRequest());
        verifyNoInteractions(ticketService);
    }
}
