"""Exercise the public and offline sheets using a local browser without network access."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import argparse
import json
import re
from tempfile import TemporaryDirectory
from cards import order
from workshop import region
from score import run


def test(browser, path, folder, width, offline, shots):
    errors=[]
    pairs={region(r):r["code"] for r in order("V")}
    page=browser.new_page(viewport=dict(width=width,height=850),locale="fr-CA")
    seen=set()
    def intercept(route):
        url=route.request.url
        if url==path.resolve().as_uri():
            return route.continue_()
        if url in pairs and not offline:
            seen.add(url)
            return route.fulfill(path=folder/("fiche"+pairs[url]+".jpg"),content_type="image/jpeg")
        errors.append(url[:100])
        return route.abort()
    page.route("**/*",intercept)
    page.on("pageerror", lambda e:errors.append(str(e)))
    page.goto(path.resolve().as_uri())
    page.locator("#loading").wait_for(state="hidden")
    assert page.evaluate("photo.naturalWidth===82")
    assert page.locator("#code").inner_text()=="V01"
    assert "Regarder" in page.locator("h1").inner_text()
    assert not re.search("f106r|okain|akain|f79v|owner-traced|V17.*?V17",page.locator("body").inner_text())
    def check():
        assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
    check()
    if shots and offline:
        page.screenshot(path=str(shots/f"form-{width}.png"),full_page=True)
    page.click("#language")
    assert page.locator("#code").inner_text()=="V01" and "stroke" in page.locator("h1").inner_text()
    page.click("#zoom")
    assert page.locator("#photo").get_attribute("class")=="zoom"
    page.click("#zoom")
    page.click("#F [data-value='1']")
    page.click("#D [data-value='?']")
    page.fill("#G","x")
    page.click("#R")
    page.click("#memo summary")
    page.fill("#note","<text> détail")
    page.click("#next")
    assert page.input_value("#G")=="" and not page.locator("#R").is_checked()
    page.click("#prev")
    assert page.input_value("#G")=="x" and page.locator("#R").is_checked()
    assert page.locator("#counter").inner_text()=="1 / 34 completed"
    page.click("#overview summary")
    page.locator("#map button").last.click()
    assert page.locator("#code").inner_text()=="V34"
    page.click("#next")
    assert page.locator("#code").inner_text()=="V02"
    page.click("#language")
    check()
    with page.expect_download() as d:
        page.click("#download")
    data=Path(d.value.path()).read_bytes()
    a=json.loads(data)
    assert a["study"]=="MS408-V1" and len(a["answers"])==34
    assert a["answers"][0]==dict(code="V01",F="1",D="?",R="1",M="0",G="x",note="<text> détail")
    with TemporaryDirectory() as tmp:
        dest=Path(tmp)/"result"
        run(dest,Path(d.value.path()))
        assert json.loads((dest/"summary.json").read_text())["passes"]=={"V":False}
    page.reload()
    def load(content):
        page.set_input_files("#resume",dict(name="test.json",mimeType="application/json",buffer=content))
    load(data)
    page.locator("#code",has_text="V02").wait_for()
    load(b'{}')
    page.locator("#status",has_text="incompatible").wait_for()
    page.click("#prev")
    assert page.input_value("#note")=="<text> détail"
    for i in range(34):
        expected=f"V{i+1:02}"
        assert page.locator("#code").inner_text()==expected
        page.locator("#loading").wait_for(state="hidden")
        assert page.evaluate("photo.complete && photo.naturalWidth===82 && photo.naturalHeight===76")
        page.evaluate("() => {for(const k of ['F','D']){const b=document.querySelector('#'+k+' [data-value=\"0\"]');if(b.getAttribute('aria-pressed')!='true')b.click()}}")
        if i<33:
            page.evaluate("document.getElementById('next').click()")
    assert page.locator("#counter").inner_text()=="34 / 34 terminés"
    with page.expect_download() as d:
        page.click("#next")
    replay=json.loads(Path(d.value.path()).read_bytes())
    assert all(x["F"]==x["D"]=="0" for x in replay["answers"])
    assert len(seen)==(0 if offline else 34) and not errors, errors
    check()
    page.close()
    print(path.name,width,"34 images, language, zoom, partial save, validation, resume, full save OK",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--images",type=Path,required=True)
    p.add_argument("--offline",type=Path,required=True)
    p.add_argument("--online",type=Path,required=True)
    p.add_argument("--shots",type=Path)
    args=p.parse_args()
    with sync_playwright() as a:
        br=a.chromium.launch(channel="chrome",headless=True)
        for path,offline,widths in [(args.offline,True,[375,740,1180]),(args.online,False,[360])]:
            for width in widths:test(br,path,args.images,width,offline,args.shots)
        br.close()
