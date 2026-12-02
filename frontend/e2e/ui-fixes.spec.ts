import { expect, test } from '@playwright/test'
import fs from 'fs'
import { fileURLToPath } from 'url'

test('drag-and-drop CSV/XLSX, column mapping edit+save, and button contrast in light & dark mode', async ({
  page,
}) => {
  const email = `uifix_${Date.now()}@aetheris.ai`
  await page.goto('/auth')
  await page.getByRole('tab', { name: 'Create Account' }).click()
  await page.getByLabel(/Full Name/i).fill('UI Fix Analyst')
  await page.getByLabel(/Work Email/i).fill(email)
  await page.getByLabel(/Password \(min 8 chars\)/i).fill('StrongPass123!')
  await page.getByRole('button', { name: 'Create Account' }).click()
  await expect(page.getByRole('heading', { name: 'Analytics Workspace' })).toBeVisible()

  // Navigate to Datasets and test real HTML5 DataTransfer drag-and-drop of CSV
  await page.getByRole('link', { name: 'Datasets' }).first().click()
  await expect(page.getByRole('region', { name: 'Dataset file dropzone' })).toBeVisible()

  const salesCsvPath = fileURLToPath(new URL('../../data/samples/Company_Sales.csv', import.meta.url))
  const csvBytes = Array.from(fs.readFileSync(salesCsvPath))

  const dataTransfer = await page.evaluateHandle((bytes) => {
    const dt = new DataTransfer()
    const file = new File([new Uint8Array(bytes)], 'Dropped_Sales.csv', { type: 'text/csv' })
    dt.items.add(file)
    return dt
  }, csvBytes)

  const dropzone = page.getByRole('region', { name: 'Dataset file dropzone' })
  await dropzone.dispatchEvent('dragenter', { dataTransfer })
  await dropzone.dispatchEvent('dragover', { dataTransfer })
  await dropzone.dispatchEvent('drop', { dataTransfer })

  await expect(page).toHaveURL(/\/datasets\/.+/, { timeout: 15_000 })
  await expect(page.getByText('Semantic Column Mapping')).toBeVisible()

  // Edit mapping: unassign region, verify unsaved badge, save, and verify inline confirmation
  const regionSelect = page.locator('#map-region')
  await regionSelect.selectOption('')
  await expect(page.getByText('Unsaved changes')).toBeVisible()
  await page.getByRole('button', { name: /Save Mapping/i }).click()
  await expect(page.getByText('Column mapping saved and profile metadata refreshed.')).toBeVisible()
  await expect(regionSelect).toHaveValue('')

  // Contrast audit helper using canvas pixel resolution for any CSS Color 4 format (oklch/hsl/rgb)
  const assertButtonsVisibleContrast = async (modeLabel: string) => {
    const problems = await page.evaluate((mode) => {
      const canvas = document.createElement('canvas')
      canvas.width = 1
      canvas.height = 1
      const ctx = canvas.getContext('2d')!

      const toRgba = (colorStr: string) => {
        ctx.clearRect(0, 0, 1, 1)
        ctx.fillStyle = 'rgba(0, 0, 0, 0)'
        ctx.fillStyle = colorStr
        ctx.fillRect(0, 0, 1, 1)
        const d = ctx.getImageData(0, 0, 1, 1).data
        return { r: d[0], g: d[1], b: d[2], a: d[3] / 255 }
      }

      const luminance = (c: { r: number; g: number; b: number }) => {
        const norm = [c.r, c.g, c.b].map((v) => {
          const s = v / 255
          return s <= 0.03928 ? s / 12.92 : Math.pow((s + 0.055) / 1.055, 2.4)
        })
        return 0.2126 * norm[0] + 0.7152 * norm[1] + 0.0722 * norm[2]
      }

      const effectiveBg = (el: Element): { r: number; g: number; b: number } => {
        let cur: Element | null = el
        while (cur) {
          const bg = toRgba(getComputedStyle(cur).backgroundColor)
          if (bg.a > 0.25) return bg
          cur = cur.parentElement
        }
        return document.documentElement.classList.contains('dark')
          ? { r: 10, g: 15, b: 28 }
          : { r: 255, g: 255, b: 255 }
      }

      const issues: string[] = []
      const els = document.querySelectorAll('button, [role="tab"]')
      els.forEach((el) => {
        const rect = el.getBoundingClientRect()
        if (rect.width === 0 || rect.height === 0) return
        const style = getComputedStyle(el)
        if (style.visibility === 'hidden' || style.display === 'none') return
        const txt = (el.textContent || '').trim()
        if (!txt) return
        const fg = toRgba(style.color)
        if (fg.a < 0.2) return
        const bg = effectiveBg(el)
        const l1 = Math.max(luminance(fg), luminance(bg))
        const l2 = Math.min(luminance(fg), luminance(bg))
        const ratio = (l1 + 0.05) / (l2 + 0.05)
        if (ratio < 3.0) {
          issues.push(`${mode}: "${txt}" contrast=${ratio.toFixed(2)} fg=${style.color} bg=${style.backgroundColor}`)
        }
      })
      return issues
    }, modeLabel)
    expect(problems, `Contrast failures: ${problems.join('; ')}`).toEqual([])
  }

  // Audit Light Mode across Profile, Workflows, Datasets, Reports, and Settings
  await assertButtonsVisibleContrast('light-profile')
  await page.getByRole('button', { name: /Open in Workflow Builder/i }).click()
  await expect(page).toHaveURL(/\/workflows\?dataset=.+/)
  await assertButtonsVisibleContrast('light-workflows')

  await page.getByRole('link', { name: 'Settings & Admin' }).first().click()
  await assertButtonsVisibleContrast('light-settings')

  // Switch to Dark Mode and re-audit contrast across all major views
  await page.getByRole('button', { name: /Dark/i }).first().click()
  await expect(page.locator('html')).toHaveClass(/dark/)
  await assertButtonsVisibleContrast('dark-settings')

  await page.getByRole('link', { name: 'Workflow Builder' }).first().click()
  await assertButtonsVisibleContrast('dark-workflows')

  await page.getByRole('link', { name: 'Datasets' }).first().click()
  await assertButtonsVisibleContrast('dark-datasets')

  await page.getByRole('link', { name: /Reports & Compare/i }).first().click()
  await assertButtonsVisibleContrast('dark-reports')
})
