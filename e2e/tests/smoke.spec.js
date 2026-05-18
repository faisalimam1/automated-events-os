// smoke.spec.js
//
// One happy-path test that hits the running app and the backend health
// endpoints. Keeps the e2e suite small enough to actually run.
import { test, expect } from '@playwright/test'

const API_URL = process.env.API_URL || 'http://localhost:8000'

test('homepage loads', async ({ page }) => {
  await page.goto('/')
  // Loose assertion — the brand name will be on the page somewhere.
  await expect(page).toHaveTitle(/Girl Geeks|GirlGeeks/i)
})

test('backend health endpoints respond', async ({ request }) => {
  const root = await request.get(`${API_URL}/`)
  expect(root.ok()).toBeTruthy()
  expect((await root.json()).status).toBe('ok')

  const healthz = await request.get(`${API_URL}/healthz`)
  expect(healthz.ok()).toBeTruthy()
})

test('leaderboard route is reachable', async ({ page }) => {
  // Hits the public, unauth route. Empty leaderboard is still a valid render.
  await page.goto('/leaderboard/test-event')
  await expect(page.getByRole('heading')).toContainText(/leaderboard/i)
})
