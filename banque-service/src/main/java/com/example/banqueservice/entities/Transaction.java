package com.example.banqueservice.entities;

import com.example.banqueservice.enums.TypeTransaction;
import jakarta.persistence.*;
import lombok.*;
import java.util.Date;

@Entity
@Table(name = "transactions")
@Data @NoArgsConstructor @AllArgsConstructor
public class Transaction {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column(nullable = false)
    private double montant;
    @Temporal(TemporalType.DATE) @Column(name = "date_operation", nullable = false)
    private Date date;
    @Enumerated(EnumType.STRING) @Column(nullable = false)
    private TypeTransaction type;
    @ManyToOne(optional = false) @JoinColumn(name = "compte_id", nullable = false)
    private Compte compte;
}
