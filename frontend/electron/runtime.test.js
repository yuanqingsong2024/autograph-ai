import { describe, expect, it } from "vitest";
import {
  isAllowedExternalProtocol,
  isInternalNavigation,
  getDevelopmentUrl,
  getNavigationUrl,
  validateFilePath,
} from "./runtime.js";

describe("electron runtime smoke helpers", () => {
  it("uses the development server on port 6655 by default", () => {
    expect(getDevelopmentUrl({})).toBe("http://localhost:6655");
    expect(getDevelopmentUrl({ VITE_DEV_SERVER_URL: "http://127.0.0.1:6655" })).toBe("http://127.0.0.1:6655");
  });

  it("keeps secure webPreferences contract represented by runtime inputs", () => {
    expect(isInternalNavigation("http://localhost:6655/dashboard")).toBe(true);
    expect(isInternalNavigation("file:///app/dist/index.html")).toBe(true);
    expect(isInternalNavigation("https://evil.example")).toBe(false);
  });

  it("allows only safe external protocols", () => {
    expect(isAllowedExternalProtocol("https://example.com")).toBe(true);
    expect(isAllowedExternalProtocol("mailto:test@example.com")).toBe(true);
    expect(isAllowedExternalProtocol("file:///etc/passwd")).toBe(false);
    expect(isAllowedExternalProtocol("javascript:alert(1)")).toBe(false);
    expect(isAllowedExternalProtocol("not a url")).toBe(false);
  });

  it("builds internal navigation URLs", () => {
    expect(getNavigationUrl("/settings", true, "http://localhost:6655")).toBe("http://localhost:6655/settings");
    expect(getNavigationUrl("/settings", false, "http://localhost:6655", "/app/electron")).toBe("file:///app/dist/index.html/settings");
  });

  it("rejects invalid file IPC paths without imposing a new sandbox", () => {
    expect(validateFilePath("/tmp/data.json")).toBe(true);
    expect(validateFilePath("../outside.json")).toBe(true);
    expect(validateFilePath("")).toBe(false);
    expect(validateFilePath(null)).toBe(false);
    expect(validateFilePath(42)).toBe(false);
  });
});
