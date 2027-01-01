// Opens the built page and prints what a viewer would see, as JSON.
const { chromium } = require('playwright');
(async () => {
  const [file, shots] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
  const errors = [], requests = [];
  page.on('console', m => m.type() === 'error' && errors.push(m.text()));
  page.on('pageerror', e => errors.push(String(e)));
  page.on('request', r => r.url().startsWith('http') && requests.push(r.url()));
  await page.goto('file://' + file);
  await page.waitForSelector('body[data-ready]');
  const text = s => page.locator(s).innerText();
  const state = () => page.evaluate(() => ({
    year: document.querySelector('#year').value,
    window: document.querySelector('input[name=window]:checked').value,
    scope: document.querySelector('input[name=scope]:checked').value,
    reviewers: document.querySelector('#reviewers').checked,
  }));
  const setYear = y => page.locator('#year').fill(String(y));
  const out = { opening: await state(), summary: await text('#summary') };
  await setYear(2018);
  out.early = { state: await state(), summary: await text('#summary'),
    fiveDisabled: await page.locator('input[name=window][value="5y"]').isDisabled() };
  await setYear(2026);
  const box = await page.locator('#map').boundingBox();
  await page.mouse.click(box.x + box.width / 2, box.y + box.height / 2);
  out.detail = await text('#detail');
  out.links = await page.locator('#detail a').evaluateAll(a => a.map(x => x.href));
  await page.locator('#folders button').first().focus();
  await page.keyboard.press('Enter');
  await page.locator('#files button').first().focus();
  await page.keyboard.press('Enter');
  out.keyboardDetail = await text('#detail');
  await page.locator('#reviewers').uncheck();
  out.writersOnly = await text('#summary');
  await page.locator('#reviewers').check();
  await page.locator('input[name=scope][value=all]').check();
  out.withTests = await text('#summary');
  await page.setViewportSize({ width: 390, height: 844 });
  out.phoneOverflow = await page.evaluate(() => document.documentElement.scrollWidth - innerWidth);
  Object.assign(out, { errors, requests });
  if (shots) {
    await page.screenshot({ path: shots + '/phone.png' });
    await page.setViewportSize({ width: 1280, height: 1000 });
    await page.screenshot({ path: shots + '/all.png' });
    await page.locator('input[name=scope][value=core]').check();
    await page.locator('#ai').check();
    await page.screenshot({ path: shots + '/core.png', fullPage: true });
    await page.emulateMedia({ colorScheme: 'dark' });
    await page.screenshot({ path: shots + '/dark.png' });
  }
  console.log(JSON.stringify(out));
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
