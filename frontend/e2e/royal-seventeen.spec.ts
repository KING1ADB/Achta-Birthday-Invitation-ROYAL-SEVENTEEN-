import { expect, test } from "@playwright/test";

test.describe("Royal Seventeen End-to-End", () => {
  test("invalid invitation link shows luxury error page", async ({ page }) => {
    await page.goto("/invite/invalid-token-12345");
    await expect(page.getByTestId("invitation-error")).toBeVisible();
    await expect(page.getByText("Invitation Unavailable")).toBeVisible();
  });

  test("admin login, sample envelope opening, RSVP + plus-one, wishlist and mobile layout", async ({ page }) => {
    // 1. Admin login
    await page.goto("/admin");
    await page.getByLabel("Username").fill("admin");
    await page.getByLabel("Password").fill("RoyalSeventeen!2026");
    await page.getByTestId("admin-login-btn").click();

    await expect(page.getByText("Publication & Sample Review")).toBeVisible();
    const sampleLink = await page.getByTestId("preview-sample-link").getAttribute("href");
    expect(sampleLink).toBeTruthy();

    // 2. Open sample invitation
    const urlPath = new URL(sampleLink!).pathname;
    await page.goto(urlPath);

    // Envelope is closed initially with exact instruction
    await expect(page.getByText("Tap to open your invitation.")).toBeVisible();

    // Click envelope to open with 3D animation
    await page.getByRole("button", { name: "Tap to open your invitation" }).click();

    // Invitation content appears with personalised name and exact wording
    await expect(page.getByTestId("guest-display-name")).toHaveText("Miss Sophia Example", { timeout: 10_000 });
    await expect(
      page.getByText("This invitation is exclusively reserved for Miss Sophia Example."),
    ).toBeVisible();
    await expect(page.getByText("Monday, 21 December 2026")).toBeVisible();
    await expect(page.getByText("2:30 PM", { exact: true })).toBeVisible();
    await expect(page.getByText("Sky View Lounge")).toBeVisible();
    await expect(page.getByRole("heading", { name: "Chic en Blanc" })).toBeVisible();

    // Countdown is visible (either ticking or completed, never negative)
    const countdown = page.getByTestId("live-countdown");
    await expect(countdown).toBeVisible();
    const countdownText = await countdown.innerText();
    expect(countdownText).not.toContain("-");

    // Verify no horizontal overflow on current viewport (desktop & mobile)
    const hasOverflow = await page.evaluate(
      () => document.documentElement.scrollWidth > document.documentElement.clientWidth + 2,
    );
    expect(hasOverflow).toBe(false);

    // 3. Submit YES RSVP -> shows confirmation & plus-one prompt
    await page.getByTestId("rsvp-yes-btn").click();
    await expect(page.getByTestId("rsvp-confirmation")).toContainText(
      "Thank you for confirming! I cannot wait to celebrate this special day with you.",
    );
    await expect(page.getByTestId("plus-one-section")).toBeVisible();

    // Confirm Plus-One
    await page.getByLabel("Optional: your guest’s name").fill("Alex Example");
    await page.getByTestId("plus-one-yes-btn").click();
    await expect(page.getByText("Plus-one confirmed (Alex Example) — 2 seats reserved.")).toBeVisible();

    // Change YES -> NO
    await page.getByTestId("rsvp-no-btn").click();
    await expect(page.getByTestId("rsvp-confirmation")).toContainText(
      "Thank you for letting me know. You will be missed, but I truly appreciate your response.",
    );
    await expect(page.getByTestId("plus-one-section")).toBeHidden();

    // 4. Navigate to Wishlist and back
    await page.getByTestId("wishlist-link").click();
    await expect(page.getByRole("heading", { name: /Wishlist/i })).toBeVisible();
    await expect(page.getByTestId("wishlist-card").first()).toBeVisible();
    await page.getByTestId("back-to-invitation").click();
    await expect(page.getByTestId("guest-display-name")).toHaveText("Miss Sophia Example");
  });
});
