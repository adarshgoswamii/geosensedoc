const assert = require("node:assert/strict");
const { test } = require("node:test");
const { chromium } = require("playwright");

test("runs bilingual OCR, renders location boxes, and handles an unavailable API", async () => {
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM_PATH });
  try {
    const page = await browser.newPage({ viewport: { width: 1280, height: 900 } });
    const url = process.env.GEOSENSE_URL || "http://127.0.0.1:3007/";
    assert.equal((await page.goto(url)).status(), 200);
    await page.keyboard.press("Tab");
    assert.equal(await page.locator(":focus").textContent(), "Skip to documents");
    await page.getByRole("button", { name: /^New Delhi/ }).click();
    assert.equal(await page.locator(".box.active").count(), 1);
    assert.match(await page.locator("#lines").textContent(), /Final delivery: New Delhi/);
    await page.getByLabel("Sample document").selectOption("dispatch-es");
    await page.getByRole("button", { name: "Run extraction" }).click();
    await page.getByRole("button", { name: /^Málaga/ }).click();
    assert.equal(await page.locator(".box.active").count(), 1);
    assert.equal(await page.locator("#boxes .box").count(), 3);
    assert.match(await page.locator("#lines").textContent(), /La entrega final es en Málaga/);
    assert.ok(await page.locator("#document").evaluate(image => image.complete && image.naturalWidth > 0));
    const unknown = await page.request.get(new URL("api/documents/unknown", url).href);
    assert.equal(unknown.status(), 404);
    for (const width of [1280, 390, 320]) {
      await page.setViewportSize({ width, height: 900 });
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
    }
    await page.route("**/api/documents/*", route => route.fulfill({ status: 503 }));
    await page.getByRole("button", { name: "Run extraction" }).click();
    await page.getByText("Could not run extraction.", { exact: false }).waitFor();
    assert.equal(await page.locator(".box").count(), 0);
  } finally {
    await browser.close();
  }
});
