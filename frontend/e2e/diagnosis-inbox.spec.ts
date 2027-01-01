import { test, expect } from "@playwright/test";

test("public synthetic booking appears in authenticated admin operations inbox", async ({
  page,
}) => {
  const ticket = "fictional-diagnosis-ticket";
  const booking = {
    website: "https://brand.example",
    brand: "虚构品牌 A",
    question: "哪款库存工具适合零售？",
    email: "triage@example.test",
  };
  const admin = {
    id: 1,
    username: "e2e-admin",
    email: "admin@example.test",
    role: "admin",
    permissions: ["read", "write"],
  };
  let saved = false;
  let bookingAttempts = 0;
  let bookingErrorLoggedContact = false;
  page.on("console", (message) => {
    if (message.type() === "error" && message.text().includes(booking.email)) {
      bookingErrorLoggedContact = true;
    }
  });
  let requestedWebsite = false;
  await page.route("**/*", async (route) => {
    const url = new URL(route.request().url());
    if (url.origin === "http://127.0.0.1:6655") return route.continue();
    if (url.hostname === "brand.example") requestedWebsite = true;
    return route.abort();
  });
  await page.route("**/api/v1/**", async (route) => {
    const path = new URL(route.request().url()).pathname;
    if (path.endsWith("/diagnosis/bookings")) {
      if (route.request().method() === "POST") {
        expect(route.request().postDataJSON()).toEqual(booking);
        bookingAttempts++;
        if (bookingAttempts === 1) {
          return route.fulfill({
            status: 429,
            headers: { "Retry-After": "30" },
            json: { detail: "预约入口暂时达到接收上限" },
          });
        }
        saved = true;
        return route.fulfill({ json: { success: true, data: { ticket } } });
      }
      expect(route.request().method()).toBe("GET");
      expect(route.request().headers()["authorization"]).toBe(
        "Bearer e2e-admin-token",
      );
      return route.fulfill({
        headers: { "Cache-Control": "private, no-store" },
        json: {
          success: true,
          data: saved
            ? [{ ...booking, id: ticket, created_at: "2027-01-01T00:00:00Z" }]
            : [],
        },
      });
    }
    if (path.endsWith("/auth/login")) {
      return route.fulfill({
        json: {
          access_token: "e2e-admin-token",
          token_type: "bearer",
          user: admin,
        },
      });
    }
    if (path.endsWith("/auth/verify-token")) {
      return route.fulfill({ json: { valid: true, user: admin } });
    }
    if (path.endsWith("/auth/user-info")) {
      return route.fulfill({ json: { success: true, data: admin } });
    }
    if (path.endsWith("/operations")) {
      return route.fulfill({
        json: { success: true, data: { items: [], next: null, alerts: {} } },
      });
    }
    return route.fulfill({ json: { success: true, data: {} } });
  });

  await page.goto("/diagnosis");
  await page.getByRole("textbox", { name: "官网" }).fill(booking.website);
  await page.getByRole("textbox", { name: "品牌" }).fill(booking.brand);
  await page.getByRole("textbox", { name: "采购问题" }).fill(booking.question);
  await page.getByText("希望收到回复？添加联系邮箱（选填）").click();
  await page.getByRole("textbox", { name: "联系邮箱" }).fill(booking.email);
  await page.getByRole("button", { name: "提交诊断预约" }).click();
  await expect(
    page.getByRole("alert").filter({ hasText: "接收上限" }),
  ).toBeVisible();
  await expect(page.getByRole("textbox", { name: "官网" })).toHaveValue(
    booking.website,
  );
  await expect(page.getByRole("textbox", { name: "采购问题" })).toHaveValue(
    booking.question,
  );
  expect(bookingAttempts).toBe(1);
  expect(bookingErrorLoggedContact).toBe(false);
  await expect(page.getByTestId("upgrade-link")).toHaveCount(0);
  await page.getByRole("button", { name: "提交诊断预约" }).click();
  await expect(
    page.getByRole("status").filter({ hasText: ticket }),
  ).toContainText(ticket);

  await page.goto("/login");
  await page.getByPlaceholder("请输入用户名或邮箱").fill(admin.username);
  await page.getByPlaceholder("请输入密码").fill("synthetic-password");
  await page.getByRole("button", { name: "立即登录" }).click();
  await expect(page).toHaveURL(/\/dashboard/);
  await page.getByRole("button", { name: "交付运营", exact: true }).click();
  await page.getByTestId("diagnosis-inbox-open").click();
  const row = page.getByTestId("diagnosis-booking");
  await expect(row).toContainText(ticket);
  await expect(row).toContainText(booking.question);
  await expect(row).toContainText(booking.website);
  await expect(row.locator("a")).toHaveCount(0);
  await expect(row).not.toContainText(booking.email);
  await row.getByRole("button", { name: "查看联系邮箱" }).click();
  await expect(row.getByTestId("diagnosis-booking-email")).toHaveText(
    booking.email,
  );
  expect(saved).toBe(true);
  expect(bookingAttempts).toBe(2);
  expect(requestedWebsite).toBe(false);
});
