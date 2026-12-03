package com.example.banqueservice.services;

import com.example.banqueservice.dto.*;
import com.example.banqueservice.entities.*;
import com.example.banqueservice.enums.*;
import com.example.banqueservice.exceptions.*;
import com.example.banqueservice.repositories.*;
import lombok.AllArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import java.math.BigDecimal;
import java.util.List;

@Service @AllArgsConstructor
@Transactional(readOnly = true)
public class BanqueService {
    private final CompteRepository comptes;
    private final TransactionRepository transactions;

    public List<Compte> allComptes() { return comptes.findAll(); }
    public Compte compteById(Long id) {
        requireId(id);
        return comptes.findById(id).orElseThrow(() -> new CompteNotFoundException(id));
    }
    private void requireId(Long id) {
        if (id == null) throw new BusinessException("L'identifiant du compte est obligatoire.");
    }
    @Transactional
    public Compte saveCompte(CompteRequest request) {
        if (request == null) throw new BusinessException("L'argument compte est obligatoire.");
        if (request.solde() == null || !Double.isFinite(request.solde()) || request.solde() < 0)
            throw new BusinessException("Solde initial invalide : fournir un nombre positif ou nul.");
        if (request.type() == null) throw new BusinessException("Le type de compte est obligatoire.");
        return comptes.save(new Compte(null, request.solde(), Dates.parse(request.dateCreation()), request.type()));
    }
    public SoldeStats totalSolde() {
        int count = Math.toIntExact(comptes.count());
        double sum = comptes.sumSoldes();
        return new SoldeStats(count, sum, count == 0 ? 0 : sum / count);
    }
    public List<Compte> findCompteByType(TypeCompte type) { return comptes.findByType(type); }
    public List<Transaction> compteTransactions(Long id) {
        compteById(id);
        return transactions.findByCompteIdOrderByIdAsc(id);
    }
    public List<Transaction> allTransactions() { return transactions.findAll(); }
    public TransactionStats transactionStats() {
        return new TransactionStats(Math.toIntExact(transactions.count()),
            transactions.sumByType(TypeTransaction.DEPOT), transactions.sumByType(TypeTransaction.RETRAIT));
    }
    @Transactional
    public Transaction addTransaction(TransactionRequest transaction, TransactionRequest transactionRequest) {
        if ((transaction == null) == (transactionRequest == null))
            throw new BusinessException("Fournir exactement un argument : transaction ou transactionRequest.");
        TransactionRequest request = transaction != null ? transaction : transactionRequest;
        requireId(request.compteId());
        if (request.montant() == null || !Double.isFinite(request.montant()) || request.montant() <= 0)
            throw new BusinessException("Montant de transaction invalide : le montant doit être strictement positif.");
        if (request.type() == null) throw new BusinessException("Le type de transaction est obligatoire.");
        java.util.Date date = Dates.parse(request.date());
        Compte compte = comptes.findByIdForUpdate(request.compteId())
            .orElseThrow(() -> new CompteNotFoundException(request.compteId()));
        BigDecimal balance = BigDecimal.valueOf(compte.getSolde());
        BigDecimal amount = BigDecimal.valueOf(request.montant());
        if (request.type() == TypeTransaction.RETRAIT && balance.compareTo(amount) < 0)
            throw new BusinessException("Solde insuffisant pour effectuer ce retrait.");
        double newBalance = (request.type() == TypeTransaction.DEPOT ? balance.add(amount) : balance.subtract(amount)).doubleValue();
        if (!Double.isFinite(newBalance)) throw new BusinessException("Le solde résultant dépasse la limite autorisée.");
        compte.setSolde(newBalance);
        comptes.save(compte);
        return transactions.save(new Transaction(null, request.montant(), date, request.type(), compte));
    }
    @Transactional
    public boolean deleteCompte(Long id) {
        requireId(id);
        Compte compte = comptes.findByIdForUpdate(id).orElseThrow(() -> new CompteNotFoundException(id));
        if (transactions.existsByCompteId(id))
            throw new BusinessException("Suppression refusée : ce compte possède un historique de transactions.");
        comptes.delete(compte);
        return true;
    }
}
