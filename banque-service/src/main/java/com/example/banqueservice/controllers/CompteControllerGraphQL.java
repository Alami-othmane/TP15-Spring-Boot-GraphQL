package com.example.banqueservice.controllers;

import com.example.banqueservice.dto.*;
import com.example.banqueservice.entities.*;
import com.example.banqueservice.enums.TypeCompte;
import com.example.banqueservice.services.*;
import lombok.AllArgsConstructor;
import org.springframework.graphql.data.method.annotation.*;
import org.springframework.stereotype.Controller;
import java.util.List;

@Controller @AllArgsConstructor
public class CompteControllerGraphQL {
    private final BanqueService service;
    @QueryMapping public List<Compte> allComptes() { return service.allComptes(); }
    @QueryMapping public Compte compteById(@Argument Long id) { return service.compteById(id); }
    @QueryMapping public SoldeStats totalSolde() { return service.totalSolde(); }
    @MutationMapping public Compte saveCompte(@Argument CompteRequest compte) { return service.saveCompte(compte); }
    @QueryMapping public List<Compte> findCompteByType(@Argument TypeCompte type) { return service.findCompteByType(type); }
    @QueryMapping public List<Transaction> compteTransactions(@Argument Long id) { return service.compteTransactions(id); }
    @QueryMapping public List<Transaction> allTransactions() { return service.allTransactions(); }
    @QueryMapping public TransactionStats transactionStats() { return service.transactionStats(); }
    @MutationMapping public Transaction addTransaction(@Argument TransactionRequest transaction,
                                                       @Argument TransactionRequest transactionRequest) {
        return service.addTransaction(transaction, transactionRequest);
    }
    @MutationMapping public boolean deleteCompte(@Argument Long id) { return service.deleteCompte(id); }
    @SchemaMapping(typeName = "Compte", field = "dateCreation")
    public String dateCreation(Compte compte) { return Dates.format(compte.getDateCreation()); }
    @SchemaMapping(typeName = "Transaction", field = "date")
    public String date(Transaction transaction) { return Dates.format(transaction.getDate()); }
}
