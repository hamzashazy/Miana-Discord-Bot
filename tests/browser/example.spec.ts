import { test, expect } from "@playwright/test";

// Placeholder for browser-based tests.
// Add tests here if a web dashboard or UI is introduced.
test.skip("example browser test", async ({ page }) => {
  await page.goto("/");
  await expect(page).toHaveTitle(/Discord Meeting/);
});
