package com.example.banqueservice.services;

import com.example.banqueservice.exceptions.BusinessException;
import java.time.*;
import java.time.format.*;
import java.util.Date;

public final class Dates {
    private Dates() {}
    public static Date parse(String value) {
        if (value == null) return java.sql.Date.valueOf(LocalDate.now());
        if (!value.matches("[0-9]{4}([/-])[0-9]{2}\\1[0-9]{2}"))
            throw new BusinessException("Date invalide : formats attendus yyyy-MM-dd ou yyyy/MM/dd.");
        try {
            return java.sql.Date.valueOf(LocalDate.parse(value.replace('/', '-'), DateTimeFormatter.ISO_LOCAL_DATE));
        } catch (DateTimeParseException ex) {
            throw new BusinessException("Date invalide : formats attendus yyyy-MM-dd ou yyyy/MM/dd.");
        }
    }
    public static String format(Date value) {
        if (value instanceof java.sql.Date sql) return sql.toLocalDate().toString();
        return value.toInstant().atZone(ZoneId.systemDefault()).toLocalDate().toString();
    }
}
