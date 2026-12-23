package com.example.ticket_classifier.service;

import com.example.ticket_classifier.dto.CreateTicketRequest;
import com.example.ticket_classifier.entity.Category;
import com.example.ticket_classifier.entity.Ticket;
import com.example.ticket_classifier.entity.TicketStatus;
import com.example.ticket_classifier.repository.CategoryRepository;
import com.example.ticket_classifier.repository.TicketRepository;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Service;
import org.springframework.web.server.ResponseStatusException;

import java.time.LocalDateTime;
import java.util.List;

@Service
public class TicketService {

    private final TicketRepository ticketRepository;
    private final CategoryRepository categoryRepository;
    private final MlPredictionClient mlPredictionClient;

    public TicketService(
            TicketRepository ticketRepository,
            CategoryRepository categoryRepository,
            MlPredictionClient mlPredictionClient
    ) {
        this.ticketRepository = ticketRepository;
        this.categoryRepository = categoryRepository;
        this.mlPredictionClient = mlPredictionClient;
    }

    public Ticket create(CreateTicketRequest request) {
        Ticket ticket = new Ticket();
        ticket.setTitle(request.getTitle());
        ticket.setDescription(request.getDescription());
        ticket.setCriticality(request.getCriticality());

        classify(ticket);

        return ticketRepository.save(ticket);
    }

    /** Повторная классификация обращения, созданного при недоступном ML-сервисе. */
    public Ticket reclassify(Long id) {
        Ticket ticket = getById(id);
        if (!classify(ticket)) {
            throw new ResponseStatusException(HttpStatus.SERVICE_UNAVAILABLE, "ML service is unavailable");
        }
        return ticketRepository.save(ticket);
    }

    private boolean classify(Ticket ticket) {
        MlPredictionClient.Prediction prediction =
                mlPredictionClient.predict(ticket.getTitle() + ". " + ticket.getDescription());
        if (prediction == null) {
            return false;
        }

        ticket.setSentiment(prediction.sentiment());
        ticket.setPriority(prediction.priority());
        Category category = categoryRepository.findByName(prediction.category())
                .orElseGet(() -> {
                    Category newCategory = new Category();
                    newCategory.setName(prediction.category());
                    return categoryRepository.save(newCategory);
                });
        ticket.setCategory(category);
        return true;
    }

    public List<Ticket> getAll(TicketStatus status, String category, String sentiment) {
        return ticketRepository.findByFilters(status, category, sentiment);
    }

    public Ticket getById(Long id) {
        return ticketRepository.findById(id)
                .orElseThrow(() -> new ResponseStatusException(HttpStatus.NOT_FOUND, "Ticket not found"));
    }

    public Ticket updateStatus(Long id, TicketStatus status) {
        Ticket ticket = getById(id);
        ticket.setStatus(status);
        if (status == TicketStatus.RESOLVED) {
            ticket.setAnsweredAt(LocalDateTime.now());
        }
        return ticketRepository.save(ticket);
    }
}
