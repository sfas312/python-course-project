import { chromium } from 'playwright'
import { mkdir } from 'node:fs/promises'
import { resolve } from 'node:path'

const rootDir = resolve(process.cwd(), '..')
const screenshotDir = resolve(rootDir, 'screenshots')
const appUrl = 'http://127.0.0.1:5173'

await mkdir(screenshotDir, { recursive: true })

const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 })

async function openApp() {
  await page.goto(appUrl, { waitUntil: 'networkidle' })
  await page.getByText('样本数量').waitFor({ timeout: 20000 })
}

async function nav(label) {
  await page.getByRole('button', { name: label }).click()
  await page.waitForTimeout(700)
}

await openApp()

await nav('数据预览')
await page.screenshot({ path: resolve(screenshotDir, '01_data_preview.png'), fullPage: true })

await nav('数据可视化')
await page.locator('label', { hasText: '类别维度' }).locator('select').selectOption('MTRANS')
await page.locator('label', { hasText: '数值特征' }).locator('select').selectOption('FAF')
const slider = page.locator('label', { hasText: '最小样本量' }).locator('input[type="range"]')
await slider.evaluate((input) => {
  input.value = '100'
  input.dispatchEvent(new Event('input', { bubbles: true }))
  input.dispatchEvent(new Event('change', { bubbles: true }))
})
await page.waitForTimeout(1000)
await page.screenshot({ path: resolve(screenshotDir, '04_interactive_charts.png'), fullPage: false })

await page.getByText('数值特征相关性热力图').scrollIntoViewIfNeeded()
await page.waitForTimeout(700)
await page.screenshot({ path: resolve(screenshotDir, '02_eda_heatmap.png'), fullPage: false })

await nav('API 测试')
await page.getByRole('button', { name: '测试接口' }).click()
await page.waitForTimeout(700)
await page.screenshot({ path: resolve(screenshotDir, '03_api_test.png'), fullPage: true })

await nav('等级预测')
await page.screenshot({ path: resolve(screenshotDir, '05_predict_before.png'), fullPage: true })
await page.getByRole('button', { name: '开始预测' }).click()
await page.getByText('预测结果').waitFor({ timeout: 10000 })
await page.waitForTimeout(1000)
await page.screenshot({ path: resolve(screenshotDir, '05_predict_after.png'), fullPage: true })

await browser.close()
