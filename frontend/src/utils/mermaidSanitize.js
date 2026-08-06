// Simple sanitizer to fix common AI-generated Mermaid syntax errors: bracket
// labels containing spaces or special characters must be quoted or Mermaid's
// parser rejects them.
export function sanitizeChart(text) {
  return text.replace(/\[(.*?)\]/g, (match, content) => {
    if (content.includes(' ') || /[^a-zA-Z0-9]/.test(content)) {
      return `["${content.replace(/"/g, '')}"]`;
    }
    return match;
  });
}
