import type { Router } from "vue-router";

export function initSentry(router: Router) {
  const dsn = import.meta.env.VITE_SENTRY_DSN as string | undefined;

  if (!dsn) {
    console.info("[Sentry] 未配置 SENTRY_DSN，跳过初始化");
    return;
  }

  import("@sentry/vue")
    .then((Sentry) => {
      const { init, browserTracingIntegration } = Sentry;

      init({
        dsn,
        environment: import.meta.env.MODE,
        release: import.meta.env.VITE_APP_VERSION || "1.0.0",
        integrations: [
          browserTracingIntegration({
            router,
          }),
        ],
        tracesSampleRate: import.meta.env.PROD ? 0.1 : 1.0,
        logErrors: true,
        sendDefaultPii: false,
        beforeSend(event) {
          // 脱敏处理
          if (event.user) {
            delete event.user.email;
            delete event.user.username;
          }
          return event;
        },
      });

      console.info("[Sentry] 监控已初始化");
    })
    .catch((err) => {
      console.warn("[Sentry] 初始化失败:", err);
    });
}
