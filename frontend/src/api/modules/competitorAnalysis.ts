/**
 * 竞争对手分析 API 模块
 */
import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

export interface DiscoverCompetitorsRequest {
  url: string;
  keywords: string[];
  max_competitors?: number;
}

export interface CompareSitesRequest {
  target_url: string;
  competitor_urls: string[];
}

export interface ContentGapRequest {
  target_url: string;
  competitor_urls: string[];
}

export interface BacklinkAnalysisRequest {
  url: string;
}

/**
 * 发现竞争对手
 */
export async function discoverCompetitors(request: DiscoverCompetitorsRequest) {
  const response = await axios.post(
    `${BASE_URL}/competitors/discover`,
    request,
  );
  return response.data;
}

/**
 * 网站对比分析
 */
export async function compareSites(request: CompareSitesRequest) {
  const response = await axios.post(`${BASE_URL}/competitors/compare`, request);
  return response.data;
}

/**
 * 内容差距分析
 */
export async function findContentGaps(request: ContentGapRequest) {
  const response = await axios.post(
    `${BASE_URL}/competitors/content-gaps`,
    request,
  );
  return response.data;
}

/**
 * 反向链接分析
 */
export async function analyzeBacklinks(request: BacklinkAnalysisRequest) {
  const response = await axios.post(
    `${BASE_URL}/competitors/backlinks`,
    request,
  );
  return response.data;
}

/**
 * 快速竞争对手对比
 */
export async function quickCompetitorCheck(url: string, competitorUrl: string) {
  const response = await axios.get(`${BASE_URL}/competitors/quick-check`, {
    params: { url, competitor_url: competitorUrl },
  });
  return response.data;
}

/**
 * 竞争对手分析 API
 */
export const competitorAnalysisApi = {
  discover: discoverCompetitors,
  compare: compareSites,
  findContentGaps,
  analyzeBacklinks,
  quickCheck: quickCompetitorCheck,
};
