let counter = 0

function token(length = 8): string {
  if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
    return crypto.randomUUID().replace(/-/g, '').slice(0, length)
  }
  return Math.random().toString(16).slice(2, 2 + length)
}

export function newSessionId(): string {
  return `sess-${token(8)}`
}

export function uid(prefix = 't'): string {
  counter += 1
  return `${prefix}-${Date.now().toString(36)}-${counter}`
}