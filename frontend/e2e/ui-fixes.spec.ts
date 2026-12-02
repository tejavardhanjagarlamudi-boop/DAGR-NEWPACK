import { expect, test } from '@playwright/test'
import fs from 'fs'
import { fileURLToPath } from 'url'

function crc32(buf: Buffer): number {
  let c = 0xffffffff
  for (let i = 0; i < buf.length; i++) {
    c ^= buf[i]
    for (let k = 0; k < 8; k++) {
      c = (c >>> 1) ^ (c & 1 ? 0xedb88320 : 0)
    }
  }
  return (c ^ 0xffffffff) >>> 0
}

function buildMinimalBrokenDimXlsx(): number[] {
  const files: Array<{ name: string; content: Buffer }> = [
    {
      name: '[Content_Types].xml',
      content: Buffer.from(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
          '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' +
          '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>' +
          '<Default Extension="xml" ContentType="application/xml"/>' +
          '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>' +
          '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>' +
          '</Types>',
        'utf-8',
      ),
    },
    {
      name: '_rels/.rels',
      content: Buffer.from(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
          '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
          '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>' +
          '</Relationships>',
        'utf-8',
      ),
    },
    {
      name: 'xl/workbook.xml',
      content: Buffer.from(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
          '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">' +
          '<sheets><sheet name="Sales" sheetId="1" r:id="rId1"/></sheets>' +
          '</workbook>',
        'utf-8',
      ),
    },
    {
      name: 'xl/_rels/workbook.xml.rels',
      content: Buffer.from(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
          '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' +
          '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>' +
          '</Relationships>',
        'utf-8',
      ),
    },
    {
      name: 'xl/worksheets/sheet1.xml',
      content: Buffer.from(
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>' +
          '<worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">' +
          '<dimension ref="A1:A1"/>' +
          '<sheetData>' +
          '<row r="1"><c r="A1" t="inlineStr"><is><t>Date</t></is></c><c r="B1" t="inlineStr"><is><t>Revenue</t></is></c><c r="C1" t="inlineStr"><is><t>Category</t></is></c></row>' +
          '<row r="2"><c r="A2" t="inlineStr"><is><t>2024-01-01</t></is></c><c r="B2"><v>1200</v></c><c r="C2" t="inlineStr"><is><t>Cloud</t></is></c></row>' +
          '<row r="3"><c r="A3" t="inlineStr"><is><t>2024-02-01</t></is></c><c r="B3"><v>1500</v></c><c r="C3" t="inlineStr"><is><t>AI</t></is></c></row>' +
          '</sheetData></worksheet>',
        'utf-8',
      ),
    },
  ]

  const localParts: Buffer[] = []
  const cdParts: Buffer[] = []
  let offset = 0
  for (const f of files) {
    const fname = Buffer.from(f.name, 'utf-8')
    const crc = crc32(f.content)
    const size = f.content.length

    const lfh = Buffer.alloc(30 + fname.length)
    lfh.writeUInt32LE(0x04034b50, 0)
    lfh.writeUInt16LE(20, 4)
    lfh.writeUInt16LE(0, 6)
    lfh.writeUInt16LE(0, 8)
    lfh.writeUInt16LE(0, 10)
    lfh.writeUInt16LE(0, 12)
    lfh.writeUInt32LE(crc, 14)
    lfh.writeUInt32LE(size, 18)
    lfh.writeUInt32LE(size, 22)
    lfh.writeUInt16LE(fname.length, 26)
    lfh.writeUInt16LE(0, 28)
    fname.copy(lfh, 30)
    localParts.push(lfh, f.content)

    const cdh = Buffer.alloc(46 + fname.length)
    cdh.writeUInt32LE(0x02014b50, 0)
    cdh.writeUInt16LE(20, 4)
    cdh.writeUInt16LE(20, 6)
    cdh.writeUInt16LE(0, 8)
    cdh.writeUInt16LE(0, 10)
    cdh.writeUInt16LE(0, 12)
    cdh.writeUInt16LE(0, 14)
    cdh.writeUInt32LE(crc, 16)
    cdh.writeUInt32LE(size, 20)
    cdh.writeUInt32LE(size, 24)
    cdh.writeUInt16LE(fname.length, 28)
    cdh.writeUInt16LE(0, 30)
    cdh.writeUInt16LE(0, 32)
    cdh.writeUInt16LE(0, 34)
    cdh.writeUInt16LE(0, 36)
    cdh.writeUInt32LE(0, 38)
    cdh.writeUInt32LE(offset, 42)
    fname.copy(cdh, 46)
    cdParts.push(cdh)

    offset += lfh.length + size
  }

  const cdBuf = Buffer.concat(cdParts)
  const eocd = Buffer.alloc(22)
  eocd.writeUInt32LE(0x06054b50, 0)
  eocd.writeUInt16LE(0, 4)
  eocd.writeUInt16LE(0, 6)
  eocd.writeUInt16LE(files.length, 8)
  eocd.writeUInt16LE(files.length, 10)
  eocd.writeUInt32LE(cdBuf.length, 12)
  eocd.writeUInt32LE(offset, 16)
  eocd.writeUInt16LE(0, 20)

  return Array.from(Buffer.concat([...localParts, cdBuf, eocd]))
}

test('drag-and-drop CSV/XLSX/XLS, column mapping edit+save, reports & compare, and button contrast in light & dark mode', async ({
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
  await expect(page).toHaveURL(/\/settings/)
  await assertButtonsVisibleContrast('light-settings')

  // Switch to Dark Mode and re-audit contrast across all major views
  await page.getByRole('button', { name: /Dark/i }).first().click()
  await expect(page.locator('html')).toHaveClass(/dark/)
  await assertButtonsVisibleContrast('dark-settings')

  await page.getByRole('link', { name: 'Workflow Builder' }).first().click()
  await expect(page).toHaveURL(/\/workflows/)
  await assertButtonsVisibleContrast('dark-workflows')

  await page.getByRole('link', { name: 'Datasets' }).first().click()
  await expect(page).toHaveURL(/\/datasets/)
  await assertButtonsVisibleContrast('dark-datasets')

  // Drag-and-drop OOXML .xlsx with broken <dimension ref="A1:A1"/>
  const xlsxBytes = buildMinimalBrokenDimXlsx()
  const dtXlsx = await page.evaluateHandle((bytes) => {
    const dt = new DataTransfer()
    const file = new File([new Uint8Array(bytes)], 'broken_dim.xlsx', {
      type: 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    })
    dt.items.add(file)
    return dt
  }, xlsxBytes)
  const dropzoneAfter = page.getByRole('region', { name: 'Dataset file dropzone' })
  await dropzoneAfter.dispatchEvent('dragenter', { dataTransfer: dtXlsx })
  await dropzoneAfter.dispatchEvent('dragover', { dataTransfer: dtXlsx })
  await dropzoneAfter.dispatchEvent('drop', { dataTransfer: dtXlsx })
  await expect(page).toHaveURL(/\/datasets\/.+/, { timeout: 15_000 })
  await expect(page.getByText('Semantic Column Mapping')).toBeVisible()
  await expect(page.getByText(/File: broken_dim\.xlsx · 2 rows/i)).toBeVisible()

  // Drag-and-drop HTML-disguised .xls export
  await page.getByRole('link', { name: 'Datasets' }).first().click()
  const htmlXlsBytes = Array.from(
    Buffer.from(
      '<html><table><tr><th>Date</th><th>Revenue</th></tr><tr><td>2024-01-01</td><td>900</td></tr></table></html>',
      'utf-8',
    ),
  )
  const dtXls = await page.evaluateHandle((bytes) => {
    const dt = new DataTransfer()
    const file = new File([new Uint8Array(bytes)], 'erp_export.xls', { type: 'application/vnd.ms-excel' })
    dt.items.add(file)
    return dt
  }, htmlXlsBytes)
  const dropzoneXls = page.getByRole('region', { name: 'Dataset file dropzone' })
  await dropzoneXls.dispatchEvent('dragenter', { dataTransfer: dtXls })
  await dropzoneXls.dispatchEvent('dragover', { dataTransfer: dtXls })
  await dropzoneXls.dispatchEvent('drop', { dataTransfer: dtXls })
  await expect(page).toHaveURL(/\/datasets\/.+/, { timeout: 15_000 })
  await expect(page.getByText(/File: erp_export\.xls · 1 rows/i)).toBeVisible()

  // Verify Reports & Compare renders pre-seeded completed runs + comparison delta + chart
  await page.getByRole('link', { name: /Reports & Compare/i }).first().click()
  await expect(page).toHaveURL(/\/reports/)
  await expect(page.getByRole('heading', { name: /Reports, Exports & Run Comparison/i })).toBeVisible()
  await expect(page.getByText(/Side-by-Side Run Comparison/i)).toBeVisible()
  await expect(page.getByRole('columnheader', { name: /Delta \(B - A\)/i })).toBeVisible({ timeout: 10_000 })
  await expect(page.getByText('Total Observed Revenue')).toBeVisible()
  await assertButtonsVisibleContrast('dark-reports')
})
