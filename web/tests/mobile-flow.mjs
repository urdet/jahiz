import assert from 'node:assert/strict';
import {chromium} from '@playwright/test';
const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:430,height:932}});
page.setDefaultTimeout(25000);
const errors=[];page.on('pageerror',e=>errors.push(e.message));
try{
 await page.goto(process.env.JAHIZ_MOBILE_URL||'http://localhost:8081');
 console.log('Flutter chargé');
 await page.locator('flt-semantics-placeholder').waitFor({state:'attached'});
 await page.locator('flt-semantics-placeholder').evaluate(el=>el.click());
 console.log('Accessibilité activée');
 await page.getByRole('button',{name:'ندخل للتجربة',exact:true}).click({timeout:30000});
 console.log('Connexion envoyée');
 await page.getByRole('button',{name:/موافق، نبدا|نشوف الحصة ديالي|نشوف التنبيه/}).first().waitFor({timeout:30000});
 if(await page.getByRole('button',{name:'موافق، نبدا',exact:true}).count())await page.getByRole('button',{name:'موافق، نبدا',exact:true}).click();
 console.log('Consentement accepté');
 if(await page.getByRole('button',{name:'نشوف التنبيه',exact:true}).count()){
  await page.getByRole('button',{name:'نشوف التنبيه',exact:true}).click();
  console.log('Reprise du scénario : déclaration R4 déjà enregistrée, poursuite du suivi.');
 }else{
 await page.getByRole('button',{name:'نشوف الحصة ديالي',exact:true}).click();
 await page.getByRole('button',{name:'ساليت المحاكاة',exact:true}).click();
 await page.getByRole('button',{name:'نكمل',exact:true}).click();
 for(let i=0;i<4;i++)await page.getByRole('button',{name:/زيد شحال الوجع/}).click();
 await page.getByRole('button',{name:'نسجل الحالة ديالي',exact:true}).click();
 }
 await page.getByRole('button',{name:'نطلب المؤطر',exact:true}).waitFor({timeout:30000});
 console.log('Arrêt affiché sur Flutter');
 const dashboard=await browser.newPage({viewport:{width:1440,height:1000}});
 await dashboard.goto(process.env.JAHIZ_TEST_URL||'http://127.0.0.1:8080');
 await dashboard.getByRole('button',{name:'Se connecter',exact:true}).click();
 await dashboard.getByRole('heading',{name:'Votre attention fait la différence'}).waitFor();
 await dashboard.getByRole('button',{name:/Alertes & suivi/}).first().click();
 const row=dashboard.locator('.full-alert').filter({hasText:'Ahmed El Fassi'});
 assert.match(await row.innerText(),/NRS 4\/10/);
 await row.getByRole('button',{name:'Prendre en charge'}).click();
 await dashboard.getByLabel('Intervention réalisée').fill('Scénario Flutter : contact effectué, orientation vers le référent, exercice maintenu suspendu.');
 await dashboard.getByLabel('Suite donnée').selectOption('referred');
 await dashboard.getByRole('button',{name:'Enregistrer l’intervention'}).click();
 await dashboard.getByText('Intervention enregistrée.',{exact:true}).waitFor();
 assert.deepEqual(errors,[]);
 console.log('PASS Flutter UI → consent → session → RPE/NRS 4 → R4 → dashboard → intervention.');
 await dashboard.screenshot({path:'../docs/intervention-flutter.png',timeout:60000}).catch(()=>console.log('Capture facultative indisponible.'));
}finally{await browser.close();}
