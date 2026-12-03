import { createContext, useContext, useEffect, useState } from 'react'

// What this environment offers, from the public GET /config. Until it answers,
// assume Staging/Production defaults: no Demo notice, agents on. The server
// enforces the agent switch itself, so a slow /config never lets one run.
const DEFAULTS = { demo: false, free_text_agents_enabled: true }

const EnvironmentContext = createContext(DEFAULTS)

export function EnvironmentProvider({ children }) {
  const [environment, setEnvironment] = useState(DEFAULTS)
  useEffect(() => {
    let alive = true
    // Plain fetch, not the api client: this is read before sign-in, and a
    // refresh-and-retry on 401 would only add noise.
    fetch('/config')
      .then((response) => (response.ok ? response.json() : DEFAULTS))
      .then((data) => { if (alive) setEnvironment({ ...DEFAULTS, ...data }) })
      .catch(() => {})
    return () => { alive = false }
  }, [])
  return <EnvironmentContext.Provider value={environment}>{children}</EnvironmentContext.Provider>
}

export function useEnvironment() {
  return useContext(EnvironmentContext)
}
