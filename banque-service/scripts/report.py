"""Génère le compte rendu à partir des sources, captures et résultats réellement produits."""
from pathlib import Path
import sys, json, re, textwrap
from xml.sax.saxutils import escape
ROOT = Path(__file__).resolve().parents[1]
LOCAL_LIB = ROOT.parent / '.tools' / 'python'
if LOCAL_LIB.exists(): sys.path.insert(0, str(LOCAL_LIB))
from reportlab.pdfgen import canvas
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer,
                               PageBreak, Image, Preformatted, Table, TableStyle, Flowable)
from reportlab.platypus.tableofcontents import TableOfContents
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.pagesizes import A4
from PIL import Image as PILImage

OUT = ROOT / 'livrables' / 'TP_Spring_Boot_GraphQL_Alami_Merrouni_Othmane.pdf'
PROOF = ROOT / 'livrables' / 'preuves'
SHOTS = ROOT / 'livrables' / 'screenshots'
FONT = Path('C:/Windows/Fonts')
for name, filename in [('Body','segoeui.ttf'),('Bold','segoeuib.ttf'),('Mono','consola.ttf')]:
    pdfmetrics.registerFont(TTFont(name, str(FONT / filename)))
pdfmetrics.registerFontFamily('Body',normal='Body',bold='Bold',italic='Body',boldItalic='Bold')
NAVY=colors.HexColor('#122844'); BLUE=colors.HexColor('#215AA0'); TEAL=colors.HexColor('#008B91')
GRAY=colors.HexColor('#54657A'); PALE=colors.HexColor('#EFF4FA'); LINE=colors.HexColor('#D8E2EE')
W,H=A4; CW=W-88
style={
 'body':ParagraphStyle('body',fontName='Body',fontSize=10.3,leading=16,textColor=NAVY,spaceAfter=10),
 'small':ParagraphStyle('small',fontName='Body',fontSize=8.8,leading=13,textColor=GRAY,spaceAfter=8),
 'h1':ParagraphStyle('h1',fontName='Bold',fontSize=21,leading=27,textColor=NAVY,spaceAfter=16),
 'h2':ParagraphStyle('h2',fontName='Bold',fontSize=12.5,leading=18,textColor=BLUE,spaceBefore=8,spaceAfter=9),
 'caption':ParagraphStyle('caption',fontName='Body',fontSize=8.4,leading=12,textColor=GRAY,spaceBefore=6,spaceAfter=14),
 'code':ParagraphStyle('code',fontName='Mono',fontSize=8.2,leading=11,textColor=NAVY),
 'cell':ParagraphStyle('cell',fontName='Body',fontSize=9.2,leading=13,textColor=NAVY),
 'th':ParagraphStyle('th',fontName='Bold',fontSize=9.2,leading=13,textColor=colors.white),
}
story=[]

def p(text,kind='body'): story.append(Paragraph(text,style[kind]))
def code(text):
    lines=[]
    for line in text.strip('\n').splitlines():
        lines.extend(textwrap.wrap(line,width=94,replace_whitespace=False,drop_whitespace=False) or [''])
    block=Table([[Preformatted('\n'.join(lines),style['code'])]],colWidths=[CW])
    block.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,-1),PALE),
        ('BOX',(0,0),(-1,-1),.5,LINE),('LEFTPADDING',(0,0),(-1,-1),10),
        ('RIGHTPADDING',(0,0),(-1,-1),10),('TOPPADDING',(0,0),(-1,-1),8),
        ('BOTTOMPADDING',(0,0),(-1,-1),8)]))
    block.spaceBefore=4
    block.spaceAfter=12
    story.append(block)
def source(relative): return (ROOT / relative).read_text(encoding='utf-8')
def table(rows,widths):
    content=[[Paragraph(escape(str(c)),style['th' if i==0 else 'cell']) for c in row] for i,row in enumerate(rows)]
    t=Table(content,colWidths=widths,hAlign='LEFT')
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),NAVY),('VALIGN',(0,0),(-1,-1),'TOP'),
        ('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,PALE]),('LINEBELOW',(0,0),(-1,0),1,TEAL),
        ('BOTTOMPADDING',(0,0),(-1,-1),9),('TOPPADDING',(0,0),(-1,-1),9),
        ('LEFTPADDING',(0,0),(-1,-1),10),('RIGHTPADDING',(0,0),(-1,-1),10)]))
    t.spaceAfter=12
    story.append(t)
def section(n,title):
    story.append(PageBreak())
    h=Paragraph(f'{n:02d}  {title}',style['h1']); h._toc_title=f'{n}. {title}'; story.append(h)
def continuation(title): story.append(PageBreak());p(title,'h1')
def figure(number,caption,maxheight=360):
    filename=next(SHOTS.glob(f'{number:02d}_*.png'))
    with PILImage.open(filename) as im: iw,ih=im.size
    scale=min(CW/iw,maxheight/ih)
    story.append(Image(str(filename),iw*scale,ih*scale,hAlign='CENTER'))
    p(f'<b>Figure {number:02d}.</b> {caption}','caption')
def result(name): return json.loads((PROOF/(name+'.json')).read_text(encoding='utf-8'))['response']

class Diagram(Flowable):
    def __init__(self,relation=False): super().__init__();self.width=CW;self.height=160 if relation else 180;self.relation=relation
    def draw(self):
        c=self.canv
        def box(x,y,w,h,title,lines):
            c.setFillColor(PALE);c.setStrokeColor(LINE);c.roundRect(x,y,w,h,7,fill=1,stroke=1)
            c.setFillColor(NAVY);c.setFont('Bold',11);c.drawString(x+12,y+h-23,title)
            c.setFont('Body',9)
            for i,line in enumerate(lines):c.drawString(x+12,y+h-43-i*15,line)
        def arrow(x1,y,x2):
            c.setStrokeColor(TEAL);c.setLineWidth(1.5);c.line(x1,y,x2,y);c.line(x2-6,y+4,x2,y);c.line(x2-6,y-4,x2,y)
        if self.relation:
            box(0,20,200,120,'Compte',['id : Long (PK)','solde : double','dateCreation : Date','type : COURANT / EPARGNE'])
            box(CW-220,20,220,120,'Transaction',['id : Long (PK)','montant, date, type','compte_id : FK obligatoire','ManyToOne vers Compte'])
            arrow(200,80,CW-220);c.setFillColor(TEAL);c.setFont('Bold',9);c.drawString(210,90,'1   -   N')
        else:
            items=[('Client',['GraphiQL / React','POST /graphql']),('Spring GraphQL',['Contrôleur + DTO','Schéma SDL']),('Service',['Validation métier','@Transactional']),('JPA / H2',['Repositories','Tables SQL'])]
            bw=(CW-42)/4
            for i,(title,lines) in enumerate(items):
                x=i*(bw+14);box(x,54,bw,91,title,lines)
                if i<3:arrow(x+bw,100,x+bw+14)
            c.setFillColor(GRAY);c.setFont('Body',9)
            c.drawString(0,25,'Réponse JSON : données sélectionnées ou erreurs GraphQL structurées.')

class Cover(Flowable):
    def __init__(self):
        super().__init__()
        self.width=CW
        self.height=690
    def draw(self):
        c=self.canv
        c.setFillColor(colors.white);c.setFont('Bold',24);c.drawString(0,643,'EMSI MARRAKECH')
        c.setFont('Body',11);c.drawString(0,620,"École Marocaine des Sciences de l'Ingénieur")
        c.setFillColor(colors.HexColor('#80D6DB'));c.setFont('Bold',12);c.drawString(0,548,'ARCHITECTURE MICROSERVICES')
        c.setFillColor(colors.white);c.setFont('Bold',34)
        for i,line in enumerate(["Développement", "d'une API GraphQL", "avec Spring Boot"]):c.drawString(0,476-i*46,line)
        c.setStrokeColor(colors.HexColor('#80D6DB'));c.setLineWidth(3);c.line(0,328,100,328)
        c.setFont('Body',13);c.drawString(0,289,'Compte rendu de travaux pratiques · TP 15')
        c.setFillColor(colors.HexColor('#CBDCF0'));c.setFont('Body',11)
        c.drawString(0,261,'Java 21  /  Spring Boot 3.5.7  /  GraphQL  /  JPA  /  H2')
        c.setFillColor(colors.white);c.setFont('Bold',17);c.drawString(0,166,'Alami-Merrouni Othmane')
        c.setFont('Body',12);c.drawString(0,139,'Filière : IIR  ·  Niveau : 5ème année')
        c.drawString(0,113,'Année universitaire : 2026-2027')
        c.setFont('Body',10);c.setFillColor(colors.HexColor('#CBDCF0'));c.drawString(0,50,'Réalisation et vérification : 03 décembre 2026')

class Report(BaseDocTemplate):
    def afterFlowable(self,flowable):
        if hasattr(flowable,'_toc_title'):
            key='s'+str(self.page)
            self.canv.bookmarkPage(key);self.canv.addOutlineEntry(flowable._toc_title,key,0)
            self.notify('TOCEntry',(0,flowable._toc_title,self.page,key))
def chrome(c,doc):
    if doc.page==1:
        c.setFillColor(NAVY);c.rect(0,0,W,H,fill=1,stroke=0);return
    c.setStrokeColor(LINE);c.setLineWidth(.5);c.line(44,H-44,W-44,H-44);c.line(44,40,W-44,40)
    c.setFont('Body',8);c.setFillColor(GRAY);c.drawString(44,H-33,'EMSI MARRAKECH  /  ARCHITECTURE MICROSERVICES')
    c.drawRightString(W-44,H-33,'TP 15 · GraphQL')
    c.drawString(44,26,'Alami-Merrouni Othmane · IIR5 · 2026-2027');c.drawRightString(W-44,26,str(doc.page))

story.append(Cover());story.append(PageBreak());p('Sommaire','h1')
p('Un rapport fondé sur le code développé et les exécutions réelles du projet. Les captures originales et les journaux sont livrés avec les sources.')
toc=TableOfContents();toc.levelStyles=[ParagraphStyle('toc',fontName='Body',fontSize=10.5,leading=22,textColor=NAVY,leftIndent=0,firstLineIndent=0,spaceBefore=3)]
story.append(toc)

section(1,'Introduction et objectifs')
p("Ce TP consiste à réaliser une API GraphQL pour gérer des comptes bancaires et leurs transactions. Le projet est développé dans le dossier de travail initialement vide. Il couvre la création des comptes, les recherches, les dépôts, les retraits, la conservation de l'historique et le calcul des statistiques.")
p("Les vérifications sont effectuées à trois niveaux : tests JUnit avec GraphQlTester, appels HTTP vers l'application démarrée et contrôle SQL dans la console H2. Les captures sont prises dans Chrome avec Playwright.")
p('1.1 Chaîne de traitement','h2');story.append(Diagram())
p('1.2 Résultats de la réalisation','h2')
table([['Contrôle','Résultat constaté'],['Tests JUnit / GraphQlTester','43 tests, 0 échec, 0 erreur, 0 ignoré'],['Contrôles HTTP complémentaires','20 contrôles réussis, dont le prévol CORS'],['Captures originales','22 captures PNG réalisées dans Chrome'],['Construction Maven','clean test et clean package : BUILD SUCCESS']],[190,CW-190])
p("Les données H2 sont en mémoire. Les preuves du rapport décrivent une session précise du 03/12/2026 ; un redémarrage réinitialise les données de démonstration.",'small')

section(2,'Création du projet Spring Boot')
p('2.1 Environnement et choix du projet','h2')
p("Les versions disponibles ont été vérifiées avant la création : OpenJDK Temurin 21.0.13 et Apache Maven 3.9.11. Spring Boot 3.5.7 est une version corrective de la branche 3.5 demandée.")
table([['Paramètre','Valeur'],['Project / Language','Maven / Java'],['Group / Artifact','com.example / banque-service'],['Packaging / Java','Jar / 21'],['Classe principale','com.example.banqueservice.BanqueServiceApplication']],[155,CW-155])
figure(1,'Fichier pom.xml réel : coordonnées du projet et dépendances déclarées.',330)
p("Le projet a été créé directement sous banque-service, sans écraser de projet existant. Les dépendances ont été téléchargées par Maven.")
continuation('2.2 Démarrage réel du backend')
code('mvn clean package\njava -jar target/banque-service-1.0.0.jar')
figure(4,"Extrait authentique du journal du JAR : Tomcat sur 8082, connexion H2 et endpoint GraphQL.",330)
p("Le démarrage du JAR est confirmé dans application.log. Le port 8082 répond aux requêtes GraphQL ; GraphiQL et la console H2 sont accessibles depuis Chrome. L'extrait ci-dessus est filtré depuis le journal réel, sans reconstitution d'une sortie de terminal.")
p('Endpoints','h2')
table([['Usage','Adresse'],['POST GraphQL','http://localhost:8082/graphql'],['Interface GraphiQL','http://localhost:8082/graphiql'],['Console H2','http://localhost:8082/h2-console']],[150,CW-150])

section(3,'Dépendances utilisées et leurs rôles')
table([['Dépendance Maven','Rôle dans le projet'],['spring-boot-starter-graphql','Charge le schéma SDL et relie les champs aux méthodes annotées.'],['spring-boot-starter-web','Serveur Tomcat, transport HTTP et configuration CORS.'],['spring-boot-starter-data-jpa','Repositories, transactions et mapping Hibernate.'],['h2 (runtime)','Base relationnelle en mémoire et console SQL.'],['lombok','Génère les accesseurs et constructeurs demandés.'],['spring-boot-starter-test','JUnit, AssertJ, Mockito et contexte Spring de test.'],['spring-graphql-test','GraphQlTester pour interroger le contrat GraphQL.'],['spring-boot-starter-webflux (test)','Fournit les codecs utilisés par GraphQlTester ; limité aux tests.']],[220,CW-220])
p('3.1 Gestion des versions','h2')
code('<parent>\n  <groupId>org.springframework.boot</groupId>\n  <artifactId>spring-boot-starter-parent</artifactId>\n  <version>3.5.7</version>\n</parent>\n<properties><java.version>21</java.version></properties>')
p("Le parent Spring Boot gère les versions compatibles des dépendances. Lombok est utilisé à la compilation et exclu du JAR exécutable par le plugin Spring Boot.")

section(4,"Configuration de l'application")
p("Le fichier application.properties reprend les dix propriétés du sujet. La base banque utilise le compte sa sans mot de passe. Hibernate crée et met à jour les tables.")
figure(3,"Configuration réellement utilisée : H2, port 8082, JPA et GraphiQL.",260)
code(source('src/main/resources/application.properties'))
p("Le runner de démarrage insère trois comptes si la base est vide : 2 000 COURANT, 5 000 EPARGNE et 1 000 COURANT. Il n'insère aucune transaction. L'option app.demo.enabled=false permet de désactiver ce jeu de démonstration, notamment dans les tests.")

section(5,'Architecture du projet')
p("Les responsabilités sont séparées entre entités, DTO, repositories, contrôleur, services et exceptions. Les tests utilisent une base distincte afin de préserver les données de la démonstration.")
figure(2,"Arborescence des fichiers sources et des scripts du projet (lecture locale réelle).",465)
story.append(Diagram(relation=True))

section(6,'Création des entités et repositories')
p('6.1 Entité Compte','h2')
code('''@Entity
@Table(name = "comptes")
@Data @NoArgsConstructor @AllArgsConstructor
public class Compte {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;
    @Column(nullable = false)
    private double solde;
    @Temporal(TemporalType.DATE) @Column(nullable = false)
    private Date dateCreation;
    @Enumerated(EnumType.STRING) @Column(nullable = false)
    private TypeCompte type;
}''')
p("TypeCompte contient COURANT et EPARGNE. Transaction utilise le même principe pour son identifiant, son montant, sa date et l'énumération DEPOT / RETRAIT. Sa relation ManyToOne obligatoire référence le compte par compte_id, sans cascade de suppression.")
p('6.2 Accès aux données','h2')
code('''public interface CompteRepository extends JpaRepository<Compte, Long> {
    @Query("select coalesce(sum(c.solde), 0) from Compte c")
    double sumSoldes();
    List<Compte> findByType(TypeCompte type);
}''')
p("findAll, findById, save et count sont héritées de JpaRepository. TransactionRepository fournit findByCompteIdOrderByIdAsc, existsByCompteId et sumByType. Les agrégations JPQL utilisent COALESCE pour retourner zéro quand aucune ligne ne correspond.")

section(7,'Définition du schéma GraphQL')
p("Le contrat initial des comptes est conservé. Le schéma est étendu avec les transactions, les statistiques, le filtre par type et la suppression requise par le TP React.")
code('''type Query {
    allComptes: [Compte]
    compteById(id: ID): Compte
    totalSolde: SoldeStats
    compteTransactions(id: ID): [Transaction]
    allTransactions: [Transaction]
    transactionStats: TransactionStats
    findCompteByType(type: TypeCompte!): [Compte]
}
type Mutation {
    saveCompte(compte: CompteRequest): Compte
    addTransaction(transaction: TransactionRequest,
                   transactionRequest: TransactionRequest): Transaction
    deleteCompte(id: ID!): Boolean
}
input CompteRequest {
    solde: Float
    dateCreation: String
    type: TypeCompte
}
input TransactionRequest {
    compteId: ID!
    montant: Float!
    date: String
    type: TypeTransaction!
}''')
p("CompteRequest ne contient pas d'identifiant : saveCompte crée un compte. Les entrées Java utilisent des Double afin de distinguer une valeur absente de zéro. Les dates sont validées strictement ; yyyy-MM-dd et yyyy/MM/dd sont acceptés, et une date absente prend la date courante.")
code('public record CompteRequest(Double solde, String dateCreation, TypeCompte type) {}')
p('Le fichier schema.graphqls livré contient tous les types et champs, notamment SoldeStats et TransactionStats.','small')

section(8,'Création du contrôleur GraphQL')
p("CompteControllerGraphQL est un composant @Controller avec un constructeur Lombok. Chaque méthode délègue la logique métier au service. Les dates sont exposées explicitement en ISO grâce à @SchemaMapping.")
code('''@Controller @AllArgsConstructor
public class CompteControllerGraphQL {
    private final BanqueService service;

    @QueryMapping
    public List<Compte> allComptes() { return service.allComptes(); }

    @QueryMapping
    public Compte compteById(@Argument Long id) {
        return service.compteById(id);
    }

    @MutationMapping
    public Compte saveCompte(@Argument CompteRequest compte) {
        return service.saveCompte(compte);
    }

    @MutationMapping
    public Transaction addTransaction(@Argument TransactionRequest transaction,
                         @Argument TransactionRequest transactionRequest) {
        return service.addTransaction(transaction, transactionRequest);
    }

    @SchemaMapping(typeName = "Compte", field = "dateCreation")
    public String dateCreation(Compte compte) {
        return Dates.format(compte.getDateCreation());
    }
}''')
p('8.1 Statistiques des soldes','h2')
code('int count = Math.toIntExact(comptes.count());\ndouble sum = comptes.sumSoldes();\nreturn new SoldeStats(count, sum, count == 0 ? 0 : sum / count);')
p("Les erreurs de compte introuvable sont levées dans le service. Le contrôleur conserve ainsi un rôle de conversion et de délégation.")

section(9,'Gestion des exceptions')
p("GraphQLExceptionHandler étend DataFetcherExceptionResolverAdapter et implémente resolveToSingleError. GraphqlErrorBuilder conserve le chemin du champ et sa position dans la requête.")
figure(12,"Le compte 99999 n'existe pas : message explicite, chemin compteById et classification NOT_FOUND.",320)
code('''if (ex instanceof CompteNotFoundException) {
    return GraphqlErrorBuilder.newError(env)
        .errorType(ErrorType.NOT_FOUND)
        .message(ex.getMessage()).build();
}
if (ex instanceof BusinessException) {
    return GraphqlErrorBuilder.newError(env)
        .errorType(ErrorType.BAD_REQUEST)
        .message(ex.getMessage()).build();
}''')
p("Les valeurs métier invalides produisent BAD_REQUEST. Les enums inconnus et champs obligatoires absents sont rejetés avant le résolveur avec ValidationError. Les erreurs inattendues gardent le traitement standard interne ; aucun détail technique ou stack trace n'est exposé au client.")

section(10,'Tests des comptes avec GraphiQL')
figure(6,"Interface GraphiQL réellement ouverte dans Chrome sur le backend démarré.",355)
p('10.1 Méthode de vérification','h2')
p("Les opérations sont collées dans l'éditeur GraphiQL puis exécutées avec le bouton de lancement. Playwright attend la réponse HTTP réelle avant de prendre la capture. Les requêtes et réponses JSON sont aussi enregistrées dans livrables/preuves.")
p("Les captures suivantes proviennent d'une session démarrée avec les trois comptes de démonstration. Les mutations sont exécutées une seule fois dans cette session validée.")
continuation('10.2 Liste des comptes')
figure(7,'allComptes retourne les trois comptes initialisés, avec id, solde, dateCreation et type.',370)
p("Résultat : les identifiants 1, 2 et 3 correspondent aux soldes 2 000, 5 000 et 1 000. Les dates apparaissent au format ISO.")
code('query {\n  allComptes { id solde dateCreation type }\n}')
continuation('10.3 Recherche par identifiant')
figure(8,'compteById(id: 1) renvoie le compte COURANT dont le solde initial est 2 000.',370)
p("La recherche est déléguée à CompteRepository.findById. Un identifiant absent déclenche l'exception présentée dans la section 9.")
code('query {\n  compteById(id: 1) { id solde dateCreation type }\n}')
continuation('10.4 Requête avec variables')
figure(9,'La variable JSON id=1 est transmise à la requête et le compte attendu est retourné.',370)
p("La réponse contient uniquement id et type, conformément à la sélection GraphQL. Le panneau Variables montre la valeur réellement envoyée.")
code('query($id: ID) {\n  compteById(id: $id) { id type }\n}\n# Variables : {"id": 1}')
continuation("10.5 Création d'un compte")
figure(10,'saveCompte crée le compte 4 avec un solde de 1 500 et le type COURANT.',370)
p("L'entrée utilise la date 2024/11/18. La valeur stockée puis vérifiée en SQL est 2024-11-18. La mutation crée un nouveau compte ; elle ne réalise pas une modification par identifiant.")
code('mutation {\n  saveCompte(compte: {solde: 1500, dateCreation: "2024/11/18",\n                      type: COURANT}) { id solde type }\n}')
continuation('10.6 Statistiques des comptes')
figure(11,'Après la création : count=4, sum=9 500 et average=2 375.',370)
p("Le total correspond à 2 000 + 5 000 + 1 000 + 1 500. La moyenne vaut 9 500 / 4. Le cas d'une base vide est couvert séparément par les tests automatisés et retourne trois zéros.")
code('query { totalSolde { count sum average } }')

section(11,'Implémentation des transactions')
p("BanqueService est transactionnel. addTransaction valide les arguments, le montant, le type et la date, puis verrouille le compte avec PESSIMISTIC_WRITE. Le solde et la transaction sont enregistrés au sein de la même transaction SQL.")
code('''if ((transaction == null) == (transactionRequest == null))
    throw new BusinessException(
        "Fournir exactement un argument : transaction ou transactionRequest.");

Compte compte = comptes.findByIdForUpdate(request.compteId())
    .orElseThrow(() -> new CompteNotFoundException(request.compteId()));
BigDecimal balance = BigDecimal.valueOf(compte.getSolde());
BigDecimal amount = BigDecimal.valueOf(request.montant());
if (request.type() == TypeTransaction.RETRAIT && balance.compareTo(amount) < 0)
    throw new BusinessException("Solde insuffisant pour effectuer ce retrait.");
double newBalance = (request.type() == TypeTransaction.DEPOT
    ? balance.add(amount) : balance.subtract(amount)).doubleValue();
compte.setSolde(newBalance);
comptes.save(compte);
return transactions.save(new Transaction(null, request.montant(), date,
                                         request.type(), compte));''')
p("Les validations complètes figurent dans le service livré : montant fini strictement positif et solde résultant fini. La date est facultative. Le dépôt augmente le solde ; le retrait le diminue si les fonds sont suffisants.")
story.append(Diagram(relation=True))
p("La suppression d'un compte avec historique est refusée. Les deux noms d'arguments assurent la compatibilité avec les TP backend et React, tout en interdisant une entrée ambiguë.")

section(12,'Tests des dépôts et retraits')
figure(13,'Dépôt de 500 : la transaction 1 est créée et le compte 1 passe à 2 500.',370)
p("La réponse GraphQL inclut le compte associé et son nouveau solde. Le dépôt utilise la date 2024/11/18, stockée en SQL au format 2024-11-18.")
code('mutation {\n  addTransaction(transaction: {compteId: 1, montant: 500,\n    date: "2024/11/18", type: DEPOT}) { id montant type compte {id solde} }\n}')
continuation('12.2 Retrait autorisé')
figure(14,'Retrait de 200 : la transaction 2 est créée et le solde passe à 2 300.',370)
p("La date du retrait est omise dans l'entrée. Le service utilise la date courante, soit le 03/12/2026 lors de cette exécution. Le montant reste positif dans l'historique ; le type RETRAIT indique son effet sur le solde.")
code('mutation {\n  addTransaction(transaction: {compteId: 1, montant: 200, type: RETRAIT})\n  { id montant type compte {id solde} }\n}')
continuation("12.3 Historique d'un compte")
figure(15,'Le compte 1 possède les deux transactions : dépôt de 500 et retrait de 200.',370)
p("Les dates reflètent les entrées réellement utilisées : 2024-11-18 pour le dépôt et 2026-12-03 pour le retrait. Le repository retourne les transactions du compte triées par identifiant.")
code('query {\n  compteTransactions(id: 1) { id montant date type }\n}')
continuation('12.4 Toutes les transactions')
figure(16,'allTransactions retourne les deux opérations et leur compte associé.',370)
p("Les deux lignes concernent le compte 1. Le champ compte.solde représente le solde actuel au moment de la requête, ici 2 300 ; il ne représente pas un solde historique enregistré pour chaque opération.")
code('query {\n  allTransactions { id montant date type compte {id solde} }\n}')
continuation('12.5 Retrait refusé et contrôles négatifs')
figure(18,'Un retrait de 999 999 est refusé : Solde insuffisant, classification BAD_REQUEST.',330)
p("Les contrôles HTTP complémentaires comparent l'état intégral des comptes et transactions avant et après douze opérations refusées. Les données restent identiques : aucun solde modifié et aucune transaction ajoutée.")
table([['Cas vérifié','Résultat'],['Montant négatif / nul, date invalide','BAD_REQUEST ; aucune écriture'],['Compte inexistant','NOT_FOUND'],['Aucun argument ou les deux arguments','BAD_REQUEST'],['Type inconnu / montant manquant','ValidationError'],['Suppression du compte avec historique','BAD_REQUEST ; historique conservé']],[270,CW-270])

section(13,'Statistiques des transactions')
figure(17,'Après le dépôt de 500 et le retrait de 200 : count=2, sumDepots=500, sumRetraits=200.',340)
p("Les sommes sont calculées par type avec COALESCE. Les soldes initiaux ne sont pas des transactions et ne participent donc pas aux sommes des dépôts et retraits.")
code('''@Query("select coalesce(sum(t.montant), 0) from Transaction t where t.type = :type")
double sumByType(@Param("type") TypeTransaction type);''')
p('13.1 Cohérence après les vérifications React','h2')
p("Un dépôt complémentaire de 50 est ensuite exécuté avec l'argument transactionRequest. Il fait passer le compte 1 à 2 350. La création sans date et la suppression d'un compte temporaire sont aussi vérifiées.")
table([['Mesure finale','Valeur vérifiée par HTTP et SQL'],['Nombre de transactions','3'],['Total dépôts / retraits','550 / 200'],['Nombre de comptes / somme des soldes','4 / 9 850'],['Moyenne des soldes','2 462,5']],[260,CW-260])

section(14,'Vérification de la base H2')
figure(5,'Connexion H2 réussie : utilisateur SA, base BANQUE et présence des deux tables.',355)
p("La connexion a été réalisée dans la console H2 à partir de l'URL jdbc:h2:mem:banque, avec l'utilisateur sa et un mot de passe vide. Les SELECT sont exécutés dans la session de l'application, sur la même base en mémoire.")
code("SELECT CURRENT_USER AS UTILISATEUR, DATABASE() AS BASE;\nSELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES\nWHERE TABLE_SCHEMA = 'PUBLIC';")
continuation('14.2 Comptes et soldes actualisés')
figure(19,'H2 montre les quatre comptes, le solde 2 350 du compte 1 et le total 9 850.',370)
code('SELECT * FROM COMPTES ORDER BY ID;\nSELECT COUNT(*) AS NB_COMPTES, SUM(SOLDE) AS TOTAL_SOLDE FROM COMPTES;')
p("Les soldes sont 2 350, 5 000, 1 000 et 1 500. Le compte temporaire créé sans date a été supprimé après le test. Les soldes et les compteurs correspondent à la réponse GraphQL finale.")
continuation('14.3 Transactions, association et refus')
figure(20,'La jointure SQL relie les trois opérations au compte 1 ; les totaux sont 550 et 200.',370)
code('SELECT T.ID, T.MONTANT, T.DATE_OPERATION, T.TYPE, T.COMPTE_ID, C.SOLDE\nFROM TRANSACTIONS T JOIN COMPTES C ON C.ID = T.COMPTE_ID ORDER BY T.ID;')
p("La table contient uniquement les opérations autorisées : +500, -200 et +50. Aucun montant refusé n'est enregistré. Les identifiants de compte et le solde final sont cohérents. Les résultats SQL textuels bruts sont également conservés dans les preuves.")

section(15,'Tests automatisés et validation')
figure(21,'mvn clean test : 43 tests exécutés, aucun échec, aucune erreur et aucun test ignoré.',360)
p("La suite BanqueGraphQlIntegrationTest utilise GraphQlTester et une base H2 isolée banque_test. Les données sont nettoyées avant chaque test et le runner de démonstration est désactivé.")
p('15.1 Vérifications significatives','h2')
p("La suite couvre les comptes, les variables, les dates valides et invalides, les statistiques vides, les dépôts et retraits, les deux noms d'arguments, les erreurs et la suppression protégée. Un test force un échec du repository pour vérifier le rollback du solde. Un autre lance deux retraits concurrents de 80 sur un solde de 100 : un seul réussit, avec un solde final de 20 et une seule transaction.")
p("La première exécution a permis de corriger une assertion de test : GraphQlTester expose la classification interne via getErrorType(), tandis que le JSON HTTP expose extensions.classification. Les deux représentations sont vérifiées dans leurs contextes respectifs.",'small')
continuation('15.2 Construction finale et preuves HTTP')
figure(22,'mvn clean package : tests réexécutés avec succès puis création du JAR Spring Boot.',350)
p("Les deux commandes demandées ont réussi. Le JAR exécutable est target/banque-service-1.0.0.jar. Le journal clean test indique 43,247 s et le journal clean package 40,476 s pour cette exécution.")
table([['Preuve livrée','Contenu'],['mvn-clean-test.log / mvn-clean-package.log','Journaux authentiques des deux commandes'],['http-verification.json','20 contrôles HTTP réussis, requêtes et réponses'],['07_*.json à 18_*.json','Réponses réelles des opérations GraphiQL'],['05_*.txt, 19_*.txt et 20_*.txt','Requêtes SQL et résultats de la console H2']],[255,CW-255])
p("Le prévol CORS autorise localhost:3000. Aucun projet React n'était présent dans le dossier initial : la communication avec une application React existante n'a donc pas pu être testée de bout en bout.")

section(16,'Conclusion')
p("L'API répond au contrat du TP : gestion des comptes, filtre par type, dépôts et retraits atomiques, historique conservé, statistiques et erreurs structurées. Le backend a été démarré, testé dans GraphiQL et vérifié dans H2.")
p("Les 43 tests automatisés passent, les 20 contrôles HTTP complémentaires réussissent et les 22 captures correspondent à des exécutions authentiques. Les fichiers, le schéma, les scripts, les tests et les preuves accompagnent ce rapport.")
p('16.1 Reproduction','h2')
code("cd 'C:\\TP 15  Service GraphQL avec Spring Boot\\banque-service'\nmvn clean test\nmvn clean package\njava -jar target/banque-service-1.0.0.jar")
p('16.2 Limites et prolongements','h2')
p("La base H2 en mémoire perd ses données à l'arrêt. Le projet suit les champs double imposés par le sujet ; une évolution vers DECIMAL serait adaptée à des montants financiers persistants. L'authentification et les contrôles d'accès ne font pas partie de ce TP. La console H2 et GraphiQL sont activées pour la démonstration.")
p("Les ressources de l'interface GraphiQL fournie par Spring sont chargées depuis esm.sh. Des avertissements de workers Monaco ont été observés dans Chrome ; ils n'ont pas empêché l'édition, l'exécution des requêtes ou les captures. Une connexion réseau est nécessaire au premier chargement de cette interface.",'small')
p('16.3 Références techniques','h2')
for label,url in [
 ('Spring Boot 3.5 - annonce officielle','https://spring.io/blog/2025/05/22/spring-boot-3-5-0-available-now'),
 ('Spring for GraphQL - contrôleurs annotés','https://docs.spring.io/spring-graphql/reference/controllers.html'),
 ('Spring for GraphQL - tests','https://docs.spring.io/spring-graphql/reference/testing.html')]:
    p(f'<link href="{url}" color="#215AA0">{label}</link>','small')
p('Sujet du TP fourni par l’étudiant ; sources et preuves locales produites pendant la réalisation.','small')

doc=Report(str(OUT),pagesize=A4,leftMargin=44,rightMargin=44,topMargin=62,bottomMargin=54,
           title="Développement d'une API GraphQL avec Spring Boot",author='Alami-Merrouni Othmane',
           subject='EMSI Marrakech - Architecture Microservices - IIR5 - 2026-2027')
doc.addPageTemplates(PageTemplate(id='normal',frames=[Frame(44,54,CW,H-116,id='body',leftPadding=0,rightPadding=0,topPadding=0,bottomPadding=0)],onPage=chrome))
doc.multiBuild(story)
from pypdf import PdfReader
reader=PdfReader(str(OUT))
print(f'PDF : {OUT}\nPages : {len(reader.pages)}')
text='\n'.join(page.extract_text() or '' for page in reader.pages)
for token in ['Alami-Merrouni Othmane','2026-2027','43 tests','20 contrôles','Figure 22']:
    assert token in text,token
assert len(list(SHOTS.glob('*.png')))==22
