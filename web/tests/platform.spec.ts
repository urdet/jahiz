import {selectValue} from './select-option';
import {test,expect} from '@playwright/test';
import type {APIRequestContext,Page} from '@playwright/test';
import {mkdir} from 'node:fs/promises';

// Writes are permitted only against the lead's explicitly selected disposable stack.
const enabled=process.env.JAHIZ_PLATFORM_QA_DISPOSABLE==='1'&&!!process.env.JAHIZ_TEST_URL;
const suffix=`${Date.now()}`;
const shotRoot='../.impeccable/review/final';
const password='Jahiz-Demo-2026!';
let adminToken='',supervisorToken='',otherToken='';
let exercise:any,template:any,questionnaire:any,initial:any,final:any,category:any,pilgrimId=0,pilgrimToken='';
const names={exercise:`تمرين تحقق ${suffix}`,template:`قالب تحقق ${suffix}`,questionnaire:`استبيان تحقق ${suffix}`,initial:`تقييم أولي تحقق ${suffix}`,final:`تقييم نهائي تحقق ${suffix}`,category:`فئة تحقق ${suffix}`,program:`برنامج فردي تحقق ${suffix}`,pilgrim:`حاج تحقق ${suffix}`};

async function call(request:APIRequestContext,path:string,token=adminToken,method='GET',data?:unknown){
 const response=await request.fetch(`/api${path}`,{method,headers:token?{Authorization:`Bearer ${token}`}:{},...(data!==undefined?{data}:{})});
 expect(response.ok(),`${method} ${path}: ${response.status()} ${await response.text()}`).toBeTruthy();
 return response.json();
}
async function auth(request:APIRequestContext,email:string){return (await call(request,'/auth/login','','POST',{email,password})).access_token as string}
async function login(page:Page,email='admin@jahiz.example'){
 await page.goto('/#login');
 await page.locator('input[type=email]').fill(email);
 await page.locator('input[type=password]').fill(password);
 await page.getByRole('button',{name:/^(تسجيل الدخول|الدخول|Se connecter|Sign in)$/}).click();
 await expect(page.locator('.jahiz.jz-workspace')).toBeVisible();
 await expect(page.locator('main h1')).toBeVisible();
}
async function route(page:Page,path:string){
 await page.evaluate(value=>{window.location.hash=value},path);
 await expect(page.locator('main h1')).toBeVisible();
 await page.waitForTimeout(300);
 await expect(page.locator('main [role=status]').filter({hasText:/جار/})).toHaveCount(0);
}
async function noOverflow(page:Page){expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1)).toBe(true)}
async function screenshot(page:Page,name:string,width=1440){
 await page.setViewportSize({width,height:1000});
 await page.evaluate(()=>document.fonts.ready);
 await page.evaluate(()=>window.scrollTo(0,0));
 await page.waitForTimeout(150);
 await noOverflow(page);
 await page.screenshot({path:`${shotRoot}/${name}-${width}.png`,fullPage:true});
}

test.describe('complete platform against disposable real API',()=>{
 test.skip(!enabled,'Set JAHIZ_TEST_URL and JAHIZ_PLATFORM_QA_DISPOSABLE=1 for an explicitly disposable backend.');
 test.describe.configure({mode:'serial'});
 test.setTimeout(180000);
 test.use({actionTimeout:15000});
 test.beforeAll(async({request})=>{
  const host=new URL(process.env.JAHIZ_TEST_URL!).hostname;
  expect(['127.0.0.1','localhost','[::1]']).toContain(host);
  await mkdir(shotRoot,{recursive:true});
  [adminToken,supervisorToken,otherToken]=await Promise.all([auth(request,'admin@jahiz.example'),auth(request,'encadrant@jahiz.example'),auth(request,'encadrant2@jahiz.example')]);
  const registration=await call(request,'/enrollment/register','','POST',{name:names.pilgrim,email:`platform-qa-${suffix}@example.test`,password,age:65,city:'الرباط',consent:true,intake:{objectives:'بيانات اصطناعية للتحقق من الرحلة',mobility:'تصريح اختباري',health_declarations:'بيانات اصطناعية فقط',source_note:'إدخال آلي في قاعدة اختبار مؤقتة'}});
  pilgrimId=registration.pilgrim_id;pilgrimToken=registration.access_token;
  await call(request,'/platform/assignments',adminToken,'POST',{pilgrim_id:pilgrimId,supervisor_id:2});
  exercise=await call(request,'/platform/library/exercises',adminToken,'POST',{name:names.exercise,definition:{description:'تعريف اصطناعي لاستخدام اختبارات البرنامج',instructions:'سجّل القيمة الاختبارية فقط',measurements:[{key:'distance',label:'المسافة الاختبارية',type:'number',unit:'متر',required:true,mode:'entered'}]},validation_status:'pending'});
  await call(request,`/platform/library/exercises/${exercise.id}/approve`,supervisorToken,'POST',{note:'اعتماد محتوى اصطناعي داخل قاعدة اختبار مؤقتة فقط'});
  exercise=(await call(request,'/platform/library/exercises')).items.find((row:any)=>row.id===exercise.id);
  const definition={days:Array.from({length:14},(_,index)=>({day:index+1,sessions:index===0?[{key:'session_qa',name:'حصة التحقق',time:'09:00',exercises:[{exercise_version_id:exercise.current_version_id,parameters:{},rest_seconds:0,instructions:'وصفة اصطناعية للتحقق'}]}]:[]}))};
  template=await call(request,'/platform/library/templates',adminToken,'POST',{name:names.template,definition,validation_status:'pending'});
  questionnaire=await call(request,'/platform/library/questionnaires',adminToken,'POST',{name:names.questionnaire,definition:{active:true,questions:[{key:'travel_note',label:'ملاحظة السفر الاختبارية',type:'text',required:true,active:true}]},validation_status:'pending'});
  const assessment={phase:'initial',items:[{key:'walking',exercise_version_id:exercise.current_version_id,instructions:'قياس اصطناعي للمقارنة',rest_seconds:0,parameters:{},measurements:exercise.definition.measurements}]};
  initial=await call(request,'/platform/library/assessments',adminToken,'POST',{name:names.initial,definition:assessment,validation_status:'pending'});
  final=await call(request,'/platform/library/assessments',adminToken,'POST',{name:names.final,definition:{...assessment,phase:'final'},validation_status:'pending'});
  initial=await call(request,`/platform/library/assessments/${initial.id}/approve`,supervisorToken,'POST',{note:'اعتماد تعريف اختبار اصطناعي دون استخدامه لتقييم حقيقي'});
  final=await call(request,`/platform/library/assessments/${final.id}/approve`,supervisorToken,'POST',{note:'اعتماد تعريف اختبار اصطناعي دون استخدامه لتقييم حقيقي'});
  category=await call(request,'/platform/library/categories',adminToken,'POST',{name:names.category,definition:{description:'فئة بيانات اصطناعية دون حدود صحية',criteria:[],default_template_id:template.id},validation_status:'pending'});
  await call(request,`/platform/library/categories/${category.id}/approve`,supervisorToken,'POST',{note:'فئة اختبار اصطناعية لا تتضمن أي حدود أهلية صحية'});
 });

 test('admin destinations render real data with responsive RTL and no console failures',async({page})=>{
  const errors:string[]=[];page.on('pageerror',error=>errors.push(error.message));page.on('console',message=>{if(message.type()==='error')errors.push(`${message.text()} @ ${message.location().url}`)});
  await login(page);
  await expect(page.locator('.jahiz.jz-workspace')).toHaveAttribute('dir','rtl');
  await expect(page.locator('.jz-primary-nav')).toBeVisible();
  await expect(page.locator('.sidebar')).toHaveCount(0);
  for(const path of ['dashboard','pilgrims','supervisors','exercises','questionnaires','assessments','categories','templates','programs','sessions','alerts','messages','reports','settings','cohorts','rules','audit']){
   await route(page,path);
   await expect(page.locator('main h1')).not.toBeEmpty();
   await expect(page.locator('main .jz-error')).toHaveCount(0);
   if(path==='programs'){
    await page.getByRole('link',{name:'انتقل إلى المحتوى',exact:true}).focus();
    await page.keyboard.press('Enter');
    await expect(page).toHaveURL(/#programs$/);
    await expect(page.locator('#jz-main')).toBeFocused();
   }
   if(path==='settings'){
    const dispatched=page.waitForResponse(response=>response.url().endsWith('/api/platform/reminders/dispatch')&&response.request().method()==='POST');
    await page.getByRole('button',{name:'تشغيل تذكيرات اليوم',exact:true}).click();
    const response=await dispatched;
    expect(response.ok()).toBeTruthy();
    const result=await response.json();
    await expect(page.locator('.jz-notice[role=status]')).toContainText(result.enabled?'تذكير للحصص المستحقة':'تذكيرات الحصص معطّلة');
   }
   await screenshot(page,`admin-${path}`);
  }
  await route(page,'dashboard');
  await screenshot(page,'admin-dashboard',1024);
  await screenshot(page,'admin-dashboard',390);
  await page.getByRole('button',{name:'فتح القائمة',exact:true}).click();
  await expect(page.locator('.jz-mobile-nav')).toBeVisible();
  await page.keyboard.press('Escape');
  await expect(page.getByRole('button',{name:'فتح القائمة',exact:true})).toBeFocused();
  await expect(page.locator('.jz-mobile-nav')).toHaveCount(0);
  for(const path of ['pilgrims','exercises','programs','alerts','messages']){await route(page,path);await screenshot(page,`admin-${path}`,390)}
  expect(errors).toEqual([]);
 });

 test('administrator creates, edits and safely deactivates a supervisor',async({page,request})=>{
  await login(page);await route(page,'supervisors');
  const name=`مشرف تحقق ${suffix}`,email=`supervisor-qa-${suffix}@example.test`;
  await page.getByRole('button',{name:'إضافة مشرف',exact:true}).click();
  await page.getByLabel('اسم المشرف',{exact:true}).fill(name);
  await page.getByLabel('البريد الإلكتروني',{exact:true}).fill(email);
  await page.getByLabel('كلمة المرور (١٢ محرفاً على الأقل)',{exact:true}).fill(password);
  await page.getByRole('button',{name:'حفظ الحساب',exact:true}).click();
  await expect(page.locator('.jz-notice[role=status]')).toContainText('حُفظ حساب المشرف');
  let record=(await call(request,'/platform/supervisors')).items.find((row:any)=>row.email===email);
  expect(record.capacity).toBe(49);expect(record.clinical_authority).toBe(false);
  const row=page.getByRole('row').filter({hasText:email});
  await row.getByRole('button',{name:'تعديل',exact:true}).click();
  await page.getByLabel('اسم المشرف',{exact:true}).fill(`${name} معدل`);
  await page.getByRole('button',{name:'حفظ الحساب',exact:true}).click();
  await expect(row).toContainText(`${name} معدل`);
  page.once('dialog',dialog=>dialog.accept());
  await row.getByRole('button',{name:'إيقاف الحساب',exact:true}).click();
  await expect(row.getByRole('button',{name:'تفعيل الحساب',exact:true})).toBeVisible();
  record=(await call(request,'/platform/supervisors')).items.find((item:any)=>item.id===record.id);
  expect(record.active).toBe(false);expect(record.assigned).toBeLessThanOrEqual(49);
 });

 test('admin can create and version an exercise, configure a questionnaire and assessment',async({page,request})=>{
  await login(page);await route(page,'exercises');
  const name=`تمرين من المتصفح ${suffix}`;
  await page.getByRole('button',{name:'إضافة تمرين',exact:true}).click();
  await page.getByRole('textbox',{name:/^اسم التمرين بالعربية/}).fill(name);
  await page.getByRole('tab',{name:'القياسات',exact:true}).click();
  await page.getByRole('button',{name:'إضافة قياس',exact:true}).click();
  await page.getByLabel('اسم القياس',{exact:true}).fill('عدد اختباري');
  await page.getByText('خيارات متقدمة · المعرّف وحدود الإدخال',{exact:true}).click();
  await page.getByRole('textbox',{name:/^المعرّف الثابت/}).fill('test_count');
  await page.getByLabel('الوحدة',{exact:true}).fill('تكرار');
  await page.getByRole('tab',{name:'المراجعة',exact:true}).click();
  await page.getByRole('button',{name:'حفظ إصدار جديد',exact:true}).click();
  await expect(page.locator('.jz-notice[role=status]')).toContainText('حُفظ إصدار جديد');
  let item=(await call(request,'/platform/library/exercises')).items.find((row:any)=>row.name===name);
  expect(item.current_version).toBe(1);
  const row=page.getByRole('row').filter({hasText:name});
  await row.getByRole('button',{name:'تعديل',exact:true}).click();
  await page.getByRole('textbox',{name:/^اسم التمرين بالعربية/}).fill(`${name} معدل`);
  await page.getByRole('tab',{name:'المراجعة',exact:true}).click();
  await page.getByRole('button',{name:'حفظ إصدار جديد',exact:true}).click();
  await expect(page.locator('.jz-notice[role=status]')).toContainText('حُفظ إصدار جديد');
  const history=await call(request,`/platform/library/exercises/${item.id}/versions`);
  expect(history.items).toHaveLength(2);expect(history.items.some((v:any)=>v.name===name)).toBe(true);
  await route(page,'questionnaires');
  await page.getByRole('button',{name:'إضافة استبيان',exact:true}).click();
  await page.getByLabel('اسم استبيان بالعربية',{exact:true}).fill(`استبيان من المتصفح ${suffix}`);
  await page.getByRole('button',{name:'إضافة سؤال',exact:true}).click();
  await page.getByLabel('نص السؤال',{exact:true}).fill('ملاحظة إضافية عن السفر؟');
  await page.getByLabel('المعرّف الثابت',{exact:true}).fill('travel_extra');
  await page.getByRole('button',{name:'حفظ إصدار جديد',exact:true}).click();
  await expect(page.locator('.jz-notice[role=status]')).toContainText('حُفظ إصدار جديد');
  await route(page,'assessments');
  await page.getByRole('button',{name:'إضافة تقييم',exact:true}).click();
  await page.getByLabel('اسم تقييم بالعربية',{exact:true}).fill(`تقييم من المتصفح ${suffix}`);
  await page.getByRole('button',{name:'إضافة تمرين للتقييم',exact:true}).click();
  await selectValue(page.getByRole('combobox',{name:'التمرين',exact:true}),String(exercise.current_version_id));
  await page.getByRole('button',{name:'حفظ إصدار جديد',exact:true}).click();
  await expect(page.locator('.jz-notice[role=status]')).toContainText('حُفظ إصدار جديد');
 });

 test('supervisor profile saves responses, reviewed assessment, category and compatible outcomes',async({page,request})=>{
  await login(page,'encadrant@jahiz.example');
  await route(page,`pilgrims/${pilgrimId}`);
  await expect(page.getByRole('heading',{name:names.pilgrim,exact:true})).toBeVisible();
  await page.getByRole('button',{name:'تسجيل إجابات',exact:true}).click();
  await selectValue(page.getByRole('dialog').getByRole('combobox',{name:'الاستبيان',exact:true}),String(questionnaire.id));
  await page.getByRole('dialog').getByLabel('ملاحظة السفر الاختبارية',{exact:false}).fill('إجابة اختبارية محفوظة مع إصدار الاستبيان');
  await page.getByRole('dialog').getByRole('button',{name:'حفظ البيانات',exact:true}).click();
  await expect(page.getByRole('dialog')).toHaveCount(0);
  for(const [item,value] of [[initial,100],[final,120]] as const){
   await call(request,`/platform/pilgrims/${pilgrimId}/assessments`,supervisorToken,'POST',{assessment_version_id:item.current_version_id,phase:item.definition.phase,cycle:1,results:{walking:{distance:value}},observations:'نتيجة اصطناعية للتحقق من المقارنة'});
  }
  await page.reload();
  await page.getByRole('button',{name:'مراجعة التصنيف',exact:true}).click();
  await selectValue(page.getByRole('dialog').getByRole('combobox',{name:'التصنيف',exact:true}),String(category.id));
  await page.getByRole('dialog').getByLabel('مبرر القرار',{exact:true}).fill('اختيار فئة اصطناعية بعد مراجعة سجل الاختبار');
  await page.getByRole('dialog').getByRole('button',{name:'حفظ البيانات',exact:true}).click();
  await expect(page.getByRole('dialog')).toHaveCount(0);
  const result=await call(request,`/platform/pilgrims/${pilgrimId}/comparison`,supervisorToken);
  expect(result.comparable.find((row:any)=>row.key==='walking.distance').change).toBe(20);
  await screenshot(page,'supervisor-profile');
 });

 test('individual 14-day editor copies sessions and leaves the source template unchanged',async({page,request})=>{
  await login(page,'encadrant@jahiz.example');
  const before=(await call(request,'/platform/library/templates',supervisorToken)).items.find((row:any)=>row.id===template.id);
  await route(page,`programs/new/${pilgrimId}`);
  await page.getByLabel('اسم البرنامج',{exact:true}).fill(names.program);
  await page.getByLabel('تاريخ البداية',{exact:true}).fill(new Date().toISOString().slice(0,10));
  await page.getByRole('button',{name:`استخدام قالب التصنيف: ${names.template}`,exact:true}).click();
  await expect(page.getByRole('combobox',{name:'البدء من قالب (اختياري)',exact:true})).toHaveValue(String(template.current_version_id));
  await expect(page.getByLabel('اسم الحصة',{exact:true})).toHaveValue('حصة التحقق');
  await page.getByLabel('اسم البرنامج',{exact:true}).fill(names.program);
  await expect(page.getByRole('group',{name:'أيام برنامج التحضير'}).getByRole('button')).toHaveCount(14);
  await page.getByLabel('اسم الحصة',{exact:true}).fill('حصة فردية معدلة');
  await selectValue(page.getByRole('combobox',{name:'النسخ إلى اليوم',exact:true}),'2');
  await page.getByRole('button',{name:'نسخ حصص اليوم',exact:true}).click();
  await page.getByRole('group',{name:'أيام برنامج التحضير'}).getByRole('button').nth(1).click();
  await expect(page.getByLabel('اسم الحصة',{exact:true})).toHaveValue('حصة فردية معدلة');
  await screenshot(page,'supervisor-program-editor');
  await screenshot(page,'supervisor-program-editor',390);
  await page.getByRole('button',{name:'حفظ المسودة',exact:true}).click();
  await expect(page).toHaveURL(/#programs\/edit\/\d+$/);
  const after=(await call(request,'/platform/library/templates',supervisorToken)).items.find((row:any)=>row.id===template.id);
  expect(after.definition).toEqual(before.definition);expect(after.current_version).toBe(before.current_version);
  const program=(await call(request,'/platform/programs',supervisorToken)).items.find((row:any)=>row.name===names.program);
  expect(program.definition.days).toHaveLength(14);expect(program.definition.days[1].sessions[0].name).toBe('حصة فردية معدلة');
  await page.getByRole('button',{name:'حفظ وتفعيل البرنامج',exact:true}).click();
  await expect(page.locator('.jz-notice[role=status]')).toContainText('فُعّل البرنامج');
 });

 test('zero pain report, alert lifecycle and scoped conversation persist',async({page,request})=>{
  await login(page,'encadrant@jahiz.example');await route(page,'sessions');
  const row=page.getByRole('row').filter({hasText:names.pilgrim}).first();
  await row.getByRole('button',{name:'تقرير مُبلّغ',exact:true}).click();
  const dialog=page.getByRole('dialog');
  await selectValue(dialog.getByRole('combobox',{name:'الحالة البدنية',exact:true}),'bad');
  await dialog.getByLabel('الجهد من 0 إلى 10',{exact:true}).fill('3');
  await dialog.getByLabel('الألم من 0 إلى 10 (0 دون ألم)',{exact:true}).fill('0');
  await dialog.getByLabel('زمن الأداء بالثواني',{exact:true}).fill('60');
  await dialog.getByLabel(/المسافة الاختبارية/).fill('100');
  await dialog.getByRole('button',{name:'حفظ المتابعة',exact:true}).click();
  await expect(page.getByRole('dialog')).toHaveCount(0);
  await expect(page.locator('.jz-notice[role=status]')).toContainText('سُجّلت المتابعة');
  const sessions=(await call(request,`/platform/sessions?pilgrim_id=${pilgrimId}`,supervisorToken)).items;
  expect(sessions.find((s:any)=>s.report)?.report.pain).toBe(0);
  let alert=(await call(request,'/platform/alerts',supervisorToken)).items.find((a:any)=>a.pilgrim_id===pilgrimId&&a.rule==='REPORT');
  expect(alert).toBeTruthy();
  await route(page,'alerts');
  for(const [action,note] of [['acknowledge','استلام الحالة الاصطناعية ومراجعة التقرير'],['escalate','تصعيد الحالة الاصطناعية إلى المسؤول'],['resolve','توثيق إتمام متابعة الحالة الاصطناعية']] as const){
   const card=page.locator('.jz-alert-case').filter({hasText:names.pilgrim}).first();
   await card.getByRole('button',{name:/^متابعة تنبيه/}).click();
   await selectValue(page.getByRole('dialog').getByRole('combobox',{name:'الإجراء',exact:true}),action);
   await page.getByRole('dialog').getByLabel('ملاحظة المتابعة',{exact:true}).fill(note);
   await page.getByRole('dialog').getByRole('button',{name:'حفظ الإجراء',exact:true}).click();
   await expect(page.getByRole('dialog')).toHaveCount(0);
   await expect(page.locator('.jz-notice[role=status]')).toContainText('سُجّلت المتابعة');
  }
  alert=(await call(request,'/platform/alerts',supervisorToken)).items.find((a:any)=>a.id===alert.id);
  expect(alert.lifecycle_status).toBe('resolved');
  expect(alert.events.map((event:any)=>event.action)).toEqual(['acknowledge','escalate','resolve']);
  await call(request,`/mobile/${pilgrimId}/danger`,pilgrimToken,'POST',{signs:['dizziness']});
  expect((await call(request,`/platform/pilgrims/${pilgrimId}`,supervisorToken)).pilgrim.suspended).toBe(true);
  const critical=(await call(request,'/platform/alerts',supervisorToken)).items.find((a:any)=>a.pilgrim_id===pilgrimId&&a.priority==='critical'&&a.status==='open');
  expect(critical).toBeTruthy();
  await call(request,`/platform/alerts/${critical.id}/actions`,supervisorToken,'POST',{action:'resolve',note:'متابعة اصطناعية؛ الإغلاق لا يزيل تعليق النشاط'});
  expect((await call(request,`/platform/pilgrims/${pilgrimId}`,supervisorToken)).pilgrim.suspended).toBe(true);
  await route(page,`messages/${pilgrimId}`);
  const message=`متابعة من المشرف ${suffix}`;
  await page.getByLabel('رسالتك',{exact:true}).fill(message);
  await page.getByRole('button',{name:'إرسال الرسالة',exact:true}).click();
  await expect(page.locator('.jz-message-thread')).toContainText(message);
  expect((await call(request,`/platform/mobile/${pilgrimId}/messages`,pilgrimToken)).items.some((m:any)=>m.body===message)).toBe(true);
  const reply=`رد الحاج الاصطناعي ${suffix}`;
  await call(request,`/platform/mobile/${pilgrimId}/messages`,pilgrimToken,'POST',{body:reply});
  await route(page,'dashboard');await route(page,`messages/${pilgrimId}`);
  await expect(page.locator('.jz-message-thread')).toContainText(reply);
  await screenshot(page,'supervisor-messages');await screenshot(page,'supervisor-messages',390);
 });

 test('same-tab principal changes clear admin content and enforce direct API scope',async({page,request})=>{
  await login(page);await route(page,'supervisors');
  await expect(page.getByRole('heading',{name:'المشرفون وتوزيع الحجاج',exact:true})).toBeVisible();
  await page.getByRole('button',{name:'تسجيل الخروج',exact:true}).click();
  await expect(page.locator('.jz-workspace')).toHaveCount(0);
  await login(page,'encadrant2@jahiz.example');
  await expect(page.getByRole('heading',{name:'المشرفون وتوزيع الحجاج',exact:true})).toHaveCount(0);
  await route(page,'pilgrims');
  await expect(page.getByText(names.pilgrim,{exact:true})).toHaveCount(0);
  const forbidden=await request.get(`/api/platform/pilgrims/${pilgrimId}`,{headers:{Authorization:`Bearer ${otherToken}`}});
  expect([403,404]).toContain(forbidden.status());
  const adminOnly=await request.post('/api/platform/library/exercises',{headers:{Authorization:`Bearer ${otherToken}`},data:{name:'غير مصرح',definition:{}}});
  expect(adminOnly.status()).toBe(403);
  const deniedAssessment=await request.post(`/api/platform/pilgrims/${pilgrimId}/assessments`,{headers:{Authorization:`Bearer ${adminToken}`},data:{assessment_version_id:initial.current_version_id,phase:'initial',cycle:2,results:{walking:{distance:100}}}});
  expect(deniedAssessment.status()).toBe(403);
  const draft=await call(request,`/platform/pilgrims/${pilgrimId}/programs`,adminToken,'POST',{template_version_id:template.current_version_id,name:`مسودة صلاحيات ${suffix}`,start_date:new Date().toISOString().slice(0,10)});
  const deniedActivation=await request.post(`/api/platform/programs/${draft.id}/activate`,{headers:{Authorization:`Bearer ${adminToken}`}});
  expect(deniedActivation.status()).toBe(403);
  expect((await call(request,`/platform/programs/${draft.id}`)).status).toBe('draft');
 });

 test('a late prior-account response and a 401 cannot restore protected UI',async({page})=>{
  await login(page);
  let release:()=>void=()=>{};
  let captured:()=>void=()=>{};
  const hold=new Promise<void>(resolve=>{release=resolve});
  const pending=new Promise<void>(resolve=>{captured=resolve});
  await page.route('**/api/platform/overview',async intercepted=>{
   const response=await intercepted.fetch();captured();await hold;
   await intercepted.fulfill({response}).catch(()=>{});
  });
  await page.getByRole('button',{name:'تحديث البيانات',exact:true}).click();
  await pending;
  await page.getByRole('button',{name:'تسجيل الخروج',exact:true}).click();
  await page.unroute('**/api/platform/overview');
  await login(page,'encadrant2@jahiz.example');release();
  await expect(page.locator('.jz-account')).toContainText('Youssef');
  await expect(page.getByRole('heading',{name:'توزيع الإشراف',exact:true})).toHaveCount(0);
  await page.route('**/api/platform/overview',intercepted=>intercepted.fulfill({status:401,contentType:'text/html',body:'<h1>Unauthorized</h1>'}));
  await page.getByRole('button',{name:'تحديث البيانات',exact:true}).click();
  await expect(page.locator('.jz-workspace')).toHaveCount(0);
  await expect(page.getByRole('button',{name:'تسجيل الدخول',exact:true})).toBeVisible();
  await expect(page.getByText('انتهت الجلسة. سجّل الدخول للمتابعة.',{exact:true})).toBeVisible();
  expect(await page.evaluate(()=>sessionStorage.getItem('jahiz.token'))).toBeNull();
 });

 test('dashboard endpoint failure is unavailable rather than a false all-clear',async({page})=>{
  await login(page,'encadrant@jahiz.example');
  await expect(page.locator('.jz-priority-summary')).toBeVisible();
  await page.route('**/api/platform/alerts',route=>route.fulfill({status:503,contentType:'application/json',body:JSON.stringify({detail:'اختبار تعذر تحميل التنبيهات'})}));
  await route(page,'dashboard');
  await page.getByRole('button',{name:'تحديث البيانات',exact:true}).click();
  await expect(page.getByRole('alert')).toContainText('اختبار تعذر تحميل التنبيهات');
  await expect(page.getByText('آخر بيانات:',{exact:false})).toBeVisible();
  await screenshot(page,'supervisor-dashboard-unavailable');
  await page.unroute('**/api/platform/alerts');
  await page.getByRole('button',{name:'أعد المحاولة',exact:true}).click();
  await expect(page.getByRole('alert')).toHaveCount(0);
 });
});
