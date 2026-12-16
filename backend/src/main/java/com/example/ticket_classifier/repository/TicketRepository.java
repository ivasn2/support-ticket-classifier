package com.example.ticket_classifier.repository;

import com.example.ticket_classifier.entity.Ticket;
import com.example.ticket_classifier.entity.TicketStatus;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;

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
}
