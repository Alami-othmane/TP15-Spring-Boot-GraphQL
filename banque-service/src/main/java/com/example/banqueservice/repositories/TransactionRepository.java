package com.example.banqueservice.repositories;

import com.example.banqueservice.entities.Transaction;
import com.example.banqueservice.enums.TypeTransaction;
import org.springframework.data.jpa.repository.*;
import org.springframework.data.repository.query.Param;
import java.util.List;

public interface TransactionRepository extends JpaRepository<Transaction, Long> {
    List<Transaction> findByCompteIdOrderByIdAsc(Long compteId);
    boolean existsByCompteId(Long compteId);
    @Query("select coalesce(sum(t.montant), 0) from Transaction t where t.type = :type")
    double sumByType(@Param("type") TypeTransaction type);
}
