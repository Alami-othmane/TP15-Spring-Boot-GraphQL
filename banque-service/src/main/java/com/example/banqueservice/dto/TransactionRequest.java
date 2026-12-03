package com.example.banqueservice.dto;
import com.example.banqueservice.enums.TypeTransaction;
public record TransactionRequest(Long compteId, Double montant, String date, TypeTransaction type) {}
