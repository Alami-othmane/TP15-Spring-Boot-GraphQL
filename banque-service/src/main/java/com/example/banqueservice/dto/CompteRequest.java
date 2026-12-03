package com.example.banqueservice.dto;
import com.example.banqueservice.enums.TypeCompte;
public record CompteRequest(Double solde, String dateCreation, TypeCompte type) {}
