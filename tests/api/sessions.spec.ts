import { test, expect } from "@playwright/test";

test.describe("Sessions API", () => {
  test("GET /sessions/ returns list of sessions", async ({ request }) => {
    const response = await request.get("/sessions/");
    expect(response.status()).toBe(200);

    const body = await response.json();
    expect(Array.isArray(body)).toBe(true);
  });

  test("GET /sessions/ filters by guild_id", async ({ request }) => {
    const response = await request.get("/sessions/?guild_id=test-guild-123");
    expect(response.status()).toBe(200);

    const body = await response.json();
    expect(Array.isArray(body)).toBe(true);
    for (const session of body) {
      expect(session.guild_id).toBe("test-guild-123");
    }
  });

  test("GET /sessions/:id/summary returns 404 for unknown session", async ({
    request,
  }) => {
    const response = await request.get(
      "/sessions/00000000-0000-0000-0000-000000000000/summary"
    );
    expect(response.status()).toBe(404);
  });

  test("GET /sessions/ returns 403 without internal secret", async ({
    request,
  }) => {
    const response = await request.get("/sessions/", {
      headers: { "x-internal-secret": "wrong-secret" },
    });
    expect(response.status()).toBe(403);
  });
});
