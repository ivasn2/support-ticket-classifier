package com.example.ticket_classifier.repository;

import com.example.ticket_classifier.entity.Ticket;
import com.example.ticket_classifier.entity.TicketStatus;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;

import java.util.List;

public interface TicketRepository extends JpaRepository<Ticket, Long> {

    @Query("""
            SELECT t FROM Ticket t
            ORDER BY
                CASE t.priority
                    WHEN 'Критический' THEN 4
                    WHEN 'Высокий' THEN 3
                    WHEN 'Средний' THEN 2
                    WHEN 'Низкий' THEN 1
                    ELSE 0
                END DESC,
                t.createdAt DESC
            """)
    List<Ticket> findAllOrderByPriority();

    @Query("""
            SELECT t FROM Ticket t
            WHERE t.status = :status
            ORDER BY
                CASE t.priority
                    WHEN 'Критический' THEN 4
                    WHEN 'Высокий' THEN 3
                    WHEN 'Средний' THEN 2
                    WHEN 'Низкий' THEN 1
                    ELSE 0
                END DESC,
                t.createdAt DESC
            """)
    List<Ticket> findByStatusOrderByPriority(TicketStatus status);

    @Query("""
            SELECT t FROM Ticket t
            LEFT JOIN t.category c
            WHERE (:status IS NULL OR t.status = :status)
              AND (:category IS NULL OR c.name = :category)
              AND (:sentiment IS NULL OR t.sentiment = :sentiment)
            ORDER BY
                CASE t.priority
                    WHEN 'Критический' THEN 4
                    WHEN 'Высокий' THEN 3
                    WHEN 'Средний' THEN 2
                    WHEN 'Низкий' THEN 1
                    ELSE 0
                END DESC,
                t.createdAt DESC
            """)
    List<Ticket> findByFilters(
            @Param("status") TicketStatus status,
            @Param("category") String category,
            @Param("sentiment") String sentiment
    );
}
