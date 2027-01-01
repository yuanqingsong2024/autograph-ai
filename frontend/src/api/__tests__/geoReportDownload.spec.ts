import { describe, expect, it, vi } from "vitest";
import { geoTrustedApi } from "@/api/modules/geo_trusted";
import { request } from "@/api/client";

vi.mock("@/api/client", () => ({ request: { post: vi.fn(), get: vi.fn() } }));

describe("监测页报告", () => {
  it("任务摘要没有 format 时保留请求格式，下载使用同一鉴权客户端", async () => {
    vi.mocked(request.post).mockResolvedValue({
      data: { id: 12, status: "queued", created_at: "2026-12-28" },
    });
    const job = await geoTrustedApi.createReport(1, {
      run_ids: [3, 5],
      format: "csv",
    });
    expect(job.format).toBe("csv");
    const file = new Blob(["export"]);
    vi.mocked(request.get).mockResolvedValue(file);
    const download = await geoTrustedApi.downloadReport({
      ...job,
      download_url: "/api/v1/geo-promotion/reports/12/download?token=test-only",
    });
    expect(download).toBe(file);
    expect(request.get).toHaveBeenCalledWith(
      "/geo-promotion/reports/12/download",
      {
        params: { token: "test-only" },
        responseType: "blob",
      },
    );
  });
});
