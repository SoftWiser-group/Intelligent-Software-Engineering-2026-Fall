// Presentation is best-effort: a missing receipt or a faulty observer must never
// affect the tool result, the provider stream, or the result of a retry.
export function publishPetEvent(publish, sessionId, callId, summary, executionToken) {
  if (!publish || !sessionId || !callId) return
  try {
    const event = { sessionId, callId, ...summary() }
    if (executionToken) event.executionToken = executionToken
    publish(event)?.catch?.(() => {})
  } catch { /* The desktop companion is optional. */ }
}
