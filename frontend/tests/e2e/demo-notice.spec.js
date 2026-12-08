import { test, expect } from '../fixtures'

// HF-1: the public Demo tells visitors to enter invented information only, and
// that what they enter is removed each night. Staging and Production never show
// it. /config is answered here so the test does not depend on how the e2e
// backend was started; GET /config itself is covered by test_free_text_agents.py.

const NOTICE = /Enter invented information only, never real client details/
const RESET = /removed each night/

function answerConfig(page, demo) {
  return page.route('**/config', (route) => route.fulfill({ json: { demo, free_text_agents_enabled: true } }))
}

test('sign-up in the Demo tells visitors to use invented information', async ({ page }) => {
  await answerConfig(page, true)
  await page.goto('/login?mode=register')
  await expect(page.getByText(NOTICE)).toBeVisible()
  await expect(page.getByText(RESET)).toBeVisible()
})

test('a failed /config is retried, so the Demo notice still appears', async ({ page }) => {
  let calls = 0
  await page.route('**/config', (route) => {
    calls += 1
    return calls === 1
      ? route.fulfill({ status: 500, body: 'unavailable' })
      : route.fulfill({ json: { demo: true, free_text_agents_enabled: true } })
  })
  await page.goto('/login?mode=register')
  // The first retry waits one second.
  await expect(page.getByText(NOTICE)).toBeVisible({ timeout: 5000 })
  expect(calls).toBeGreaterThanOrEqual(2)
})

const DEMO_FORMS = [
  { name: 'Add Client', path: '/clients/new' },
  { name: 'Explain Coverage', path: '/translator' },
  { name: 'Draft Appeal', path: '/appeals' },
]

for (const form of DEMO_FORMS) {
  test(`${form.name} shows the Demo notice on the form and in the workspace banner`, async ({ authedPage }) => {
    await answerConfig(authedPage, true)
    await authedPage.goto(form.path)
    // One inline on the form, one in the banner every workspace page carries.
    await expect(authedPage.getByTestId('demo-notice')).toHaveCount(2)
    await expect(authedPage.getByTestId('demo-notice').first()).toContainText(RESET)
  })
}

test('outside the Demo sign-up shows no notice', async ({ page }) => {
  await answerConfig(page, false)
  await page.goto('/login?mode=register')
  await expect(page.getByRole('heading', { name: 'Create your workspace' })).toBeVisible()
  await expect(page.getByText(NOTICE)).toHaveCount(0)
})

test('outside the Demo the workspace shows no notice', async ({ authedPage }) => {
  await answerConfig(authedPage, false)
  await authedPage.goto('/clients/new')
  await expect(authedPage.getByRole('button', { name: /create client/i })).toBeVisible()
  await expect(authedPage.getByTestId('demo-notice')).toHaveCount(0)
})
