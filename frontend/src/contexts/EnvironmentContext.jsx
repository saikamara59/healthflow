import { createContext, useContext, useEffect, useState } from 'react'

// What this environment offers, from the public GET /config. Until it answers,
// assume Staging/Production defaults: no Demo notice, agents on. The server
// enforces the agent switch itself, so a slow /config never lets one run.
const DEFAULTS = { demo: false, free_text_agents_enabled: true }

const EnvironmentContext = createContext(DEFAULTS)

// A failed /config would otherwise hide the Demo notice until the visitor
// reloads. Each attempt times out, so a hung request is retried too; retries
// back off to every 30 seconds and continue until /config answers.
const RETRY_DELAYS_MS = [1000, 2000, 4000, 8000, 16000, 30000]
const ATTEMPT_TIMEOUT_MS = 10000

export function EnvironmentProvider({ children }) {
  const [environment, setEnvironment] = useState(DEFAULTS)
  useEffect(() => {
    let alive = true
    let retryTimer
    let controller
    const load = (attempt) => {
      controller = new AbortController()
      const abortTimer = setTimeout(() => controller.abort(), ATTEMPT_TIMEOUT_MS)
      // Plain fetch, not the api client: this is read before sign-in, and a
      // refresh-and-retry on 401 would only add noise.
      fetch('/config', { signal: controller.signal })
        .then((response) => {
          if (!response.ok) throw new Error(`GET /config ${response.status}`)
          return response.json()
        })
        .then((data) => { if (alive) setEnvironment({ ...DEFAULTS, ...data }) })
        .catch(() => {
          if (!alive) return
          const delay = RETRY_DELAYS_MS[Math.min(attempt, RETRY_DELAYS_MS.length - 1)]
          retryTimer = setTimeout(() => load(attempt + 1), delay)
        })
        .finally(() => clearTimeout(abortTimer))
    }
    load(0)
    return () => {
      alive = false
      clearTimeout(retryTimer)
      controller?.abort()
    }
  }, [])
  return <EnvironmentContext.Provider value={environment}>{children}</EnvironmentContext.Provider>
}

export function useEnvironment() {
  return useContext(EnvironmentContext)
}
