package com.example.banqueservice;

import com.example.banqueservice.entities.Compte;
import com.example.banqueservice.enums.TypeCompte;
import com.example.banqueservice.repositories.CompteRepository;
import org.springframework.boot.CommandLineRunner;
import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.autoconfigure.condition.ConditionalOnProperty;
import org.springframework.context.annotation.Bean;
import org.springframework.web.servlet.config.annotation.CorsRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;
import java.sql.Date;
import java.util.List;

@SpringBootApplication
public class BanqueServiceApplication {
    public static void main(String[] args) { SpringApplication.run(BanqueServiceApplication.class, args); }

    @Bean
    @ConditionalOnProperty(name = "app.demo.enabled", havingValue = "true", matchIfMissing = true)
    CommandLineRunner demonstration(CompteRepository repository) {
        return args -> {
            if (repository.count() == 0) {
                repository.saveAll(List.of(
                    new Compte(null, 2000, Date.valueOf("2024-11-01"), TypeCompte.COURANT),
                    new Compte(null, 5000, Date.valueOf("2024-11-02"), TypeCompte.EPARGNE),
                    new Compte(null, 1000, Date.valueOf("2024-11-03"), TypeCompte.COURANT)));
            }
        };
    }

    @Bean
    WebMvcConfigurer corsConfigurer() {
        return new WebMvcConfigurer() {
            @Override public void addCorsMappings(CorsRegistry registry) {
                registry.addMapping("/graphql").allowedOrigins("http://localhost:3000", "http://127.0.0.1:3000")
                    .allowedMethods("POST", "OPTIONS").allowedHeaders("Content-Type");
            }
        };
    }
}
