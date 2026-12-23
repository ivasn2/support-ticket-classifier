package com.example.ticket_classifier.service;

import com.example.ticket_classifier.dto.CreateTicketRequest;
import com.example.ticket_classifier.dto.CriticalityStatus;
import com.example.ticket_classifier.entity.Category;
import com.example.ticket_classifier.entity.Ticket;
import com.example.ticket_classifier.entity.TicketStatus;
import com.example.ticket_classifier.repository.CategoryRepository;
import com.example.ticket_classifier.repository.TicketRepository;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.mockito.ArgumentCaptor;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.springframework.web.server.ResponseStatusException;

import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.ArgumentMatchers.*;
import static org.mockito.Mockito.*;

@ExtendWith(MockitoExtension.class)
class TicketServiceTest {

    @Mock private TicketRepository ticketRepository;
    @Mock private CategoryRepository categoryRepository;
    @Mock private MlPredictionClient mlPredictionClient;

    @InjectMocks private TicketService ticketService;

    private CreateTicketRequest request;

    @BeforeEach
    void setUp() {
        request = new CreateTicketRequest();
        request.setTitle("Application crashes");
        request.setDescription("The application crashes on startup");
        request.setCriticality(CriticalityStatus.HIGH);
    }

    @Test
    void create_shouldSaveTicketWithMlPredictionAndExistingCategory() {
        Category category = new Category();
        category.setName("bug");
        when(mlPredictionClient.predict("Application crashes. The application crashes on startup"))
                .thenReturn(new MlPredictionClient.Prediction("bug", "negative", "Critical"));
        when(categoryRepository.findByName("bug")).thenReturn(Optional.of(category));
        when(ticketRepository.save(any(Ticket.class))).thenAnswer(invocation -> invocation.getArgument(0));

        Ticket result = ticketService.create(request);

        assertEquals("Application crashes", result.getTitle());
        assertEquals("The application crashes on startup", result.getDescription());
        assertEquals("negative", result.getSentiment());
        assertEquals("Critical", result.getPriority());
        assertSame(category, result.getCategory());
        verify(ticketRepository).save(result);
    }

    @Test
    void create_shouldCreateCategoryWhenItDoesNotExist() {
        Category newCategory = new Category();
        newCategory.setName("feature");

        when(mlPredictionClient.predict(anyString()))
                .thenReturn(new MlPredictionClient.Prediction("feature", "positive", "Low"));
        when(categoryRepository.findByName("feature")).thenReturn(Optional.empty());
        when(categoryRepository.save(any(Category.class))).thenReturn(newCategory);
        when(ticketRepository.save(any(Ticket.class))).thenAnswer(invocation -> invocation.getArgument(0));

        Ticket result = ticketService.create(request);

        verify(categoryRepository).save(argThat(category -> "feature".equals(category.getName())));
        assertSame(newCategory, result.getCategory());
        assertEquals("positive", result.getSentiment());
        assertEquals("Low", result.getPriority());
    }

    @Test
    void create_shouldSaveTicketWithoutPredictionWhenMlIsUnavailable() {
        when(mlPredictionClient.predict(anyString())).thenReturn(null);
        when(ticketRepository.save(any(Ticket.class))).thenAnswer(invocation -> invocation.getArgument(0));

        Ticket result = ticketService.create(request);

        assertEquals("Application crashes", result.getTitle());
        assertNull(result.getCategory());
        assertNull(result.getSentiment());
        assertNull(result.getPriority());
        verify(ticketRepository).save(result);
    }

    @Test
    void getAll_shouldDelegateFiltersToRepository() {
        List<Ticket> expected = List.of(new Ticket());
        when(ticketRepository.findByFilters(TicketStatus.NEW, "bug", "negative")).thenReturn(expected);

        List<Ticket> result = ticketService.getAll(TicketStatus.NEW, "bug", "negative");

        assertSame(expected, result);
        verify(ticketRepository).findByFilters(TicketStatus.NEW, "bug", "negative");
    }

    @Test
    void getById_shouldThrowNotFoundWhenTicketDoesNotExist() {
        when(ticketRepository.findById(99L)).thenReturn(Optional.empty());

        ResponseStatusException exception = assertThrows(
                ResponseStatusException.class,
                () -> ticketService.getById(99L)
        );

        assertEquals(404, exception.getStatusCode().value());
    }

    @Test
    void updateStatus_shouldSetResolvedStatusAndAnsweredAt() {
        Ticket ticket = new Ticket();
        when(ticketRepository.findById(1L)).thenReturn(Optional.of(ticket));
        when(ticketRepository.save(any(Ticket.class))).thenAnswer(invocation -> invocation.getArgument(0));

        Ticket result = ticketService.updateStatus(1L, TicketStatus.RESOLVED);

        assertEquals(TicketStatus.RESOLVED, result.getStatus());
        assertNotNull(result.getAnsweredAt());
        verify(ticketRepository).save(ticket);
    }

    @Test
    void reclassify_shouldReturn503WhenMlIsUnavailable() {
        Ticket ticket = new Ticket();
        when(ticketRepository.findById(1L)).thenReturn(Optional.of(ticket));

        ResponseStatusException exception = assertThrows(
                ResponseStatusException.class, () -> ticketService.reclassify(1L));

        assertEquals(503, exception.getStatusCode().value());
        verify(ticketRepository, never()).save(any());
    }
}
