import { onMounted, onUnmounted, ref } from 'vue'
import type { Ref } from 'vue'

/** One shared 30s clock for every SLA countdown on the page. */
const now = ref(Date.now())
let timer: ReturnType<typeof setInterval> | null = null
let consumers = 0

export function useNow(): Ref<number> {
  onMounted(() => {
    consumers += 1
    if (!timer) {
      now.value = Date.now()
      timer = setInterval(() => {
        now.value = Date.now()
      }, 30_000)
    }
  })

  onUnmounted(() => {
    consumers = Math.max(0, consumers - 1)
    if (consumers === 0 && timer) {
      clearInterval(timer)
      timer = null
    }
  })

  return now
}