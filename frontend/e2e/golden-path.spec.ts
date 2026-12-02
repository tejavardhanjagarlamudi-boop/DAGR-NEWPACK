import { expect, test } from '@playwright/test'
import { fileURLToPath } from 'url'

test('golden path: register -> upload -> plan -> run -> results -> Q&A -> PDF report', async ({
  page,
}) => {
  const email = `e2e_${Date.now()}@aetheris.ai`
  await page.goto('/auth')

  // Switch to Create Account tab & register
  await page.getByRole('tab', { name: 'Create Account' }).click()
  await page.getByLabel(/Full Name/i).fill('E2E Golden User')
  await page.getByLabel(/Work Email/i).fill(email)
  await page.getByLabel(/Password \(min 8 chars\)/i).fill('StrongPass123!')
  await page.getByRole('button', { name: 'Create Account' }).click()

  await expect(page.getByRole('heading', { name: 'Analytics Workspace' })).toBeVisible()

  // Go to Datasets & upload Company_Sales.csv
  await page.getByRole('link', { name: 'Datasets' }).first().click()
  await expect(page.getByRole('heading', { name: 'Datasets Library' })).toBeVisible()

  const salesCsv = fileURLToPath(new URL('../../data/samples/Company_Sales.csv', import.meta.url))
  await page.locator('input[type="file"]').setInputFiles(salesCsv)

  await expect(page).toHaveURL(/\/datasets\/.+/)
  await expect(page.getByText('Semantic Column Mapping')).toBeVisible()

  // Plan & launch LangGraph workflow
  await page.getByRole('button', { name: /Open in Workflow Builder/i }).click()
  await expect(page).toHaveURL(/\/workflows\?dataset=.+/)
  await expect(page.locator('#wf-dataset')).not.toHaveValue('')
  await page.getByRole('button', { name: /Generate AI Plan/i }).click()
  await expect(page.getByText(/Planner:/i)).toBeVisible()

  await page.getByRole('button', { name: /Run Workflow/i }).click()
  await expect(page).toHaveURL(/\/runs\/.+/)

  // Wait for LangGraph run completion & open Results Dashboard
  const resultsBtn = page.getByRole('link', { name: /View Results Dashboard/i })
  await expect(resultsBtn).toBeVisible({ timeout: 45_000 })
  await resultsBtn.click()

  await expect(page).toHaveURL(/\/runs\/.+\/results/)
  await expect(page.getByText('Total Observed Revenue')).toBeVisible()
  await expect(page.getByText(/Winner \(lowest MAE\):/i)).toBeVisible()

  // Switch to Insights, Q&A & Scenario tab and ask grounded question
  await page.getByRole('tab', { name: /Insights, Q&A & Scenario/i }).click()
  await page
    .getByPlaceholder(/Ask: What is the best forecast model/i)
    .fill('What is the best forecast model and total revenue?')
  await page.getByRole('button', { name: 'Ask' }).click()
  await expect(page.getByText('Grounded Only')).toBeVisible()

  // Verify PDF report download endpoint works cleanly
  const pdfLink = page.getByRole('link', { name: /^PDF$/i })
  const href = await pdfLink.getAttribute('href')
  expect(href).toBeTruthy()
  const resp = await page.request.get(href!)
  expect(resp.status()).toBe(200)
  const buf = await resp.body()
  expect(buf.subarray(0, 4).toString()).toBe('%PDF')
})
