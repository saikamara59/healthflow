import { test, expect } from '../fixtures'

// HF-4: the "Prefill from client" pickers in Compare Plans, Estimate Costs, and
// Check Network offer only the Broker's own active Clients.
//
// For an admin, plain GET /clients returns every Broker's Clients, while
// /clients?linkable=true returns only the admin's own. e2e has no admin account,
// so the plain directory is answered here the way the server answers an admin,
// with another Broker's Client in it; the picker must never show that Client.
// The server's admin scoping of ?linkable=true is covered by
// healthflow/tests/api/test_linkable_clients.py.

const TOOLS = [
  { name: 'Compare Plans', path: '/compare' },
  { name: 'Estimate Costs', path: '/calculator' },
  { name: 'Check Network', path: '/network' },
]

const OWN_CLIENT = {
  id: '00000000-0000-4000-8000-000000000001', full_name: 'Picker Own Client', zip_code: '10001',
  age: 68, income_level: 'medium', doctors: [], prescriptions: [], procedures: [], archived_at: null,
}
const OTHER_BROKERS_CLIENT = {
  ...OWN_CLIENT, id: '00000000-0000-4000-8000-000000000002', full_name: 'Other Broker Client',
}

async function answerAsAdmin(page) {
  await page.route(/\/clients(\?.*)?$/, (route) => {
    if (route.request().method() !== 'GET') return route.continue()
    const linkable = new URL(route.request().url()).searchParams.get('linkable') === 'true'
    return route.fulfill({ json: linkable ? [OWN_CLIENT] : [OWN_CLIENT, OTHER_BROKERS_CLIENT] })
  })
}

for (const tool of TOOLS) {
  test(`${tool.name} picker lists only the Broker's own Clients`, async ({ authedPage }) => {
    await answerAsAdmin(authedPage)
    await authedPage.goto(tool.path)

    const picker = authedPage.getByLabel('Prefill from client')
    await expect(picker.locator('option', { hasText: 'Picker Own Client' })).toHaveCount(1)
    await expect(picker.locator('option', { hasText: 'Other Broker Client' })).toHaveCount(0)
  })
}
