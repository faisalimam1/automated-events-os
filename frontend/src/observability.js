/**
 * observability.js
 * ----------------
 * Initialize Sentry on the frontend when VITE_SENTRY_DSN is set.
 * No-op otherwise — production builds without the DSN skip the import.
 *
 * Lazy import so users without the SDK installed still get a working build.
 */
export async function initSentry() {
  const dsn = import.meta.env.VITE_SENTRY_DSN
  if (!dsn) return false
  try {
    const Sentry = await import('@sentry/react')
    Sentry.init({
      dsn,
      environment: import.meta.env.VITE_ENV || import.meta.env.MODE,
      tracesSampleRate: Number(import.meta.env.VITE_SENTRY_TRACES_SAMPLE_RATE || 0),
      sendDefaultPii: false,
    })
    return true
  } catch (err) {
    // Don't break the app over missing SDK.
    console.warn('[sentry] init failed', err)
    return false
  }
}
