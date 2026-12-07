import {chromium} from '@playwright/test';
import {mkdir} from 'node:fs/promises';

const url=process.env.JAHIZ_MOBILE_URL;
if (!url) throw Error('Set JAHIZ_MOBILE_URL to the selected Flutter web server.');
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']});
try {
  const page=await browser.newPage({viewport:{width:390,height:844}});
  await page.goto(url);
  await page.locator('flt-semantics-placeholder').evaluate(node=>node.click(),{timeout:30000});
  await page.getByRole('button',{name:'دخول إلى حسابي'}).waitFor();
  await mkdir('test-results/mobile',{recursive:true});
  await page.screenshot({path:'test-results/mobile/welcome.png'});
  console.log(await page.locator('body').ariaSnapshot());
} finally { await browser.close(); }
