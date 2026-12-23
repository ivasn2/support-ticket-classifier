package com.example.ticket_classifier.entity;

import com.example.ticket_classifier.dto.CriticalityStatus;
import jakarta.persistence.*;

import java.time.LocalDateTime;

@Entity
@Table(name = "tickets")
public class Ticket {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @Column(nullable = false)
    private String title;

    @Column(nullable = false)
    private String description;

    @ManyToOne
    @JoinColumn(name = "category_id")
    private Category category;

    private String sentiment;
    private String priority;

    @Enumerated(EnumType.STRING)
    private CriticalityStatus criticality;

    private LocalDateTime createdAt = LocalDateTime.now();
    private LocalDateTime answeredAt;

    @Enumerated(EnumType.STRING)
    private TicketStatus status = TicketStatus.NEW;

    public Long getId() { return id; }
    public String getTitle() { return title; }
    public String getDescription() { return description; }
    public Category getCategory() { return category; }
    public String getSentiment() { return sentiment; }
    public String getPriority() { return priority; }
    public LocalDateTime getCreatedAt() { return createdAt; }
    public LocalDateTime getAnsweredAt() { return answeredAt; }
    public TicketStatus getStatus() { return status; }

    /** false, если автоматическая классификация не выполнена (ML был недоступен). */
    @Transient
    public boolean isClassified() { return category != null; }

    public void setId(Long id) { this.id = id; }
    public void setTitle(String title) { this.title = title; }
    public void setDescription(String description) { this.description = description; }
    public void setCategory(Category category) { this.category = category; }
    public void setSentiment(String sentiment) { this.sentiment = sentiment; }
    public void setPriority(String priority) { this.priority = priority; }
    public void setCreatedAt(LocalDateTime createdAt) { this.createdAt = createdAt; }
    public void setAnsweredAt(LocalDateTime answeredAt) { this.answeredAt = answeredAt; }
    public void setStatus(TicketStatus status) { this.status = status; }
    public CriticalityStatus getCriticality() { return criticality; }
    public void setCriticality(CriticalityStatus criticality) { this.criticality = criticality; }
}
