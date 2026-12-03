import { createRequire } from 'node:module';
import fs from 'node:fs/promises';
import path from 'node:path';
const require = createRequire(import.meta.url);
let chromium;
try { ({chromium}=require('playwright')); }
catch { ({chromium}=require('../../.tools/node_modules/playwright')); }
const root = path.resolve(import.meta.dirname, '..');
const screenshots = path.join(root,'livrables/screenshots');
const proofs = path.join(root,'livrables/preuves');
const stage = process.argv[2] || 'gql';
const browser = await chromium.launch({channel:'chrome',headless:true});
const context = await browser.newContext({viewport:{width:1440,height:900},deviceScaleFactor:1.5});
const page = await context.newPage();
await context.grantPermissions(['clipboard-read','clipboard-write'], {origin:'http://localhost:8082'});
async function paste(editor,text) {
  await editor.focus(); await page.keyboard.press('Control+a');
  await page.evaluate(value=>navigator.clipboard.writeText(value),text);
  await page.keyboard.press('Control+v');
}
async function shot(name) {
  await page.screenshot({path:path.join(screenshots,name+'.png'),fullPage:name==='02_structure_projet'});
  console.log('CAPTURE',name);
}
async function evidence(name,file,title,lines) {
  const params=new URLSearchParams({title,...(file?{file}:{}),...(lines?{mode:'tail',lines:String(lines)}:{})});
  await page.goto('http://127.0.0.1:8090/scripts/evidence.html?'+params);
  await page.waitForFunction(()=>document.querySelector('#content').textContent!=='Chargement…');
  await shot(name);
}
async function writeJson(name,value) { await fs.writeFile(path.join(proofs,name+'.json'),JSON.stringify(value,null,2)); }
const cases = [
 ['07_all_comptes',`query {\n  allComptes {\n    id\n    solde\n    dateCreation\n    type\n  }\n}`],
 ['08_compte_by_id',`query {\n  compteById(id: 1) {\n    id\n    solde\n    dateCreation\n    type\n  }\n}`],
 ['09_requete_avec_variables',`query($id: ID) {\n  compteById(id: $id) {\n    id\n    type\n  }\n}`,{id:1}],
 ['10_save_compte',`mutation {\n  saveCompte(compte: {\n    solde: 1500.0,\n    dateCreation: "2024/11/18",\n    type: COURANT\n  }) {\n    id\n    solde\n    type\n  }\n}`],
 ['11_total_solde',`query {\n  totalSolde {\n    count\n    sum\n    average\n  }\n}`],
 ['12_exception_compte_introuvable',`query {\n  compteById(id: 99999) {\n    id\n    solde\n  }\n}`],
 ['13_ajout_depot',`mutation {\n  addTransaction(transaction: {\n    compteId: 1,\n    montant: 500.0,\n    date: "2024/11/18",\n    type: DEPOT\n  }) {\n    id\n    montant\n    type\n    compte { id solde }\n  }\n}`],
 ['14_ajout_retrait',`mutation {\n  addTransaction(transaction: {\n    compteId: 1,\n    montant: 200.0,\n    type: RETRAIT\n  }) {\n    id\n    montant\n    type\n    compte { id solde }\n  }\n}`],
 ['15_transactions_compte',`query {\n  compteTransactions(id: 1) {\n    id\n    montant\n    date\n    type\n  }\n}`],
 ['16_all_transactions',`query {\n  allTransactions {\n    id\n    montant\n    date\n    type\n    compte { id solde }\n  }\n}`],
 ['17_transaction_stats',`query {\n  transactionStats {\n    count\n    sumDepots\n    sumRetraits\n  }\n}`],
 ['18_erreur_solde_insuffisant',`mutation {\n  addTransaction(transaction: {\n    compteId: 1,\n    montant: 999999.0,\n    type: RETRAIT\n  }) {\n    id\n    montant\n    compte { id solde }\n  }\n}`],
];
try {
if(stage==='files') {
  await evidence('01_creation_projet','pom.xml','Création Maven : coordonnées, Java 21 et dépendances');
  await evidence('02_structure_projet',null,'Architecture du projet : fichiers sources réels');
  await evidence('03_configuration_application','src/main/resources/application.properties','Configuration réellement utilisée');
  await evidence('04_demarrage_spring_boot','livrables/preuves/application-startup.log','Démarrage réel du JAR Spring Boot');
  await evidence('21_tests_automatises','livrables/preuves/mvn-clean-test.log','mvn clean test : résultats réels',18);
  await evidence('22_build_success','livrables/preuves/mvn-clean-package.log','mvn clean package : JAR construit',22);
}
if(stage==='gql') {
  await page.goto('http://localhost:8082/graphiql',{waitUntil:'domcontentloaded'});
  await page.getByRole('button',{name:'Execute query (Ctrl-Enter)',exact:true}).waitFor({timeout:60000});
  await shot('06_interface_graphiql');
  for(const [name,query,variables] of cases) {
    const editor=page.locator('textarea[aria-label="Editor content"]').first();
    await paste(editor,query);
    if(variables) {
      await page.getByText('Variables',{exact:true}).click();
      const inputs=page.locator('textarea[aria-label="Editor content"]:visible');
      console.log('VARIABLE EDITORS',await inputs.count());
      const variableEditor=inputs.nth(1);
      await paste(variableEditor,JSON.stringify(variables,null,2));
    }
    const response=page.waitForResponse(r=>r.url().endsWith('/graphql') && r.request().method()==='POST' && !r.request().postData().includes('IntrospectionQuery'));
    await page.getByRole('button',{name:'Execute query (Ctrl-Enter)',exact:true}).click();
    const http=await response;
    const body=await http.json();
    console.log('POSTED',http.request().postData());
    if (body.errors && !['12_exception_compte_introuvable','18_erreur_solde_insuffisant'].includes(name))
      throw new Error(name+': '+JSON.stringify(body));
    await writeJson(name,{...http.request().postDataJSON(),status:http.status(),response:body});
    await page.waitForTimeout(500);
    await shot(name);
    console.log(name,JSON.stringify(body));
  }
}
if(stage==='h2-inspect') {
  await page.goto('http://localhost:8082/h2-console');
  console.log(await page.locator('input,button,select').evaluateAll(es=>es.map(e=>({tag:e.tagName,name:e.name,type:e.type,value:e.value,text:e.innerText}))));
  await page.screenshot({path:path.join(proofs,'h2-login-inspection.png')});
}
if(stage==='h2') {
  await page.goto('http://localhost:8082/h2-console');
  await page.locator('input[name="url"]').fill('jdbc:h2:mem:banque');
  await page.locator('input[name="user"]').fill('sa');
  await page.locator('input[name="password"]').fill('');
  await page.locator('input[type="submit"]').click();
  await page.waitForTimeout(1000);
  console.log('FRAMES',page.frames().map(f=>({name:f.name(),url:f.url()})));
  for(const frame of page.frames()) {
    console.log('FRAME',frame.name(),await frame.locator('textarea,input,button').evaluateAll(es=>es.map(e=>({tag:e.tagName,name:e.name,type:e.type,value:e.value,text:e.innerText}))).catch(()=>[]));
  }
  const queryFrame=page.frame({name:'h2query'});
  async function sql(name,statement) {
    await queryFrame.locator('textarea[name="sql"]:visible').fill(statement);
    await queryFrame.locator('input[value="Run"]').click();
    await page.waitForTimeout(600);
    const result=await page.frame({name:'h2result'}).locator('body').innerText();
    if(result.includes('Exception')||result.includes('Syntax error'))throw new Error(result);
    await fs.writeFile(path.join(proofs,name+'.txt'),statement+'\n\n'+result);
    await shot(name);
    console.log('SQL',name,result);
  }
  await sql('05_connexion_h2',"SELECT CURRENT_USER AS UTILISATEUR, DATABASE() AS BASE;\nSELECT TABLE_NAME FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = 'PUBLIC';");
  await sql('19_table_comptes_h2','SELECT * FROM COMPTES ORDER BY ID;\nSELECT COUNT(*) AS NB_COMPTES, SUM(SOLDE) AS TOTAL_SOLDE FROM COMPTES;');
  await sql('20_table_transactions_h2','SELECT T.ID, T.MONTANT, T.DATE_OPERATION, T.TYPE, T.COMPTE_ID, C.SOLDE\nFROM TRANSACTIONS T JOIN COMPTES C ON C.ID = T.COMPTE_ID ORDER BY T.ID;\nSELECT TYPE, COUNT(*) AS NB, SUM(MONTANT) AS TOTAL FROM TRANSACTIONS GROUP BY TYPE;');
}
} finally { await browser.close(); }
