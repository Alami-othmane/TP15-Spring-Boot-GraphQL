package com.example.banqueservice.exceptions;

import graphql.GraphQLError;
import graphql.GraphqlErrorBuilder;
import graphql.schema.DataFetchingEnvironment;
import org.springframework.graphql.execution.*;
import org.springframework.stereotype.Component;
import org.springframework.validation.BindException;

@Component
public class GraphQLExceptionHandler extends DataFetcherExceptionResolverAdapter {
    @Override protected GraphQLError resolveToSingleError(Throwable ex, DataFetchingEnvironment env) {
        if (ex instanceof CompteNotFoundException) {
            return GraphqlErrorBuilder.newError(env).errorType(ErrorType.NOT_FOUND).message(ex.getMessage()).build();
        }
        if (ex instanceof BusinessException) {
            return GraphqlErrorBuilder.newError(env).errorType(ErrorType.BAD_REQUEST).message(ex.getMessage()).build();
        }
        if (ex instanceof BindException || ex instanceof IllegalArgumentException) {
            return GraphqlErrorBuilder.newError(env).errorType(ErrorType.BAD_REQUEST)
                .message("Arguments invalides : vérifier les identifiants et les valeurs fournies.").build();
        }
        // Les erreurs inattendues gardent le traitement interne standard, sans détail exposé au client.
        return null;
    }
}
