import { chromium } from 'playwright'
import { mkdir } from 'node:fs/promises'
import { resolve } from 'node:path'

const rootDir = resolve(process.cwd(), '..')
const screenshotDir = resolve(rootDir, 'screenshots')
await mkdir(screenshotDir, { recursive: true })

const browser = await chromium.launch()
const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 })
await page.goto('http://127.0.0.1:5173', { waitUntil: 'networkidle' })
await page.getByText('样本数量').waitFor({ timeout: 20000 })
await page.getByRole('button', { name: '模型对比' }).click()
await page.getByText('五种机器学习模型指标对比').waitFor({ timeout: 10000 })
await page.waitForTimeout(900)
await page.screenshot({ path: resolve(screenshotDir, '06_model_compare.png'), fullPage: true })
await browser.close()
