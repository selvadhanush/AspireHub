// Consumes a StreamingResponse from /ask, /copilot/design, or
// /copilot/interview (plain chunked text, not SSE -- see
// backend/app/routers/{learning,copilot}.py's SOURCES_SENTINEL/ERROR_SENTINEL
// docstrings for the wire contract this mirrors).

const SOURCES_SENTINEL = '\n\n<<<SOURCES>>>';
const ERROR_SENTINEL = '\n\n<<<ERROR>>>';
// However chunks arrive, hold back this many trailing characters before
// calling onToken -- long enough that a sentinel split across two reads()
// calls can never be mistaken for answer text and rendered early.
const HOLDBACK = Math.max(SOURCES_SENTINEL.length, ERROR_SENTINEL.length);

/**
 * Reads `response`'s body incrementally, calling onToken(text) as answer
 * tokens arrive. Returns { sessionId, sources, error } once the stream ends:
 * sessionId from the X-Session-Id header (null if absent), sources parsed
 * from the trailing sources sentinel (null if absent, e.g. an interview
 * reply), error set if the stream ended with an in-band error marker
 * instead of completing normally.
 */
export async function streamChatResponse(response, onToken) {
  if (!response.ok) {
    const data = await response.json().catch(() => ({}));
    throw new Error(data.detail || `Request failed (${response.status})`);
  }

  const sessionIdHeader = response.headers.get('X-Session-Id');
  const sessionId = sessionIdHeader ? Number(sessionIdHeader) : null;

  const reader = response.body.getReader();
  const decoder = new TextDecoder();
  let buffer = '';
  let chunk = await reader.read();
  while (!chunk.done) {
    buffer += decoder.decode(chunk.value, { stream: true });
    if (buffer.length > HOLDBACK) {
      const safe = buffer.slice(0, buffer.length - HOLDBACK);
      buffer = buffer.slice(buffer.length - HOLDBACK);
      onToken(safe);
    }
    chunk = await reader.read();
  }
  buffer += decoder.decode();

  if (buffer.includes(SOURCES_SENTINEL)) {
    const [tail, payload] = buffer.split(SOURCES_SENTINEL);
    if (tail) onToken(tail);
    let sources;
    try {
      sources = JSON.parse(payload);
    } catch {
      sources = [];
    }
    return { sessionId, sources, error: null };
  }

  if (buffer.includes(ERROR_SENTINEL)) {
    const [tail, message] = buffer.split(ERROR_SENTINEL);
    if (tail) onToken(tail);
    return { sessionId, sources: null, error: message || 'The request failed.' };
  }

  if (buffer) onToken(buffer);
  return { sessionId, sources: null, error: null };
}
