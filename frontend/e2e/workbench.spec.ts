import { expect, test } from "@playwright/test";

const RESEARCH_DISCLAIMER = "Research use only. Not intended for clinical diagnosis.";

test.describe("NephroAI research workbench", () => {
  test("overview shows live KPIs, Demo Mode, and the research-only banner", async ({ page }) => {
    await page.goto("/");

    await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
    await expect(page.getByText(RESEARCH_DISCLAIMER).first()).toBeVisible();
    await expect(page.getByText("Demo Mode")).toBeVisible();
    await expect(page.getByText("API ready")).toBeVisible();
    await expect(page.getByText("Total predictions")).toBeVisible();
    await expect(page.getByText("Average latency")).toBeVisible();
    await expect(page.getByText("Active model")).toBeVisible();
    await expect(page.getByText("Feedback count")).toBeVisible();
  });

  test("theme toggle persists across reload", async ({ page }) => {
    await page.goto("/");
    await page.evaluate(() => window.localStorage.setItem("nephroai-theme", "light"));
    await page.reload();

    await expect(page.locator("html")).not.toHaveClass(/dark/);
    await page.getByRole("button", { name: "Switch to dark theme" }).click();
    await expect(page.locator("html")).toHaveClass(/dark/);
    await expect(page.getByRole("button", { name: "Switch to light theme" })).toBeVisible();

    await page.reload();
    await expect(page.locator("html")).toHaveClass(/dark/);
    await expect(page.getByRole("button", { name: "Switch to light theme" })).toBeVisible();
  });

  test("model explorer runs a synthetic prediction, honest Grad-CAM notice, and feedback", async ({
    page,
  }) => {
    await page.goto("/explorer");
    await expect(page.getByRole("heading", { name: "Model Explorer" })).toBeVisible();

    await page.getByRole("button", { name: "Load sample" }).click();
    await expect(
      page.getByText("Synthetic research sample loaded. This is a generated test pattern, not a CT scan."),
    ).toBeVisible();

    await page.getByLabel("Request Grad-CAM heatmap").check();
    await page.getByRole("button", { name: "Run prediction" }).click();

    await expect(page.getByText("Prediction ID")).toBeVisible();
    await expect(page.getByTestId("gradcam-notice")).toContainText("never fabricated");
    await expect(page.getByText("Demo Mode").first()).toBeVisible();

    await page.getByRole("button", { name: "Submit feedback" }).click();
    await expect(page.getByRole("dialog", { name: "Submit feedback" })).toBeVisible();
    await page.getByLabel("Comment").fill("E2E research note: demo output reviewed without identifiers.");
    await page.getByRole("button", { name: "Submit feedback" }).last().click();
    await expect(page.getByRole("dialog", { name: "Submit feedback" })).toHaveCount(0);
  });

  test("prediction history lists the recorded run and opens the detail drawer", async ({ page }) => {
    await page.goto("/explorer");
    await page.getByRole("button", { name: "Load sample" }).click();
    await page.getByRole("button", { name: "Run prediction" }).click();
    await expect(page.getByText("Prediction ID")).toBeVisible();
    const predictionId = (await page.locator("dd.break-all").innerText()).trim();

    await page.getByRole("link", { name: "Prediction History" }).click();
    await expect(page.getByRole("heading", { name: "Prediction History" })).toBeVisible();
    await expect(page.getByRole("cell", { name: predictionId.slice(0, 8) })).toBeVisible();

    await page.getByRole("row").filter({ hasText: predictionId.slice(0, 8) }).click();
    const drawer = page.getByRole("dialog", { name: "Prediction detail" });
    await expect(drawer).toBeVisible();
    await expect(drawer.getByText(predictionId)).toBeVisible();
    await expect(drawer.getByText("Predicted label:")).toBeVisible();
  });

  test("evaluation page shows the honest empty state", async ({ page }) => {
    await page.goto("/evaluation");
    await expect(page.getByRole("heading", { name: "Evaluation" })).toBeVisible();
    await expect(
      page.getByText("No verified held-out evaluation runs are recorded yet"),
    ).toBeVisible();
    await expect(page.getByText("No evaluation runs are stored. Metrics are not fabricated.")).toBeVisible();
    await expect(page.getByText("54.7%")).toHaveCount(0);
  });

  test("direct navigation to System Health serves the React app and live readiness", async ({
    page,
    request,
  }) => {
    const navigation = await page.goto("/health");
    expect(navigation?.ok()).toBeTruthy();
    expect(navigation?.headers()["content-type"] ?? "").toContain("text/html");

    await expect(page.getByRole("heading", { name: "System Health" })).toBeVisible();
    await expect(page.getByText(RESEARCH_DISCLAIMER).first()).toBeVisible();
    await expect(page.getByText("API ready")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Liveness" })).toBeVisible();
    await expect(page.getByText("Status: ok")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Readiness" })).toBeVisible();
    await expect(page.getByText("Status: ready")).toBeVisible();
    await expect(page.getByText("Adapter mode: demo")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Observability and security posture" })).toBeVisible();
    await expect(page.getByText(/Metrics enabled:/)).toBeVisible();
    await expect(page.getByText(/Rate limit active:/)).toBeVisible();
    await expect(page.getByText(/API key guard active:/)).toBeVisible();

    const backendHealth = await request.get("http://127.0.0.1:8000/health");
    expect(backendHealth.ok()).toBeTruthy();
    expect(await backendHealth.json()).toMatchObject({ status: "ok", service: "NephroAI" });

    const backendReady = await request.get("http://127.0.0.1:8000/ready");
    expect(backendReady.ok()).toBeTruthy();
    expect(await backendReady.json()).toMatchObject({ status: "ready", adapter_mode: "demo" });
  });
});
