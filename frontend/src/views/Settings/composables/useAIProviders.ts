/**
 * useAIProviders
 *
 * 供应商+模型分层配置的状态管理和 API 调用 composable。
 * 对应后端 /api/v1/ai/providers 接口体系。
 */
import { ref, computed, getCurrentScope, onScopeDispose } from 'vue'
import { ElMessage } from 'element-plus'
import {
    decideUnauthorized401,
    markSessionExpired,
} from '@/utils/auth-expiry'
import { createLogger } from '@/utils/logger'

const log = createLogger('useAIProviders')

// ─── 类型定义 ────────────────────────────────────────────────────────────────

export interface ProviderModel {
    id: number
    provider_id: number
    model_id: string
    display_name: string
    group_name?: string
    context_length: number
    max_output: number
    input_price: number
    output_price: number
    default_temperature: number
    is_enabled: boolean
    is_default: boolean
    is_builtin: boolean
    sort_order: number
}

export interface Provider {
    // 后端契约：始终为 DB 整数主键（见 ai_provider_service._provider_to_dict）
    id: number
    provider_key: string
    display_name: string
    base_url?: string
    website?: string
    docs_url?: string
    is_enabled: boolean
    enabled: boolean
    is_default: boolean
    is_builtin: boolean
    has_api_key: boolean
    needs_secret_key: boolean
    sort_order: number
    models: ProviderModel[]
    enabled_model_count: number
    // 可删除：非内置、非默认、有数字 ID
    can_delete?: boolean
    // 编辑态临时字段（不来自服务端）
    api_key?: string
    secret_key?: string
}

// ─── Composable ───────────────────────────────────────────────────────────────

export function useAIProviders() {
    const providers = ref<Provider[]>([])
    const selectedProviderId = ref<number | null>(null)
    const loading = ref(false)
    const testingProviderId = ref<number | null>(null)

    // 卸载守卫：组件卸载（effect scope 销毁）后返回的请求不再弹 toast，
    // 避免用户快速切页时的竞态误报（N3 验收项）。
    // 必须在 setup 同步阶段注册，故放在函数体顶层而非 fetch 内部。
    let isDisposed = false
    if (getCurrentScope()) {
        onScopeDispose(() => { isDisposed = true })
    }

    const selectedProvider = computed(
        () => providers.value.find(p => p.id === selectedProviderId.value) ?? null
    )

    // ── API 辅助 ──────────────────────────────────────────────────────────────

    async function request<T = any>(
        url: string,
        options: RequestInit = {}
    ): Promise<T> {
        const token = localStorage.getItem('token')
        const resp = await fetch(url, {
            headers: {
                'Content-Type': 'application/json',
                ...(token ? { Authorization: `Bearer ${token}` } : {}),
            },
            ...options,
        })
        const json = await resp.json()
        if (!resp.ok || json.status === 'error') {
            // N3：把 HTTP 状态码挂到 error 上，下游才能区分
            // 401（认证未就绪/会话过期）与 500（真故障）——此前只 throw message 丢失了状态码。
            const err = new Error(json.message ?? json.detail ?? '请求失败') as Error & { status?: number }
            err.status = resp.status
            throw err
        }
        return json.data ?? json
    }

    // ── 供应商操作 ─────────────────────────────────────────────────────────────

    async function fetchProviders() {
        loading.value = true
        try {
            const rawData = await request<any[]>('/api/v1/ai/providers')
            
            // 数据适配：将后端旧格式转为前端新格式
            providers.value = rawData.map((p: any) => ({
                id: p.id,
                provider_key: p.provider_key || p.id, // 使用 id 作为 provider_key
                display_name: p.display_name || p.name || p.id,
                name: p.name,
                base_url: p.base_url,
                website: p.website,
                docs_url: p.docs_url,
                is_enabled: p.is_enabled ?? true,
                enabled: p.is_enabled ?? true,
                is_default: p.is_default ?? false,
                is_builtin: p.is_builtin ?? true, // 旧 API 返回的都是内置
                has_api_key: p.has_api_key ?? false,
                needs_secret_key: p.requires_secret_key ?? false,
                sort_order: p.sort_order ?? 0,
                enabled_model_count: Array.isArray(p.models) ? p.models.length : 0,
                monthly_cost: p.monthly_cost,
                // 旧格式 models 是字符串数组，需要转换
                models: Array.isArray(p.models) 
                    ? p.models.map((m: any, idx: number) => {
                        const modelId = typeof m === 'string' ? m : m.model_id
                        return {
                            id: typeof m === 'object' ? m.id : idx + 1,
                            model_id: modelId,
                            display_name: typeof m === 'object' ? m.display_name : modelId,
                            group_name: typeof m === 'object' ? m.group_name : undefined,
                            context_length: typeof m === 'object' ? m.context_length : 0,
                            input_price: typeof m === 'object' ? m.input_price : 0,
                            output_price: typeof m === 'object' ? m.output_price : 0,
                            is_enabled: typeof m === 'object' ? m.is_enabled : true,
                            is_default: typeof m === 'object' ? m.is_default : false,
                            is_builtin: true,
                        }
                    })
                    : []
            }))
            
            // 计算 can_delete：非内置、非默认、有数字 ID 才可删除
            providers.value.forEach(p => {
                p.can_delete = !p.is_builtin && !p.is_default && typeof p.id === 'number'
            })
            
            // 默认选中第一个
            if (!selectedProviderId.value && providers.value.length > 0) {
                selectedProviderId.value = providers.value[0].id
            }
        } catch (e: any) {
            // N3：区分「认证未就绪/会话过期」与「真故障」，且卸载后不弹。
            // - 已卸载 ⇒ 竞态误报，仅记日志，不弹 toast。
            // - 401 且请求没带 token ⇒ 路由进入首帘认证态尚未就绪，静默（不弹「加载供应商失败」）。
            // - 401 但带了 token ⇒ token 确实失效，走登录页常驻横幅提示重新登录（不重复弹 toast）。
            // - 其余（500/网络断开）⇒ 真故障，仍弹错误提示，不静默吞掉。
            const status = e?.status
            if (status === 401) {
                const decision = decideUnauthorized401({
                    requestHadToken: Boolean(localStorage.getItem('token')),
                })
                if (decision === 'session_expired') {
                    markSessionExpired()
                }
                log.error('加载供应商：认证未就绪/会话过期（401）', e)
            } else if (!isDisposed) {
                ElMessage.error(`加载供应商失败: ${e?.message ?? '请求失败'}`)
                log.error('加载供应商失败', e)
            } else {
                log.error('加载供应商失败（组件已卸载，静默）', e)
            }
        } finally {
            loading.value = false
        }
    }

    async function updateProviderKey(
        providerId: number,
        data: { api_key?: string; secret_key?: string; base_url?: string }
    ) {
        try {
            await request(`/api/v1/ai/providers/${providerId}`, {
                method: 'PUT',
                body: JSON.stringify(data),
            })
            ElMessage.success('API Key 保存成功')
            await fetchProviders()
        } catch (e: any) {
            ElMessage.error(`保存失败: ${e.message}`)
        }
    }

    async function toggleProvider(providerId: number, isEnabled: boolean) {
        try {
            await request(`/api/v1/ai/providers/${providerId}/toggle`, {
                method: 'PATCH',
                body: JSON.stringify({ is_enabled: isEnabled }),
            })
            const p = providers.value.find(x => x.id === providerId)
            if (p) p.is_enabled = isEnabled
            ElMessage.success(isEnabled ? '供应商已启用' : '供应商已禁用')
        } catch (e: any) {
            ElMessage.error(`操作失败: ${e.message}`)
        }
    }

    async function testProvider(providerId: number) {
        testingProviderId.value = providerId
        try {
            const result = await request<{ success: boolean; message: string; response_time: number }>(
                `/api/v1/ai/providers/${providerId}/test`,
                { method: 'POST' }
            )
            if (result.success) {
                ElMessage.success(`✅ 连接成功 (${result.response_time}s)`)
            } else {
                ElMessage.warning(`⚠️ ${result.message}`)
            }
        } catch (e: any) {
            ElMessage.error(`连接测试失败: ${e.message}`)
        } finally {
            testingProviderId.value = null
        }
    }

    async function createProvider(data: Partial<Provider>) {
        try {
            const created = await request<Provider>('/api/v1/ai/providers', {
                method: 'POST',
                body: JSON.stringify(data),
            })
            providers.value.push(created)
            selectedProviderId.value = created.id
            ElMessage.success('自定义供应商已创建')
        } catch (e: any) {
            ElMessage.error(`创建失败: ${e.message}`)
        }
    }

    async function deleteProvider(providerId: number) {
        try {
            await request(`/api/v1/ai/providers/${providerId}`, { method: 'DELETE' })
            providers.value = providers.value.filter(p => p.id !== providerId)
            if (selectedProviderId.value === providerId) {
                selectedProviderId.value = providers.value[0]?.id ?? null
            }
            ElMessage.success('供应商已删除')
        } catch (e: any) {
            ElMessage.error(`删除失败: ${e.message}`)
        }
    }

    // ── 模型操作 ──────────────────────────────────────────────────────────────

    async function toggleModel(providerId: number, modelId: number, isEnabled: boolean) {
        try {
            await request(`/api/v1/ai/providers/${providerId}/models/${modelId}/toggle`, {
                method: 'PATCH',
                body: JSON.stringify({ is_enabled: isEnabled }),
            })
            const provider = providers.value.find(p => p.id === providerId)
            if (provider) {
                const model = provider.models.find(m => m.id === modelId)
                if (model) {
                    model.is_enabled = isEnabled
                    provider.enabled_model_count = provider.models.filter(m => m.is_enabled).length
                }
            }
        } catch (e: any) {
            ElMessage.error(`操作失败: ${e.message}`)
        }
    }

    async function setDefaultModel(providerId: number, modelId: number) {
        try {
            await request(`/api/v1/ai/providers/${providerId}/models/${modelId}/set-default`, {
                method: 'POST',
            })
            const provider = providers.value.find(p => p.id === providerId)
            if (provider) {
                provider.models.forEach(m => (m.is_default = m.id === modelId))
            }
            ElMessage.success('默认模型已更新')
        } catch (e: any) {
            ElMessage.error(`设置失败: ${e.message}`)
        }
    }

    async function addModel(providerId: number, data: Partial<ProviderModel>) {
        try {
            const model = await request<ProviderModel>(
                `/api/v1/ai/providers/${providerId}/models`,
                { method: 'POST', body: JSON.stringify(data) }
            )
            const provider = providers.value.find(p => p.id === providerId)
            if (provider) {
                provider.models.push(model)
                if (model.is_enabled) provider.enabled_model_count++
            }
            ElMessage.success('模型已添加')
            return model
        } catch (e: any) {
            ElMessage.error(`添加失败: ${e.message}`)
            return null
        }
    }

    async function deleteModel(providerId: number, modelId: number) {
        try {
            await request(`/api/v1/ai/providers/${providerId}/models/${modelId}`, { method: 'DELETE' })
            const provider = providers.value.find(p => p.id === providerId)
            if (provider) {
                const model = provider.models.find(m => m.id === modelId)
                if (model?.is_enabled) provider.enabled_model_count--
                provider.models = provider.models.filter(m => m.id !== modelId)
            }
            ElMessage.success('模型已删除')
        } catch (e: any) {
            ElMessage.error(`删除失败: ${e.message}`)
        }
    }

    return {
        // 状态
        providers,
        selectedProviderId,
        selectedProvider,
        loading,
        testingProviderId,
        // 供应商操作
        fetchProviders,
        updateProviderKey,
        toggleProvider,
        testProvider,
        createProvider,
        deleteProvider,
        // 模型操作
        toggleModel,
        setDefaultModel,
        addModel,
        deleteModel,
    }
}
