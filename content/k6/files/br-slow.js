// br-slow.js from the Brainy Bytes k6 subject.
// Start the Bytes Cafe practice app first (node cafe.mjs, see the install chapter), then run:  k6 run br-slow.js
import { browser, networkProfiles } from 'k6/browser';

export const options = {
  scenarios: {
    ui: { executor: 'shared-iterations', options: { browser: { type: 'chromium' } } },
  },
  thresholds: {
    browser_web_vital_lcp: ['p(75)<2500'],
  },
};

export default async function () {
  const page = await browser.newPage();
  try {
    await page.throttleNetwork(networkProfiles['Slow 3G']);
    await page.goto('http://localhost:3333/');
  } finally {
    await page.close();
  }
}
