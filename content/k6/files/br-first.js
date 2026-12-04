// br-first.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run br-first.js
import { browser } from 'k6/browser';
import { check } from 'k6';

export const options = {
  scenarios: {
    ui: {
      executor: 'shared-iterations',
      options: { browser: { type: 'chromium' } },
    },
  },
};

export default async function () {
  const page = await browser.newPage();
  try {
    await page.goto('http://localhost:3333/');
    await page.getByRole('button', { name: 'Say hello' }).click();
    const msg = await page.locator('#msg').textContent();
    check(msg, { 'greeting shown': (t) => t === 'Welcome to Bytes Cafe' });

    await page.goto('http://localhost:3333/login');
    await page.getByLabel('Username').fill('asha');
    await page.getByLabel('Password').fill('pass123');
    await Promise.all([page.waitForNavigation(), page.locator('#go').click()]);
    console.log(await page.locator('#who').textContent());
  } finally {
    await page.close();
  }
}
