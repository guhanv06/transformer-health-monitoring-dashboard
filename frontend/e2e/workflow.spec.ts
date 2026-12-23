import { expect, test } from "@playwright/test";

test("Complete operator E2E workflow: login -> simulation -> overheating alerts -> acknowledge -> analytics -> report -> logout", async ({
  page,
}) => {
  // 1. User logs in successfully
  await page.goto("/login");
  await page.getByLabel("Operator Username").fill("admin");
  await page.getByLabel("Password").fill("Admin@Transformer2026!");
  await page.getByRole("button", { name: /Sign In/i }).click();

  // 2. Dashboard loads
  await expect(page.getByRole("heading", { name: "Transformer Overview" })).toBeVisible({ timeout: 15000 });

  await page.getByText("Simulation controls", { exact: true }).click();
  // 3. Reset any prior simulation and start Overheating scenario at 5x speed
  await page.getByRole("button", { name: /Reset/i }).click();
  await page.getByLabel("Simulation scenario").selectOption("overheating");
  await page.getByLabel("Simulation speed").selectOption("5");
  await page.getByRole("button", { name: /Start Simulation/i }).click();
  await expect(page.getByTestId("operating-mode-badge")).toContainText("SIMULATION MODE");

  // 4 & 5. Wait for sensor readings to update and view Live Monitoring
  await page.waitForTimeout(4500);
  await page.getByRole("link", { name: "Live Monitoring" }).click();
  await expect(page.getByRole("heading", { name: "Live Sensor Monitoring" })).toBeVisible();
  await expect(page.getByTestId("sensor-card-T2")).toContainText("°C");

  // 6 & 7. Navigate to Alerts & wait for real generated alert rows (ALT-...)
  await page.getByRole("link", { name: /Alerts & Notifications/i }).click();
  await expect(page.getByRole("heading", { name: "Alerts & Notifications" })).toBeVisible();

  const criticalRow = page.locator("table tbody tr", { hasText: /CRITICAL/ }).first();
  await expect(async () => {
    await page.reload();
    await expect(criticalRow).toBeVisible({ timeout: 2000 });
  }).toPass({ timeout: 20000 });

  // 8 & 9. User opens alert details and acknowledges the alert
  await criticalRow.click();
  await expect(page.getByTestId("alert-details-panel")).toBeVisible();
  const ackBtn = page.getByRole("button", { name: "Acknowledge" });
  if (await ackBtn.isEnabled()) {
    await ackBtn.click();
    await expect(page.getByTestId("alert-details-panel")).toContainText("ACKNOWLEDGED");
  }

  // Stop simulation cleanly
  await page.getByRole("link", { name: "Overview" }).click();
  await page.getByText("Simulation controls", { exact: true }).click();
  await page.getByRole("button", { name: "Stop" }).click();

  // 10. User views historical analytics
  await page.getByRole("link", { name: "Sensor Analytics" }).click();
  await expect(page.getByRole("heading", { name: "Sensor Analytics" })).toBeVisible();

  // 11. User downloads a report
  await page.getByText("Advanced tools", { exact: true }).click();
  await page.getByRole("link", { name: "Reports" }).click();
  await expect(page.getByRole("heading", { name: "Engineering Reports" })).toBeVisible();
  const downloadPromise = page.waitForEvent("download");
  await page.getByRole("button", { name: /Download PDF Report/i }).click();
  const download = await downloadPromise;
  expect(download.suggestedFilename()).toContain(".pdf");

  // 12. User logs out
  await page.getByRole("button", { name: "Logout" }).click();
  await expect(page).toHaveURL(/\/login/);
});
