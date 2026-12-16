package com.example.ticket_classifier.controller;

import com.example.ticket_classifier.entity.Ticket;
import com.example.ticket_classifier.entity.TicketStatus;
import com.example.ticket_classifier.service.TicketService;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.http.MediaType;
import org.springframework.test.web.servlet.MockMvc;
import org.springframework.test.web.servlet.setup.MockMvcBuilders;

import java.util.List;

import static org.mockito.Mockito.*;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.*;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.*;

@ExtendWith(MockitoExtension.class)
class TicketControllerTest {

    @Mock
    private TicketService ticketService;

    private MockMvc mockMvc;

    @BeforeEach
    void setUp() {
        mockMvc = MockMvcBuilders.standaloneSetup(new TicketController(ticketService)).build();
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
}
