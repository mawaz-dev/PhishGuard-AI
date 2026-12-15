"""Run a real browser workflow against a disposable local service."""
import os
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

output=Path(os.environ.get("PHISHGUARD_MEDIA_DIR","demo-media"))
output.mkdir(parents=True,exist_ok=True)
base=os.environ.get("PHISHGUARD_DEMO_URL","http://127.0.0.1:8000")
with sync_playwright() as playwright:
    browser=playwright.chromium.launch()
    context=browser.new_context(viewport={"width":1280,"height":900},record_video_dir=str(output),
                                record_video_size={"width":1280,"height":900})
    page=context.new_page()
    errors=[]
    page.on("pageerror",lambda error:errors.append(str(error)))
    page.goto(base)
    expect(page.get_by_role("heading",name="Analyst review desk")).to_be_visible()
    page.locator("#token").fill(os.environ["PHISHGUARD_ANALYST_TOKEN"])
    page.locator("#connect").click()
    expect(page.locator("#session")).to_have_text("ANALYST session")
    expect(page.locator("#aggregate")).to_contain_text("0 total cases")
    page.locator("#value").fill("http://127.0.0.1:8080/resource")
    page.locator("#create").click()
    expect(page.locator("#status")).to_have_text("Case saved (features only).")
    expect(page.locator("#alerts")).to_contain_text("HIGH")
    page.screenshot(path=str(output/"review-desk.png"),full_page=True)
    page.locator("#reason").select_option("confirmed")
    page.locator("#reviewed").click()
    expect(page.locator("#history")).to_contain_text("reviewed")
    page.get_by_role("button",name="Acknowledge",exact=True).click()
    expect(page.locator("#alerts")).to_contain_text("Acknowledged")
    page.screenshot(path=str(output/"review-completed.png"),full_page=True)
    with page.expect_download() as download:
        page.locator("#export").click()
    assert download.value.suggested_filename=="phishguard-summary.csv"
    page.locator("#disconnect").click()
    expect(page.locator("#session")).to_have_text("Not connected")
    assert not errors,errors
    context.close()
    browser.close()
print("Browser review, alert acknowledgement, CSV and logout passed; recorded screenshots and video.")
