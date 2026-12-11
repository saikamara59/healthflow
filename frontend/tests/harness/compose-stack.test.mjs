// Harness tests for the e2e Docker stack setup (node --test, no Docker needed).
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { readFileSync } from 'node:fs'
import { dirname, join } from 'node:path'
import { fileURLToPath } from 'node:url'
import {
  COMPOSE_FILES, MISSING_TOKEN_MESSAGE, agentsToken, composeEnv, downArgs, seedArgs, upArgs,
} from '../compose-stack.js'

const TOKEN = 'ghp_example_token_value'

function recorder() {
  const lines = []
  return { lines, log: (message) => lines.push(String(message)) }
}

test('an explicit HEALTHFLOW_AGENTS_TOKEN wins and the GitHub CLI is not asked', () => {
  let asked = false
  const { lines, log } = recorder()
  const token = agentsToken({
    env: { HEALTHFLOW_AGENTS_TOKEN: TOKEN },
    runGhAuthToken: () => { asked = true; return { status: 0, stdout: 'other' } },
    log,
  })
  assert.equal(token, TOKEN)
  assert.equal(asked, false)
  assert.deepEqual(lines, [])
})

test('without the variable it falls back to the GitHub CLI login and never logs the token', () => {
  const { lines, log } = recorder()
  const token = agentsToken({ env: {}, runGhAuthToken: () => ({ status: 0, stdout: `${TOKEN}\n` }), log })
  assert.equal(token, TOKEN)
  assert.equal(lines.length, 1)
  assert.ok(lines.every((line) => !line.includes(TOKEN)), 'the token must never be logged')
})

test('with neither source it stops with instructions instead of a failed Docker build', () => {
  const { log } = recorder()
  assert.throws(
    () => agentsToken({ env: {}, runGhAuthToken: () => ({ status: 1, stdout: '' }), log }),
    { message: MISSING_TOKEN_MESSAGE },
  )
  assert.throws(
    () => agentsToken({ env: {}, runGhAuthToken: () => ({ status: 0, stdout: '   \n' }), log }),
    { message: MISSING_TOKEN_MESSAGE },
  )
})

test('every run rebuilds the services and the seed image', () => {
  assert.ok(upArgs().includes('--build'), 'services must be rebuilt')
  assert.deepEqual(seedArgs().slice(-4), ['run', '--rm', '--build', 'seed'])
})

// The base docker-compose.yml refuses to start without the secrets it marks
// `${VAR:?...}`, and Compose checks that before docker-compose.test.yml's values
// apply. So setup and teardown must both supply every one of them.
const here = dirname(fileURLToPath(import.meta.url))
const baseCompose = readFileSync(join(here, '../../../docker-compose.yml'), 'utf8')
const testCompose = readFileSync(join(here, '../../../docker-compose.test.yml'), 'utf8')
const requiredVars = [...baseCompose.matchAll(/\$\{(\w+):\?/g)].map((match) => match[1])

test('the compose env supplies every variable docker-compose.yml requires', () => {
  assert.ok(requiredVars.length > 0, 'expected docker-compose.yml to require some variables')
  const env = composeEnv({})
  for (const name of requiredVars) assert.ok(env[name], `${name} must be set for docker compose`)
})

test('the compose env uses the test-only values from docker-compose.test.yml', () => {
  const env = composeEnv({})
  for (const name of requiredVars) {
    assert.ok(testCompose.includes(`${name}=${env[name]}`), `${name} must match docker-compose.test.yml`)
  }
})

test('values already in the environment are kept, and the agents token passes through', () => {
  const env = composeEnv({ JWT_SECRET: 'from-shell', HEALTHFLOW_AGENTS_TOKEN: TOKEN })
  assert.equal(env.JWT_SECRET, 'from-shell')
  assert.equal(env.HEALTHFLOW_AGENTS_TOKEN, TOKEN)
})

test('teardown removes the test stack and its volumes', () => {
  assert.deepEqual(downArgs(), ['compose', ...COMPOSE_FILES, 'down', '-v', '--remove-orphans'])
})
