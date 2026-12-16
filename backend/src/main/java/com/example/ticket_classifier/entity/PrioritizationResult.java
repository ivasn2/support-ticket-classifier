package com.example.ticket_classifier.entity;

import jakarta.persistence.*;

@Entity
@Table(name = "prioritization_results")
public class PrioritizationResult {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    @OneToOne
    @JoinColumn(name = "ticket_id", nullable = false)
    private Ticket ticket;

    private String sentiment;
    private String priority;
    private Double confidence;

    public PrioritizationResult() {
    }

    public Long getId() { return id; }
    public Ticket getTicket() { return ticket; }
    public String getSentiment() { return sentiment; }
    public String getPriority() { return priority; }
    public Double getConfidence() { return confidence; }

    public void setId(Long id) { this.id = id; }
    public void setTicket(Ticket ticket) { this.ticket = ticket; }
    public void setSentiment(String sentiment) { this.sentiment = sentiment; }
    public void setPriority(String priority) { this.priority = priority; }
    public void setConfidence(Double confidence) { this.confidence = confidence; }
}
