import { expect, test } from "@playwright/test";

test.use({
  baseURL: "http://localhost:5173",
  launchOptions: process.env.PLAYWRIGHT_CHROMIUM
    ? { executablePath: process.env.PLAYWRIGHT_CHROMIUM }
    : {},
});

test("investigator and approver open a synthetic camera-event timeline", async ({ page }) => {
  const password = process.env.WAREHOUSE_DEMO_PASSWORD;
  test.skip(!password, "Run against the local synthetic warehouse demo.");
  if (!password) return;
  async function signIn(username: string) {
    await page.goto("/login");
    await page.getByLabel("Username").fill(username);
    await page.getByLabel("Password").fill(password!);
    await page.getByRole("button", { name: "Sign In" }).click();
    await expect(page.getByRole("heading", { name: "Incident cases" })).toBeVisible();
  }

  await signIn("demo-investigator");
  await expect(page.getByText("No identity matching", { exact: true })).toBeVisible();
  await expect(page.getByRole("link", { name: "Enrol", exact: true })).toHaveCount(0);
  const title = `Synthetic shipment ${Date.now()}`;
  await page.getByLabel("Investigation reason").fill(title);
  await page.getByRole("button", { name: "Open case", exact: true }).click();
  await page.getByRole("article").filter({ hasText: title })
    .getByRole("button", { name: "Submit for approval" }).click();
  await expect(page.getByText("Case submitted.", { exact: true })).toBeVisible();
  await page.getByRole("button", { name: "Logout" }).click();

  await signIn("demo-approver");
  await expect(page.getByLabel("Investigation reason")).toHaveCount(0);
  const caseCard = page.getByRole("article").filter({ hasText: title });
  await caseCard.getByRole("button", { name: "Approve", exact: true }).click();
  await caseCard.getByRole("button", { name: "View timeline" }).click();
  await expect(caseCard.getByText("Motion event", { exact: true })).toBeVisible();
  await expect(caseCard.getByText("Recorder marker", { exact: true })).toBeVisible();
  if (process.env.EXPECT_PACKAGE_CANDIDATE === "1") {
    await expect(caseCard.getByText("Possible package movement", { exact: true })).toBeVisible();
    await expect(caseCard.getByText("Unverified local search result. Review the original clip.")).toBeVisible();
  }
  await page.getByRole("button", { name: "Logout" }).click();
  await expect(page.getByRole("heading", { name: /Sign In/ })).toBeVisible();
  await expect(page.getByText(title, { exact: true })).toHaveCount(0);
});
