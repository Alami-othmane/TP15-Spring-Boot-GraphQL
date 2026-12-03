import fs from 'node:fs/promises';
import assert from 'node:assert/strict';
const results=[];
async function run(name,query,verify,variables={}) {
  const response=await fetch('http://localhost:8082/graphql',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({query,variables})});
  assert.equal(response.status,200);
  const body=await response.json();
  verify(body);
  results.push({name,passed:true,query,variables,status:response.status,body});
  console.log('PASS',name);
  return body;
}
function error(message,classification='BAD_REQUEST') {
  return body=>{assert.equal(body.errors.length,1);assert.ok(body.errors[0].message.includes(message));assert.equal(body.errors[0].extensions.classification,classification);};
}
const snapshotQuery='{allComptes{id solde dateCreation type} allTransactions{id montant date type compte{id}} totalSolde{count sum average} transactionStats{count sumDepots sumRetraits}}';
const before=await run('État avant opérations refusées',snapshotQuery,b=>{assert.equal(b.data.transactionStats.count,2);assert.equal(b.data.totalSolde.sum,9800)});
const rejected=[
 ['Retrait supérieur au solde','mutation{addTransaction(transaction:{compteId:1,montant:999999,type:RETRAIT}){id}}',error('Solde insuffisant')],
 ['Compte inexistant','mutation{addTransaction(transaction:{compteId:99999,montant:1,type:DEPOT}){id}}',error('Compte 99999 not found','NOT_FOUND')],
 ['Montant négatif','mutation{addTransaction(transaction:{compteId:1,montant:-1,type:DEPOT}){id}}',error('strictement positif')],
 ['Montant nul','mutation{addTransaction(transaction:{compteId:1,montant:0,type:RETRAIT}){id}}',error('strictement positif')],
 ['Date invalide','mutation{addTransaction(transaction:{compteId:1,montant:1,type:DEPOT,date:"2024-02-30"}){id}}',error('Date invalide')],
 ['Solde initial invalide','mutation{saveCompte(compte:{solde:-1,type:COURANT}){id}}',error('Solde initial invalide')],
 ['Argument compte absent','mutation{saveCompte{id}}',error('compte est obligatoire')],
 ['Deux arguments de transaction','mutation{addTransaction(transaction:{compteId:1,montant:1,type:DEPOT},transactionRequest:{compteId:1,montant:1,type:DEPOT}){id}}',error('exactement un argument')],
 ['Aucun argument de transaction','mutation{addTransaction{id}}',error('exactement un argument')],
 ['Protection historique','mutation{deleteCompte(id:1)}',error('historique')],
 ['Type de transaction invalide','mutation{addTransaction(transaction:{compteId:1,montant:1,type:VIREMENT}){id}}',error('VIREMENT','ValidationError')],
 ['Montant obligatoire absent','mutation{addTransaction(transaction:{compteId:1,type:DEPOT}){id}}',error('montant','ValidationError')],
];
for(const args of rejected) await run(...args);
await run('Atomicité des refus : état intégral inchangé',snapshotQuery,b=>assert.deepEqual(b,before));
await run('Filtre de comptes COURANT','{findCompteByType(type:COURANT){id type}}',b=>{assert.equal(b.data.findCompteByType.length,3);assert.ok(b.data.findCompteByType.every(c=>c.type==='COURANT'))});
const today=new Intl.DateTimeFormat('en-CA',{timeZone:'Africa/Casablanca',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());
const created=await run('Création sans date (contrat React)','mutation{saveCompte(compte:{solde:100,type:EPARGNE}){id dateCreation solde}}',b=>{assert.equal(b.data.saveCompte.dateCreation,today);assert.equal(b.data.saveCompte.solde,100)});
const id=created.data.saveCompte.id;
await run('Suppression compte sans transaction',`mutation{deleteCompte(id:${id})}`,b=>assert.equal(b.data.deleteCompte,true));
await run('Argument transactionRequest React et date omise','mutation{addTransaction(transactionRequest:{compteId:1,montant:50,type:DEPOT}){id date montant compte{id solde}}}',b=>{assert.equal(b.data.addTransaction.compte.solde,2350);assert.equal(b.data.addTransaction.date,today)});
await run('Cohérence finale des soldes et statistiques',snapshotQuery,b=>{
 assert.equal(b.data.allComptes.length,4);assert.equal(b.data.allTransactions.length,3);
 assert.deepEqual(b.data.totalSolde,{count:4,sum:9850,average:2462.5});
 assert.deepEqual(b.data.transactionStats,{count:3,sumDepots:550,sumRetraits:200});
});
const cors=await fetch('http://localhost:8082/graphql',{method:'OPTIONS',headers:{Origin:'http://localhost:3000','Access-Control-Request-Method':'POST','Access-Control-Request-Headers':'content-type'}});
assert.equal(cors.status,200);assert.equal(cors.headers.get('access-control-allow-origin'),'http://localhost:3000');
results.push({name:'Prévol CORS depuis localhost:3000',passed:true,status:cors.status,headers:Object.fromEntries(cors.headers)});
await fs.writeFile(new URL('../livrables/preuves/http-verification.json',import.meta.url),JSON.stringify({date:today,passed:results.length,failed:0,results},null,2));
console.log('TOTAL',results.length,'PASS');
