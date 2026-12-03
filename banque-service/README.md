# TP 15 - API GraphQL bancaire

**Alami-Merrouni Othmane - EMSI Marrakech - IIR5 - 2026-2027**

## Prérequis et lancement

Java 21 et Maven 3.9+ sont nécessaires. Le projet utilise Spring Boot 3.5.7.

```powershell
cd 'C:\TP 15  Service GraphQL avec Spring Boot\banque-service'
mvn clean test
mvn clean package
java -jar target/banque-service-1.0.0.jar
# Alternative en développement :
mvn spring-boot:run
```

- API (POST JSON) : http://localhost:8082/graphql
- GraphiQL : http://localhost:8082/graphiql
- Console H2 : http://localhost:8082/h2-console
- H2 : driver `org.h2.Driver`, URL `jdbc:h2:mem:banque`, utilisateur `sa`, mot de passe vide.

H2 est en mémoire : les données disparaissent à l'arrêt. Le runner crée trois comptes si la base est vide : 2000 COURANT (2024-11-01), 5000 EPARGNE (2024-11-02), 1000 COURANT (2024-11-03). Aucune transaction initiale. Désactivation : `--app.demo.enabled=false`.

## Architecture et contrat

`controllers` reçoit les arguments GraphQL, `dto` définit les entrées/sorties, `services` porte les règles métier transactionnelles, `repositories` utilise JPA et `entities` décrit les tables `comptes` et `transactions`. `exceptions` fournit les erreurs GraphQL. Le contrat complet est dans `src/main/resources/graphql/schema.graphqls`.

`saveCompte` crée uniquement un compte : son entrée n'a pas d'identifiant. Le solde initial doit être fini et positif ou nul, et le type est obligatoire. Les dates acceptent strictement `yyyy-MM-dd` ou `yyyy/MM/dd`; les sorties utilisent ISO. Une date absente ou null prend la date courante du serveur. Une chaîne vide est invalide.

`addTransaction` accepte **exactement un** des arguments `transaction` (TP backend) et `transactionRequest` (TP React). La date est facultative. Les dépôts et retraits exigent un montant fini strictement positif et un compte existant. Les retraits exigent un solde suffisant. Un verrou JPA pessimiste protège les mises à jour concurrentes; solde et transaction sont enregistrés dans la même transaction SQL. Les calculs utilisent BigDecimal à partir des valeurs doubles avant conversion vers le champ double exigé par le TP. Pour une application bancaire de production, des colonnes DECIMAL et un contrat monétaire précis seraient préférables.

La suppression d'un compte avec historique est refusée, sans cascade de suppression, pour conserver les transactions. Un compte sans historique peut être supprimé. Les erreurs métier utilisent BAD_REQUEST; un compte absent utilise NOT_FOUND. Les enums inconnus et champs non null manquants sont rejetés par la validation GraphQL avant les résolveurs (ValidationError). Aucune stack trace n'est renvoyée au client.

Le comptage est hérité de JpaRepository (`count()`); les sommes JPQL utilisent COALESCE. Les statistiques d'une base vide valent zéro. Les soldes initiaux ne sont pas comptés comme des dépôts.

## Exemples GraphiQL

```graphql
query {
  allComptes { id solde dateCreation type }
  totalSolde { count sum average }
  transactionStats { count sumDepots sumRetraits }
}
```

```graphql
mutation {
  addTransaction(transactionRequest: {
    compteId: 1, montant: 500, type: DEPOT
  }) { id montant date type compte { id solde } }
}
```

```graphql
query($id: ID) {
  compteById(id: $id) { id type }
}
```

Variables : `{"id":1}`. Autres opérations : `compteTransactions(id:1)`, `allTransactions`, `findCompteByType(type:COURANT)`, `deleteCompte(id:3)`.

## Vérification SQL

```sql
SELECT * FROM COMPTES ORDER BY ID;
SELECT T.ID, T.MONTANT, T.DATE_OPERATION, T.TYPE, T.COMPTE_ID, C.SOLDE
FROM TRANSACTIONS T JOIN COMPTES C ON C.ID = T.COMPTE_ID ORDER BY T.ID;
SELECT COUNT(*) AS NB, SUM(MONTANT) AS TOTAL FROM TRANSACTIONS;
```

## Tests et preuves

La suite JUnit/GraphQlTester utilise une base isolée `banque_test`, sans runner de démonstration. Elle couvre les opérations, dates, valeurs invalides, classifications d'erreur, statistiques vides, les deux arguments, suppressions protégées, rollback en cas d'échec d'enregistrement et retraits concurrents.

`livrables/preuves/` conserve les journaux Maven, réponses HTTP GraphQL et vérifications SQL. `livrables/screenshots/` contient de vraies captures Chrome. Pour les fichiers et journaux, les captures montrent un lecteur local de preuves qui lit les fichiers du projet; aucune sortie de terminal n'est reconstituée. Les captures GraphiQL montrent les requêtes exécutées et leurs réponses réelles.

Le script `scripts/capture.mjs` reproduit les opérations de démonstration et les captures (Playwright requis; démarrer avec une base de démonstration fraîche). `scripts/evidence_server.py` sert les fichiers de preuve en lecture seule sur 127.0.0.1:8090. Le rapport est produit par `scripts/report.py` (ReportLab, Pillow, pypdf); les outils installés pour cette exécution sont hors de l'archive.

Résultats de la session du 03/12/2026 : **43 tests JUnit réussis**, **20 contrôles HTTP réussis**, **22 captures**. Les deux commandes Maven donnent BUILD SUCCESS. Après les contrôles de compatibilité React, H2 contient 4 comptes, 3 transactions et un total des soldes de 9850.

Pour reproduire les preuves, après installation de Playwright (`npm install playwright`) et démarrage d'une base fraîche : lancer `python scripts/evidence_server.py` dans un terminal séparé, puis `node scripts/capture.mjs gql`, `node scripts/verify-http.mjs`, `node scripts/capture.mjs h2`. Les mutations des scripts ne doivent pas être relancées sur une base déjà modifiée. Le mode `files` capture les sources et les journaux Maven déjà présents. Les captures GraphiQL livrées ont été réalisées avec Chrome, en 2160 × 1350 pixels (l'arborescence est capturée sur toute sa hauteur).

Le GraphiQL livré par Spring charge ses ressources depuis esm.sh. Des avertissements de workers Monaco ont été observés pendant la capture, sans empêcher l'exécution des requêtes. Un accès réseau est nécessaire au premier chargement.

## Compatibilité React et limites

CORS autorise les origines `http://localhost:3000` et `http://127.0.0.1:3000` sur `/graphql`. Les champs et alias demandés par le TP React sont présents. Aucun frontend React n'est fourni dans le dossier initial; un test de bout en bout d'un frontend existant ne peut donc pas être réalisé. Le contrôle HTTP CORS est conservé dans les preuves.

Ce projet pédagogique ne comporte pas d'authentification; la console H2 et GraphiQL sont activées comme demandé. Les données ne sont pas persistantes entre redémarrages.

## Références

- https://spring.io/blog/2025/05/22/spring-boot-3-5-0-available-now
- https://docs.spring.io/spring-graphql/reference/controllers.html
- https://docs.spring.io/spring-graphql/reference/testing.html

Les résultats exacts de cette exécution sont consignés dans le rapport PDF et les preuves, pas déduits du seul code.
