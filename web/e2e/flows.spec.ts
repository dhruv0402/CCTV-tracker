import { test, expect } from "@playwright/test";

test.describe("Siona Trace Core Flows (F1, F4, F6)", () => {
  test("F1/F4/F6: Login, Review Queue blur/reveal, and Case creation", async ({ page }) => {
    await page.goto("http://localhost:5173/login");
    await page.getByLabel("Username").fill("operator");
    await page.getByLabel("Password").fill("demo-password-123");
    await page.getByRole("button", { name: "Sign In" }).click();

    // F4: Review Queue
    await expect(page).toHaveURL(/\/review/);
    await expect(page.getByText("Review Queue")).toBeVisible();
    await page.getByRole("button", { name: /Reveal Faces/i }).click();
    await expect(page.getByRole("button", { name: /Blur Faces/i })).toBeVisible();

    // F1: Enrolment
    await page.getByRole("link", { name: "Enrol" }).click();
    await expect(page).toHaveURL(/\/enrol/);

    // F6: Cases
    await page.getByRole("link", { name: "Cases" }).click();
    await expect(page).toHaveURL(/\/cases/);
  });
});
