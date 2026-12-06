import {test,expect} from '@playwright/test';

test('public page shows real app screens and a working APK download',async({page,request})=>{
 const errors:string[]=[];page.on('pageerror',e=>errors.push(e.message));
 await page.goto('/');
 await expect(page.getByRole('heading',{level:1})).toContainText('لتحضير رحلة الحج');
 await expect(page.locator('.lp-hero-phone img')).toBeVisible();
 await page.waitForFunction(()=>Array.from(document.querySelectorAll<HTMLImageElement>('.lp-hero img')).every(i=>i.complete&&i.naturalWidth>0));
 const download=page.getByRole('link',{name:'تحميل التطبيق',exact:true}).first();
 await expect(download).toHaveAttribute('href','/api/downloads/android');
 const response=await request.get('/api/downloads/android',{headers:{Range:'bytes=0-3'}});
 expect(response.status()).toBe(206);expect((await response.body()).toString('hex')).toBe('504b0304');
 await page.getByRole('button',{name:'إيقاف الحركة',exact:true}).click();
 await expect(page.locator('.landing-v2')).toHaveClass(/lp-paused/);
 await page.getByRole('button',{name:'شاهد التطبيق',exact:true}).click();
 await expect(page.getByRole('dialog')).toBeVisible();
 await page.getByRole('tab',{name:/المتابعة اليومية/}).click();
 await expect(page.locator('#screen-preview img')).toHaveAttribute('src','/landing/app-checkin.png');
 await page.getByRole('tab',{name:/التسجيل والاستبيان/}).click();
 await expect(page.locator('#screen-preview img')).toHaveAttribute('src','/landing/app-registration.png');
 await page.keyboard.press('Escape');
 await expect(page.getByRole('dialog')).not.toBeVisible();
 const faq=page.locator('#faq details').first();
 await faq.locator('summary').click();
 await expect(faq).toHaveAttribute('open','');
 await faq.locator('summary').click();
 for(const width of [1440,1024,768,390]){
   await page.setViewportSize({width,height:900});
   await page.evaluate(()=>scrollTo(0,0));
   await page.waitForTimeout(250);
   expect(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),`horizontal overflow at ${width}`).toBeTruthy();
   await page.screenshot({path:`../.impeccable/review/landing-final-${width}.png`,fullPage:true});
 }
 await page.getByRole('button',{name:'فتح القائمة'}).click();
 await page.getByRole('navigation',{name:'القائمة الرئيسية'}).getByRole('link',{name:'كيف يعمل؟'}).click();
 await expect(page.getByRole('button',{name:'فتح القائمة'})).toHaveAttribute('aria-expanded','false');
 await page.emulateMedia({reducedMotion:'reduce'});
 expect(await page.locator('.lp-hero-phone').evaluate(el=>getComputedStyle(el).animationName)).toBe('none');
 expect(errors).toEqual([]);
});
