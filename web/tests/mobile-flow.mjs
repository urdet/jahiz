import assert from 'node:assert/strict';
import {chromium} from '@playwright/test';

const {JAHIZ_MOBILE_URL: mobile, JAHIZ_TEST_URL: workspace, JAHIZ_PLATFORM_QA_DISPOSABLE: disposable} = process.env;
if (!mobile || !workspace || disposable !== '1') {
  throw Error('Select a Flutter web build and its disposable staff/API deployment explicitly.');
}
const browser = await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']});
try {
  const page = await browser.newPage({viewport:{width:390,height:844}});
  const email = 'pilgrim-' + Date.now() + '@example.test';
  const password = 'Synthetic-Flow-2026!';
  const enrollment = await page.request.post(workspace + '/api/enrollment/register',{data:{
    name:'حاج اختبار',age:67,city:'الرباط',email,password,consent:true,
    intake:{objectives:'مثال اصطناعي',mobility:'مثال اصطناعي',health_declarations:'مثال اصطناعي',source_note:'اختبار واجهة اصطناعي'}
  }});
  assert.equal(enrollment.status(),200);
  const {pilgrim_id:id}=await enrollment.json();
  await page.goto(mobile);
  await page.locator('flt-semantics-placeholder').evaluate(node=>node.click());
  await page.getByRole('button',{name:'دخول إلى حسابي',exact:true}).click();
  await page.getByRole('textbox',{name:'البريد الإلكتروني'}).fill(email);
  await page.getByRole('textbox',{name:'كلمة السر'}).fill(password);
  const overview = page.waitForResponse(response=>response.url().endsWith('/platform/mobile/'+id+'/overview') && response.ok());
  await page.getByRole('button',{name:'دخول',exact:true}).click();
  const current = await (await overview).json();
  assert.equal(current.id,id);
  assert.equal(current.consent,true);
  assert.equal(current.safety.demo_only,true);
  await page.getByText('اليوم',{exact:true}).first().waitFor();
  console.log('Flutter sign-in and scoped Today overview passed.');
} finally { await browser.close(); }
