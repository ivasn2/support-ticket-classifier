package com.example.ticket_classifier.dto;

import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;

public class CreateTicketRequest {

    @NotBlank(message = "Title must not be blank")
    @Size(max = 255, message = "Title must contain at most 255 characters")
    private String title;

    @NotBlank(message = "Description must not be blank")
    @Size(max = 10_000, message = "Description must contain at most 10000 characters")
    private String description;

    private CriticalityStatus criticality;

    public String getTitle() {
        return title;
    }

    public String getDescription() {
        return description;
    }

    public CriticalityStatus getCriticality() {
        return criticality;
    }

    public void setCriticality(CriticalityStatus criticality) {
        this.criticality = criticality;
    }

    public void setTitle(String title) {
        this.title = title;
    }

    public void setDescription(String description) {
        this.description = description;
    }
}
