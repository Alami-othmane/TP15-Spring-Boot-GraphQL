const { chromium } = require('../../.tools/node_modules/playwright');
(async () => {
 const browser = await chromium.launch({channel:'chrome', headless:true});
 const page = await browser.newPage({viewport:{width:1600,height:1000}});
 page.on('pageerror', e=>console.log('PAGE ERROR',e.message));
 await page.goto('http://localhost:8082/graphiql');
 await page.waitForTimeout(20000);
 console.log(await page.locator('body').innerText());
 console.log(await page.locator('textarea,button,input').evaluateAll(es=>es.map(e=>({tag:e.tagName,role:e.getAttribute('role'),label:e.getAttribute('aria-label'),title:e.title,name:e.name,cls:e.className})).slice(0,40)));
 await page.screenshot({path:'livrables/preuves/graphiql-inspection.png'});
 await browser.close();
})().catch(e=>{console.error(e);process.exit(1)});
