import { test, expect } from '../fixtures'

// HF-2: when an environment switches off the agents that read free text, the
// workspace explains it on each of those Tools instead of failing on submit,
// and the structured Tools are unaffected. The server's refusal is covered by
// healthflow/tests/api/test_free_text_agents.py; /config is answered here so the
// test does not depend on how the e2e backend was started.

const FREE_TEXT_TOOLS = [
  { name: 'Explain Coverage', path: '/translator' },
  { name: 'Draft Appeal', path: '/appeals' },
  { name: 'Ask HealthFlow', path: '/ask' },
]

function answerConfig(page, config) {
  return page.route('**/config', (route) => route.fulfill({ json: { demo: false, ...config } }))
}

for (const tool of FREE_TEXT_TOOLS) {
  test(`${tool.name} explains it is switched off`, async ({ authedPage }) => {
    await answerConfig(authedPage, { free_text_agents_enabled: false })
    await authedPage.goto(tool.path)
    await expect(authedPage.getByTestId('free-text-agent-off')).toBeVisible()
    await expect(authedPage.getByRole('heading', { name: `${tool.name} is switched off here` })).toBeVisible()
    await expect(authedPage.locator('textarea')).toHaveCount(0)
  })
}

test('Explain Coverage is available when the agents are on', async ({ authedPage }) => {
  await answerConfig(authedPage, { free_text_agents_enabled: true })
  await authedPage.goto('/translator')
  await expect(authedPage.getByLabel('Summary of Benefits text')).toBeVisible()
  await expect(authedPage.getByTestId('free-text-agent-off')).toHaveCount(0)
})

test('Compare Plans still works when the free-text agents are off', async ({ authedPage }) => {
  await answerConfig(authedPage, { free_text_agents_enabled: false })
  await authedPage.goto('/compare')
  await expect(authedPage.getByLabel('Prefill from client')).toBeVisible()
  await expect(authedPage.getByTestId('free-text-agent-off')).toHaveCount(0)
})
