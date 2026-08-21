/**
 * 工作流管理 API 模块
 */
import { service } from "../client";

interface WorkflowCreateParams {
  name: string;
  description?: string;
  dag_config: {
    nodes: Array<{ id: string; type: string; label?: string; params?: Record<string, unknown> }>;
    edges: Array<{ source: string; target: string }>;
  };
}

interface WorkflowUpdateParams {
  name?: string;
  description?: string;
  dag_config?: WorkflowCreateParams["dag_config"];
  is_active?: boolean;
}

export const workflows = {
  /** 获取工作流列表 */
  list: () => service.get("/api/workflows"),

  /** 获取单个工作流详情 */
  get: (id: number) => service.get(`/api/workflows/${id}`),

  /** 创建工作流 */
  create: (params: WorkflowCreateParams) =>
    service.post("/api/workflows", params),

  /** 更新工作流 */
  update: (id: number, params: WorkflowUpdateParams) =>
    service.put(`/api/workflows/${id}`, params),

  /** 删除工作流 */
  remove: (id: number) => service.delete(`/api/workflows/${id}`),

  /** 手动触发执行 */
  run: (id: number) => service.post(`/api/workflows/${id}/run`),

  /** 获取执行历史 */
  runs: (id: number, limit: number = 20) =>
    service.get(`/api/workflows/${id}/runs`, { params: { limit } }),

  /** 获取单次执行详情 */
  runDetail: (runId: number) =>
    service.get(`/api/workflows/runs/${runId}`),

  /** 获取可用节点类型 */
  nodeTypes: () => service.get("/api/workflows/meta/node-types"),
};
