package com.example.banqueservice.entities;

import com.example.banqueservice.enums.TypeCompte;
import jakarta.persistence.*;
import lombok.*;
import java.util.Date;

@Entity
@Table(name = "comptes")
@Data @NoArgsConstructor @AllArgsConstructor
public class Compte {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column(nullable = false)
    private double solde;
    @Temporal(TemporalType.DATE) @Column(nullable = false)
    private Date dateCreation;
    @Enumerated(EnumType.STRING) @Column(nullable = false)
    private TypeCompte type;
}
