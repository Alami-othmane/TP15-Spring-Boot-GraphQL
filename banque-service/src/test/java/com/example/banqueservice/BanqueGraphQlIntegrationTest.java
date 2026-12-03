package com.example.banqueservice;

import com.example.banqueservice.dto.TransactionRequest;
import com.example.banqueservice.enums.TypeTransaction;
import com.example.banqueservice.repositories.*;
import com.example.banqueservice.services.BanqueService;
import org.junit.jupiter.api.*;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.*;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.graphql.tester.AutoConfigureGraphQlTester;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.graphql.test.tester.GraphQlTester;
import org.springframework.test.context.bean.override.mockito.MockitoSpyBean;
import java.time.LocalDate;
import java.util.concurrent.*;
import java.util.stream.IntStream;
import static org.assertj.core.api.Assertions.*;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.Mockito.doThrow;

@SpringBootTest(properties = {"app.demo.enabled=false", "spring.datasource.url=jdbc:h2:mem:banque_test"})
@AutoConfigureGraphQlTester
class BanqueGraphQlIntegrationTest {
    @Autowired GraphQlTester gql;
    @Autowired CompteRepository comptes;
    @MockitoSpyBean TransactionRepository transactions;
    @Autowired BanqueService service;

    @BeforeEach void clean() { transactions.deleteAll(); comptes.deleteAll(); }

    long create(double solde) {
        return Long.parseLong(gql.document("mutation { saveCompte(compte:{solde:" + solde +
            ",type:COURANT}) {id} }").execute().path("saveCompte.id").entity(String.class).get());
    }
    String tx(long id, double amount, String type, String argument) {
        return "mutation { addTransaction(" + argument + ":{compteId:" + id + ",montant:" + amount +
            ",type:" + type + "}) {id montant date type compte {id solde}} }";
    }
    void badRequest(String document, String message) {
        gql.document(document).execute().errors().satisfy(errors -> {
            assertThat(errors).hasSize(1);
            assertThat(errors.getFirst().getMessage()).contains(message);
            assertThat(errors.getFirst().getErrorType().toString()).isEqualTo("BAD_REQUEST");
            assertThat(errors.getFirst().getPath()).isNotEmpty();
        });
    }

    @Test void emptyStatistics() {
        gql.document("{ totalSolde {count sum average} transactionStats {count sumDepots sumRetraits} allComptes {id} allTransactions {id} }")
            .execute().path("totalSolde.count").entity(Integer.class).isEqualTo(0)
            .path("totalSolde.sum").entity(Double.class).isEqualTo(0d)
            .path("totalSolde.average").entity(Double.class).isEqualTo(0d)
            .path("transactionStats.count").entity(Integer.class).isEqualTo(0)
            .path("transactionStats.sumDepots").entity(Double.class).isEqualTo(0d)
            .path("transactionStats.sumRetraits").entity(Double.class).isEqualTo(0d)
            .path("allComptes").entityList(Object.class).hasSize(0)
            .path("allTransactions").entityList(Object.class).hasSize(0);
    }
    @ParameterizedTest @ValueSource(strings = {"2024-11-18", "2024/11/18", "2024-02-29"})
    void supportedDates(String date) {
        gql.document("mutation {saveCompte(compte:{solde:0,dateCreation:\"" + date + "\",type:EPARGNE}){dateCreation solde type}}")
            .execute().path("saveCompte.dateCreation").entity(String.class).isEqualTo(date.replace('/', '-'))
            .path("saveCompte.solde").entity(Double.class).isEqualTo(0d)
            .path("saveCompte.type").entity(String.class).isEqualTo("EPARGNE");
    }
    @Test void defaultDateListFindVariableAndType() {
        long id = create(2000);
        gql.document("query($id:ID){compteById(id:$id){id solde dateCreation type} allComptes{id} findCompteByType(type:COURANT){id} }")
            .variable("id", id).execute()
            .path("compteById.id").entity(String.class).isEqualTo("" + id)
            .path("compteById.solde").entity(Double.class).isEqualTo(2000d)
            .path("compteById.dateCreation").entity(String.class).isEqualTo(LocalDate.now().toString())
            .path("allComptes").entityList(Object.class).hasSize(1)
            .path("findCompteByType").entityList(Object.class).hasSize(1);
        gql.document("{findCompteByType(type:EPARGNE){id}}").execute().path("findCompteByType").entityList(Object.class).hasSize(0);
    }
    @ParameterizedTest @ValueSource(strings = {"2023-02-29", "2024/02/30", "2024-13-01", "", "18/11/2024", "2024-11/18", "2024-1-01"})
    void invalidAccountDate(String date) {
        badRequest("mutation{saveCompte(compte:{solde:1,type:COURANT,dateCreation:\"" + date + "\"}){id}}", "Date invalide");
        assertThat(comptes.count()).isZero();
    }
    @ParameterizedTest @ValueSource(strings = {"solde:-1,type:COURANT", "type:COURANT", "solde:null,type:COURANT"})
    void invalidInitialBalance(String input) {
        badRequest("mutation{saveCompte(compte:{" + input + "}){id}}", "Solde initial invalide");
        assertThat(comptes.count()).isZero();
    }
    @ParameterizedTest @CsvSource(delimiter = '|', value = {
        "mutation{saveCompte{id}}|compte est obligatoire",
        "mutation{saveCompte(compte:{solde:1}){id}}|type de compte",
        "{compteById{id}}|identifiant",
        "{compteTransactions{id}}|identifiant",
        "mutation{addTransaction{id}}|exactement un argument"})
    void missingArguments(String query, String message) { badRequest(query, message); }

    @ParameterizedTest @ValueSource(strings = {"{compteById(id:99999){id}}", "{compteTransactions(id:99999){id}}", "mutation{deleteCompte(id:99999)}",
        "mutation{addTransaction(transaction:{compteId:99999,montant:1,type:DEPOT}){id}}"})
    void missingAccount(String query) {
        gql.document(query).execute().errors().satisfy(errors -> {
            assertThat(errors).hasSize(1);
            assertThat(errors.getFirst().getMessage()).isEqualTo("Compte 99999 not found");
            assertThat(errors.getFirst().getErrorType().toString()).isEqualTo("NOT_FOUND");
        });
    }
    @Test void depositsWithdrawalsHistoryAndStatistics() {
        long id = create(2000);
        create(1000);
        gql.document(tx(id, 500, "DEPOT", "transaction")).execute()
            .path("addTransaction.compte.solde").entity(Double.class).isEqualTo(2500d)
            .path("addTransaction.date").entity(String.class).isEqualTo(LocalDate.now().toString());
        gql.document(tx(id, 200, "RETRAIT", "transactionRequest")).execute()
            .path("addTransaction.compte.solde").entity(Double.class).isEqualTo(2300d);
        gql.document("{compteTransactions(id:" + id + "){id} allTransactions{id compte{id solde}} transactionStats{count sumDepots sumRetraits} totalSolde{count sum average}}")
            .execute().path("compteTransactions").entityList(Object.class).hasSize(2)
            .path("allTransactions").entityList(Object.class).hasSize(2)
            .path("transactionStats.count").entity(Integer.class).isEqualTo(2)
            .path("transactionStats.sumDepots").entity(Double.class).isEqualTo(500d)
            .path("transactionStats.sumRetraits").entity(Double.class).isEqualTo(200d)
            .path("totalSolde.count").entity(Integer.class).isEqualTo(2)
            .path("totalSolde.sum").entity(Double.class).isEqualTo(3300d)
            .path("totalSolde.average").entity(Double.class).isEqualTo(1650d);
    }
    @Test void slashDateForTransaction() {
        long id = create(0);
        gql.document("mutation{addTransaction(transaction:{compteId:" + id + ",montant:1,date:\"2024/11/18\",type:DEPOT}){date}}")
            .execute().path("addTransaction.date").entity(String.class).isEqualTo("2024-11-18");
    }
    @ParameterizedTest @ValueSource(doubles = {-1, 0, -0.01})
    void invalidAmountDoesNotWrite(double amount) {
        long id = create(100);
        badRequest(tx(id, amount, "DEPOT", "transaction"), "strictement positif");
        assertThat(comptes.findById(id).orElseThrow().getSolde()).isEqualTo(100);
        assertThat(transactions.count()).isZero();
    }
    @Test void refusedWithdrawalIsAtomic() {
        long id = create(100);
        badRequest(tx(id, 101, "RETRAIT", "transaction"), "Solde insuffisant");
        assertThat(comptes.findById(id).orElseThrow().getSolde()).isEqualTo(100);
        assertThat(transactions.count()).isZero();
    }
    @Test void withdrawEntireBalance() {
        long id = create(100);
        gql.document(tx(id, 100, "RETRAIT", "transaction")).execute().path("addTransaction.compte.solde").entity(Double.class).isEqualTo(0d);
    }
    @Test void invalidTransactionDateDoesNotWrite() {
        long id = create(100);
        badRequest("mutation{addTransaction(transaction:{compteId:" + id + ",montant:10,type:DEPOT,date:\"2024-02-30\"}){id}}", "Date invalide");
        assertThat(comptes.findById(id).orElseThrow().getSolde()).isEqualTo(100);
        assertThat(transactions.count()).isZero();
    }
    @Test void bothArgumentNamesAreRejected() {
        long id = create(100);
        String input = "{compteId:" + id + ",montant:1,type:DEPOT}";
        badRequest("mutation{addTransaction(transaction:" + input + ",transactionRequest:" + input + "){id}}", "exactement un argument");
        assertThat(transactions.count()).isZero();
    }
    @ParameterizedTest @ValueSource(strings = {
        "mutation{addTransaction(transaction:{compteId:1,montant:1,type:VIREMENT}){id}}",
        "mutation{addTransaction(transaction:{compteId:1,montant:1}){id}}",
        "mutation{addTransaction(transaction:{montant:1,type:DEPOT}){id}}",
        "mutation{addTransaction(transaction:{compteId:1,type:DEPOT}){id}}",
        "mutation{deleteCompte}",
        "{findCompteByType(type:INCONNU){id}}"})
    void schemaRejectsInvalidEnumsAndRequiredFields(String query) {
        gql.document(query).execute().errors().satisfy(errors -> {
            assertThat(errors).isNotEmpty();
            assertThat(errors.getFirst().getErrorType().toString()).isEqualTo("ValidationError");
        });
        assertThat(transactions.count()).isZero();
    }
    @Test void deleteAccountWithoutHistory() {
        long id = create(100);
        gql.document("mutation{deleteCompte(id:" + id + ")}").execute().path("deleteCompte").entity(Boolean.class).isEqualTo(true);
        assertThat(comptes.existsById(id)).isFalse();
    }
    @Test void protectTransactionHistory() {
        long id = create(100);
        gql.document(tx(id, 1, "DEPOT", "transaction")).execute().errors().verify();
        badRequest("mutation{deleteCompte(id:" + id + ")}", "historique");
        assertThat(comptes.existsById(id)).isTrue();
        assertThat(transactions.count()).isEqualTo(1);
    }
    @Test void databaseFailureRollsBackBalance() {
        long id = create(100);
        doThrow(new IllegalStateException("Échec simulé d'enregistrement")).when(transactions).save(any());
        assertThatThrownBy(() -> service.addTransaction(new TransactionRequest(id, 10d, null, TypeTransaction.DEPOT), null))
            .isInstanceOf(IllegalStateException.class);
        assertThat(comptes.findById(id).orElseThrow().getSolde()).isEqualTo(100);
        assertThat(transactions.count()).isZero();
    }
    @Test void concurrentWithdrawalsCannotOverdraw() throws Exception {
        long id = create(100);
        try (ExecutorService pool = Executors.newFixedThreadPool(2)) {
            CountDownLatch start = new CountDownLatch(1);
            var futures = IntStream.range(0, 2).mapToObj(i -> pool.submit(() -> {
                start.await();
                try { service.addTransaction(new TransactionRequest(id, 80d, null, TypeTransaction.RETRAIT), null); return true; }
                catch (com.example.banqueservice.exceptions.BusinessException ex) { return false; }
            })).toList();
            start.countDown();
            int successes = 0;
            for (var future : futures) if (future.get(10, TimeUnit.SECONDS)) successes++;
            assertThat(successes).isEqualTo(1);
        }
        assertThat(comptes.findById(id).orElseThrow().getSolde()).isEqualTo(20);
        assertThat(transactions.count()).isEqualTo(1);
    }
}
