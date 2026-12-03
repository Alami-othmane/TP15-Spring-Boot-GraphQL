package com.example.banqueservice.repositories;

import com.example.banqueservice.entities.Compte;
import com.example.banqueservice.enums.TypeCompte;
import jakarta.persistence.LockModeType;
import org.springframework.data.jpa.repository.*;
import org.springframework.data.repository.query.Param;
import java.util.*;

public interface CompteRepository extends JpaRepository<Compte, Long> {
    @Query("select coalesce(sum(c.solde), 0) from Compte c")
    double sumSoldes();
    List<Compte> findByType(TypeCompte type);

    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select c from Compte c where c.id = :id")
    Optional<Compte> findByIdForUpdate(@Param("id") Long id);
}
