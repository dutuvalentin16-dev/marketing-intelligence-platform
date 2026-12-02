"""Chromium acceptance test against the actual self-contained public HTML."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parents[1]
def main():
 artifacts=ROOT/'artifacts';artifacts.mkdir(exist_ok=True)
 with sync_playwright() as p:
  options={}
  if os.environ.get('CHROMIUM_PATH'):options['executable_path']=os.environ['CHROMIUM_PATH']
  browser=p.chromium.launch(**options)
  for w,h,name in [(1440,1000,'desktop'),(390,844,'mobile')]:
   page=browser.new_page(viewport={'width':w,'height':h},color_scheme='light',accept_downloads=True)
   errors=[];page.on('pageerror',lambda e:errors.append(str(e)));page.route('https://fonts.googleapis.com/**',lambda r:r.abort())
   page.set_content((ROOT/'docs/index.html').read_text(encoding='utf-8'),wait_until='domcontentloaded');expect(page.locator('#quality')).to_have_text('✓ Verified snapshot');expect(page.locator('#kpis .card')).to_have_count(4)
   for theme in ['light','dark']:
    if theme=='dark':page.locator('#theme').click()
    expect(page.locator('html')).to_have_attribute('data-theme',theme);assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1')
    page.screenshot(path=str(artifacts/f'{name}-{theme}.png'),full_page=True)
   page.locator('#channel').select_option('Organic');expect(page.locator('#kpis .card').nth(1).locator('.value')).to_have_text('—');expect(page.locator('#kpis .card').nth(2).locator('.value')).to_have_text('—')
   page.locator('#reset').click();page.locator('#range').select_option('2026-01');expect(page.locator('#period')).to_have_text('2026-01')
   page.locator('nav a[href="#campaigns"]').click();page.locator('#search').fill('Brand search');expect(page.locator('#results tbody tr')).to_have_count(1)
   with page.expect_download() as download:page.locator('#export').click()
   data=Path(download.value.path()).read_text();assert 'Brand search' in data and 'Category search' not in data
   page.locator('#reset').click();page.locator('nav a[href="#funnel"]').click();expect(page.locator('#title')).to_have_text('Conversion funnel')
   page.locator('nav a[href="#cohorts"]').click();expect(page.locator('#range')).to_be_disabled();expect(page.locator('#content tbody tr')).to_have_count(3)
   page.locator('nav a[href="#experiments"]').click();expect(page.locator('#title')).to_have_text('A/B experiment');page.screenshot(path=str(artifacts/f'{name}-experiment.png'),full_page=True)
   page.locator('nav a[href="#scenario"]').click();before=page.locator('#scenario-output').inner_text();page.locator('#budget').fill('20000');assert before!=page.locator('#scenario-output').inner_text();page.locator('#allocation').fill('80');expect(page.locator('#share')).to_have_text('80%');page.screenshot(path=str(artifacts/f'{name}-scenario.png'),full_page=True)
   page.locator('nav a[href="#quality"]').click();expect(page.locator('.check-row .ok')).to_have_count(8)
   with page.expect_download() as download:page.locator('#download-json').click()
   assert download.value.suggested_filename=='marketing-snapshot.json'
   page.locator('nav a[href="#guide"]').click();expect(page.locator('#title')).to_have_text('Metric guide');assert page.evaluate('document.documentElement.scrollWidth <= innerWidth+1');assert not errors,errors
   page.close()
  browser.close()
 print('Chromium desktop/mobile acceptance passed')
if __name__=='__main__':main()
