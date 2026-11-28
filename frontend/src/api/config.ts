/**
 * Single switch for data source.
 *
 * Backend ready → change USE_MOCK to false. Nothing else in the UI changes;
 * vite.config.ts already proxies /api to http://localhost:8000.
 */
export const USE_MOCK = false

/** Prefix for every HTTP call; the Vite dev server proxies it to FastAPI. */
export const API_BASE = '/api'

/** Simulated network latency range for the mock layer (ms). */
export const MOCK_DELAY_MIN_MS = 280
export const MOCK_DELAY_MAX_MS = 620