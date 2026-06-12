import { defineConfig } from "@playwright/test";

export default defineConfig({
  testDir: "./tests",
  fullyParallel: true,
  forbidOnly: !!process.env.CI,
  retries: process.env.CI ? 2 : 0,
  workers: process.env.CI ? 1 : undefined,
  reporter: [["list"], ["html", { open: "never" }]],

  use: {
    baseURL: process.env.API_BASE_URL ?? "http://localhost:8000",
    extraHTTPHeaders: {
      "x-internal-secret": process.env.INTERNAL_API_SECRET ?? "dev-secret",
    },
  },

  projects: [
    {
      name: "api",
      testMatch: "tests/api/**/*.spec.ts",
    },
    {
      name: "chromium",
      testMatch: "tests/browser/**/*.spec.ts",
      use: { browserName: "chromium" },
    },
  ],
});
