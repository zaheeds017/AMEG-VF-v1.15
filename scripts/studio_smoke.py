"""Exercise the optional 4.0 UI on Chromium with no external service requests."""
import os
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM_PATH'))
    p=browser.new_page(viewport={'width':1360,'height':960})
    p.set_default_timeout(60000)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(os.getenv('CLAIMTRACE_TEST_URL','http://127.0.0.1:8765'))
    p.wait_for_function('document.getElementById("health").textContent.includes("Local")')
    assert not p.is_visible('#language')
    for text,name in [('The capital of India is New Delhi.','English'),('मंगल ग्रह के दो चंद्रमा हैं।','Hindi'),('భారతదేశ రాజధాని న్యూఢిల్లీ.','Telugu')]:
        p.fill('#text',text)
        p.wait_for_function('s=>document.querySelector("#autoLabel").textContent.includes(s)',arg=name)
        print('Auto-detected',name,flush=True)
    p.click('#run')
    p.wait_for_selector('#export')
    assert p.inner_text('.card .badge').startswith('Supported')
    p.screenshot(path='outputs/automatic.png',full_page=True)
    p.click('#saveReport')
    p.click('#historyTab')
    p.click('#historyRows button')
    assert 'Saved report' in p.inner_text('#results')
    p.click('#historyTab')
    p.locator('#historyRows button').last.click()
    assert not p.locator('#historyRows button').count()
    p.click('#toolsTab')
    p.set_input_files('#docFile','samples/reference.pdf')
    p.wait_for_selector('#outbox article')
    p.fill('#query','Mars has two moons.')
    p.click('#rank')
    p.wait_for_selector('#outbox article')
    assert 'Phobos' in p.locator('#outbox article').first.inner_text()
    p.screenshot(path='outputs/ranking.png',full_page=True)
    p.locator('#outbox button').first.click()
    assert p.input_value('#mode')=='bundle'
    p.click('#run')
    p.wait_for_selector('#export')
    assert p.locator('.card .badge').first.inner_text()=='Supported'
    print('PDF search, add reference, history, verification OK',flush=True)
    p.click('#work [data-open=recording]')
    p.set_input_files('#clipFile','samples/briefing.mp4')
    p.click('#transcribe')
    p.wait_for_selector('#transcript')
    assert 'India' in p.input_value('#transcript') and p.locator('#outbox img').count()==3
    p.locator('#outbox article button').first.click()
    assert p.is_visible('#thumbnail')
    p.click('#work [data-open=photoReview]')
    p.set_input_files('#inspectFile','samples/mars.png')
    p.click('#inspect')
    p.wait_for_selector('#outbox .review')
    assert 'credentials' in p.inner_text('#outbox').lower()
    p.set_viewport_size({'width':375,'height':820})
    for tab in ['document','recording','photoReview','lookup']:
        p.click('#tools [data-open='+tab+']')
        assert p.evaluate('document.documentElement.scrollWidth<=innerWidth'),tab
    p.click('#workspace')
    p.click('#clear')
    p.fill('#text','The capital of India is New Delhi.')
    p.fill('#text','भारत की राजधानी नई दिल्ली है।')
    p.click('#run')
    p.wait_for_selector('#export')
    assert 'Hindi' in p.inner_text('#results')
    assert not errors,errors
    print('Video, frame transfer, image inspection, mobile layout and rapid edits OK')
    browser.close()
