"""Test language, image and source workflows in a running local server."""
from playwright.sync_api import sync_playwright
import os
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
 p=b.new_page(viewport={'width':1330,'height':920})
 p.set_default_timeout(90000)
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.goto(os.getenv('CLAIMTRACE_TEST_URL','http://127.0.0.1:8765'))
 p.wait_for_function("document.querySelector('#language').options.length===202")
 p.select_option('#language','tel_Telu')
 p.set_input_files('#file','samples/tel_Telu.png')
 p.wait_for_function('document.getElementById("ocr").textContent.includes("transcription")')
 p.click('#previewTranslation')
 p.wait_for_selector('#translationPreview')
 assert 'New Delhi' in p.inner_text('#translationPreview')
 p.click('#run');p.wait_for_selector('#export')
 assert p.locator('.card .badge').first.inner_text()=='Supported'
 p.screenshot(path='outputs/telugu.png',full_page=True)
 print('Telugu OCR, translation and verification passed',flush=True)
 p.click('#clear')
 p.select_option('#language','spa_Latn')
 p.fill('#text','Una fotografía de una astronauta.')
 p.click('#photoBox summary')
 p.set_input_files('#photo',os.getenv('CLAIMTRACE_TEST_PHOTO','photos/astronaut.png'))
 p.fill('#alternative','Una taza de café.')
 p.click('#run');p.wait_for_selector('#export')
 assert p.locator('.card .badge').first.inner_text()=='Uncertain'
 assert 'CLIP' in p.inner_text('.visual')
 print(p.inner_text('.visual'),flush=True)
 p.set_viewport_size({'width':390,'height':840})
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 p.click('#clear')
 p.select_option('#language','hin_Deva')
 p.fill('#text','मंगल ग्रह के दो चंद्रमा हैं।')
 p.select_option('#mode','bundle')
 p.locator('.ref select').first.select_option('spa_Latn')
 p.locator('.ref textarea').first.fill('Marte tiene dos lunas llamadas Fobos y Deimos.')
 p.locator('.ref textarea').last.fill('Mars has two moons named Phobos and Deimos.')
 p.click('#run');p.wait_for_selector('#export')
 assert 'Marte tiene' in p.inner_text('#results')
 assert p.locator('.card .badge').first.inner_text()=='Supported'
 assert p.evaluate('document.documentElement.scrollWidth<=innerWidth')
 print('Mobile and multilingual source check OK',errors)
 assert not errors
 b.close()
