// Sends the page's errors and traces to Sentry. The server writes the settings
// into the page, and a page whose server has no Sentry project for it sends
// nothing.

;(() => {
  const settings = JSON.parse(document.getElementById('monitoring-settings').textContent)
  if (!settings.dsn) return

  Sentry.init({
    dsn: settings.dsn,
    environment: settings.environment,
    release: settings.release ?? undefined,
    integrations: [Sentry.browserTracingIntegration(), Sentry.replayIntegration()],
    // A page load is a handful of requests a day, so every one is kept. The
    // trace carries on into the server's, since the API is on the same origin.
    tracesSampleRate: 1.0,
    // A replay is kept only for a session that hit an error. Replay masks all
    // text by default, so the weights on screen stay out of it.
    replaysSessionSampleRate: 0,
    replaysOnErrorSampleRate: 1.0,
  })
})()
