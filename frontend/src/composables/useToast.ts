import { reactive } from 'vue'

export type ToastTone = 'success' | 'error' | 'info'

export interface ToastItem {
  id: number
  tone: ToastTone
  message: string
}

const toasts = reactive<ToastItem[]>([])
let seq = 0

export function pushToast(message: string, tone: ToastTone = 'info'): void {
  seq += 1
  const item: ToastItem = { id: seq, tone, message }
  toasts.push(item)
  window.setTimeout(() => {
    removeToast(item.id)
  }, 3600)
}

export function removeToast(id: number): void {
  const index = toasts.findIndex((item) => item.id === id)
  if (index >= 0) toasts.splice(index, 1)
}

export function useToast(): {
  toasts: ToastItem[]
  push: (message: string, tone?: ToastTone) => void
  remove: (id: number) => void
} {
  return { toasts, push: pushToast, remove: removeToast }
}