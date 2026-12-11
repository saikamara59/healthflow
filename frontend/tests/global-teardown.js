import { spawnSync } from 'node:child_process'
import { composeEnv, downArgs } from './compose-stack.js'

export default async function globalTeardown() {
  console.log('🐳 Tearing down docker-compose test stack...')
  const result = spawnSync('docker', downArgs(), { stdio: 'inherit', env: composeEnv(process.env) })
  // A failed teardown leaves the stack holding ports 80, 6379 and 8000, so say so.
  if (result.status !== 0) {
    console.error(`⚠️  docker compose down failed with exit code ${result.status}; the test stack may still be running`)
  }
}
