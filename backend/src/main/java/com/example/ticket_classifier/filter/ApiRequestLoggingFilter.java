package com.example.ticket_classifier.filter;

import jakarta.servlet.FilterChain;
import jakarta.servlet.ServletException;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpServletResponse;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Component;
import org.springframework.web.filter.OncePerRequestFilter;

import java.io.IOException;

/** Логирует метод, путь, HTTP-статус и длительность без записи тела запроса. */
@Component
public class ApiRequestLoggingFilter extends OncePerRequestFilter {

    private static final Logger log = LoggerFactory.getLogger(ApiRequestLoggingFilter.class);

    @Override
    protected void doFilterInternal(
            HttpServletRequest request,
            HttpServletResponse response,
            FilterChain filterChain
    ) throws ServletException, IOException {
        long startedAt = System.nanoTime();
        int status = HttpServletResponse.SC_OK;

        try {
            filterChain.doFilter(request, response);
            status = response.getStatus();
        } catch (IOException | ServletException | RuntimeException exception) {
            status = HttpServletResponse.SC_INTERNAL_SERVER_ERROR;
            throw exception;
        } finally {
            long durationMs = (System.nanoTime() - startedAt) / 1_000_000;
            String method = request.getMethod();
            String path = request.getRequestURI();

            if (status >= 500) {
                log.error("{} {} -> {} ({} ms)", method, path, status, durationMs);
            } else if (status >= 400) {
                log.warn("{} {} -> {} ({} ms)", method, path, status, durationMs);
            } else {
                log.info("{} {} -> {} ({} ms)", method, path, status, durationMs);
            }
        }
    }
}
