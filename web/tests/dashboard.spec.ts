import {selectValue} from './select-option';
import {test,expect} from '@playwright/test';
import type {Page} from '@playwright/test';

const disposable=!!process.env.JAHIZ_TEST_URL&&process.env.JAHIZ_PLATFORM_QA_DISPOSABLE==='1';
test.skip(!disposable,'Set JAHIZ_TEST_URL and JAHIZ_PLATFORM_QA_DISPOSABLE=1 for a disposable synthetic backend.');
test.beforeEach(async({page})=>{await page.addInitScript(()=>localStorage.setItem('jahiz.language','ar'))});

async function login(page:Page){
 await page.goto('/#login');
 await page.getByLabel('البريد الإلكتروني',{exact:true}).fill('encadrant@jahiz.example');
 await page.getByLabel('كلمة المرور',{exact:true}).fill('Jahiz-Demo-2026!');
 await page.getByRole('button',{name:'تسجيل الدخول',exact:true}).click();
 await expect(page).toHaveURL(/#dashboard$/);
 await expect(page.getByRole('heading',{name:'لوحة الإشراف',exact:true})).toBeVisible();
 await expect(page.getByRole('heading',{name:'الأولوية الآن',exact:true})).toBeVisible();
}

test('encadrant can inspect, filter and record an intervention',async({page})=>{
 await login(page);
 await page.evaluate(()=>document.fonts.ready);
 expect(await page.evaluate(()=>Array.from(document.fonts).some(f=>f.family.replace(/['"]/g,'')==='JahizTajawal'&&f.status==='loaded'))).toBe(true);
 await expect(page.locator('.jz-workspace')).toHaveCSS('font-family',/^JahizTajawal,/);
 await page.screenshot({path:'../.impeccable/review/final/dashboard-desktop.png',fullPage:true});
 await page.evaluate(()=>{window.location.hash='pilgrims'});
 await expect(page.getByRole('heading',{name:'الحجاج',exact:true})).toBeVisible();
 await page.getByRole('textbox',{name:'البحث عن حاج',exact:true}).fill('Ahmed');
 await expect(page.getByRole('button',{name:'فتح ملف Ahmed El Fassi',exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:'فتح ملف Fatima Bennani',exact:true})).toHaveCount(0);
 await page.getByRole('button',{name:'فتح ملف Ahmed El Fassi',exact:true}).click();
 await expect(page).toHaveURL(/#pilgrims\/1$/);
 await expect(page.getByRole('heading',{name:'Ahmed El Fassi',exact:true})).toBeVisible();
 await page.getByRole('tab',{name:'التقييم والنتائج',exact:true}).click();
 const initial=page.locator('article').filter({has:page.getByRole('heading',{name:'T0 · تقييم سابق',exact:true})});
 await expect(initial).toBeVisible();
 await expect(initial.getByText('مسافة المشي (م)',{exact:true})).toBeVisible();
 await expect(initial.locator('dd').first()).toHaveText(/^\d+(\.\d+)?$/);
 await page.evaluate(()=>{window.location.hash='alerts'});
 await expect(page.getByRole('heading',{name:'مركز التنبيهات',exact:true})).toBeVisible();
 await page.getByRole('button',{name:/^متابعة تنبيه/}).first().click();
 const dialog=page.getByRole('dialog');
 await selectValue(dialog.getByRole('combobox',{name:'الإجراء',exact:true}),'contacted');
 const note='Contact de démonstration, suivi consigné par le navigateur '+Date.now()+'.';
 await dialog.getByRole('textbox',{name:'ملاحظة المتابعة',exact:true}).fill(note);
 const refreshed=page.waitForResponse(response=>response.request().method()==='GET'&&response.url().endsWith('/api/platform/alerts'));
 await dialog.getByRole('button',{name:'حفظ الإجراء',exact:true}).click();
 await (await refreshed).finished();
 await expect(dialog).toHaveCount(0);
 await expect(page.locator('.jz-notice[role=status]')).toContainText('سُجّلت المتابعة');
 await expect(page.getByText('جارٍ تحميل البيانات…',{exact:true})).toHaveCount(0);
 await page.getByRole('button',{name:/^متابعة تنبيه/}).first().click();
 await expect(page.getByRole('dialog').getByText(note,{exact:true})).toBeVisible();
 await page.keyboard.press('Escape');
});

test('mobile web navigation, Arabic direction and no viewport overflow',async({page})=>{
 await page.setViewportSize({width:390,height:844});
 await login(page);
 await page.evaluate(()=>document.fonts.ready);
 await page.screenshot({path:'../.impeccable/review/final/dashboard-mobile.png',fullPage:true});
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
 await page.getByRole('button',{name:'فتح القائمة',exact:true}).click();
 await page.getByRole('navigation',{name:'جميع الصفحات',exact:true}).getByRole('button',{name:'البرامج الفردية',exact:true}).click();
 await expect(page).toHaveURL(/#programs$/);
 await expect(page.getByRole('heading',{name:'برامج التحضير',exact:true})).toBeVisible();
 await expect(page.getByRole('button',{name:'فتح القائمة',exact:true})).toHaveAttribute('aria-expanded','false');
 await selectValue(page.getByRole('combobox',{name:'لغة الواجهة',exact:true}),'fr');
 await expect(page.locator('html')).toHaveAttribute('dir','ltr');
 await selectValue(page.getByRole('combobox',{name:'Langue de l’interface',exact:true}),'ar');
 await expect(page.locator('html')).toHaveAttribute('dir','rtl');
 expect(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth)).toBe(true);
});
