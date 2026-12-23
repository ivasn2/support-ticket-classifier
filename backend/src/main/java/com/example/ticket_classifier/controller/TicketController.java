package com.example.ticket_classifier.controller;

import com.example.ticket_classifier.dto.CreateTicketRequest;
import com.example.ticket_classifier.dto.UpdateTicketStatusRequest;
import com.example.ticket_classifier.entity.Ticket;
import com.example.ticket_classifier.entity.TicketStatus;
import com.example.ticket_classifier.service.TicketService;
import jakarta.validation.Valid;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.*;

import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Set;

@RestController
@RequestMapping("/tickets")
public class TicketController {

    private static final Set<String> CATEGORIES = Set.of("bug", "feature", "documentation");
    private static final Set<String> SENTIMENTS = Set.of("negative", "neutral", "positive");

    private final TicketService ticketService;

    public TicketController(TicketService ticketService) {
        this.ticketService = ticketService;
    }

    @PostMapping
    @ResponseStatus(HttpStatus.CREATED)
    public Ticket create(@Valid @RequestBody CreateTicketRequest request) {
        return ticketService.create(request);
    }

    @GetMapping
    public List<Ticket> getAll(
            @RequestParam(required = false) TicketStatus status,
            @RequestParam(required = false) String category,
            @RequestParam(required = false) String sentiment
    ) {
        if (category != null && !CATEGORIES.contains(category)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid value for parameter 'category'");
        }
        if (sentiment != null && !SENTIMENTS.contains(sentiment)) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Invalid value for parameter 'sentiment'");
        }
        return ticketService.getAll(status, category, sentiment);
    }

    @GetMapping("/{id}")
    public Ticket getById(@PathVariable Long id) {
        return ticketService.getById(id);
    }

    @PatchMapping("/{id}/status")
    public Ticket updateStatus(@PathVariable Long id, @Valid @RequestBody UpdateTicketStatusRequest request) {
        if (request.getStatus() == TicketStatus.NEW) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Status can only be IN_WORK or RESOLVED");
        }
        return ticketService.updateStatus(id, request.getStatus());
    }

    @PostMapping("/{id}/classify")
    public Ticket classify(@PathVariable Long id) {
        return ticketService.reclassify(id);
    }
}
