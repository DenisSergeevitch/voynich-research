"""Offline print, controls, overflow and PDF checks. Use in a new working directory."""
from pathlib import Path
import argparse,json,subprocess,shutil
from playwright.sync_api import sync_playwright
import fitz

def render(src,out,chrome="chrome",initial=False):
    out.mkdir(parents=True)
    pdf=out/"boards.pdf";report={}
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel=chrome,headless=True)
        p=browser.new_page(viewport=dict(width=1270,height=920))
        p.set_default_timeout(20000)
        errors=[];requests=[]
        def guard(r):
            if r.request.url.startswith(("data:","file:")):r.continue_()
            else:requests.append(r.request.url);r.abort()
        p.route("**/*",guard)
        p.on("pageerror",lambda error:errors.append(str(error)))
        p.goto(src.resolve().as_uri(),wait_until="load",timeout=90000)
        p.evaluate("document.fonts.ready")
        assert p.locator("article").count()==8 and p.locator("figure").count()==26
        assert p.locator("figure use").evaluate_all("els=>els.every(e=>e.getBBox().width>1000)")
        for width in (1120,375):
            p.set_viewport_size(dict(width=width,height=845))
            p.emulate_media(media="screen")
            report[str(width)]=p.evaluate("""() => ({width: document.body.scrollWidth,
              panels:Array.from(document.querySelectorAll('article')).map(x=>x.scrollHeight)})""")
            assert report[str(width)]["width"]<=width
            p.locator("nav .toggle").click()
            assert p.locator("figure .mark").first.evaluate("e=>getComputedStyle(e).display")=="none"
            p.locator("nav .toggle").click()
            for j in (0,10,20,25):
                fig=p.locator("figure").nth(j);fig.locator("button").click()
                assert p.locator("dialog").is_visible()
                assert p.locator("#original").get_attribute("href")==fig.locator("a").get_attribute("href")
                p.locator("#zoom").click()
                assert p.locator("dialog").evaluate("x=>x.classList.contains('zoom')")
                p.locator("#quit").click()
                assert not p.locator("dialog").is_visible()
            p.evaluate("window.scrollTo(0,0)")
            p.screenshot(path=str(out/("view-"+str(width)+".png")))
        p.set_viewport_size(dict(width=1100,height=1050))
        p.emulate_media(media="print")
        report["gaps"]=p.locator("article").evaluate_all("""rows=>rows.map(a=>{
          const f=a.querySelector('footer'),b=f.previousElementSibling;
          return [a.scrollHeight-a.clientHeight,Math.round(f.getBoundingClientRect().top-b.getBoundingClientRect().bottom),
              Math.round(a.getBoundingClientRect().bottom-f.getBoundingClientRect().bottom)]})""")
        print(report["gaps"],flush=True)
        assert not errors and not requests,(errors,requests)
        p.pdf(path=str(pdf),format="A4",print_background=True,prefer_css_page_size=True,tagged=True)
        browser.close()
    with fitz.open(pdf) as f:
        report["pages"]=len(f)
        report["pdf"]=[]
        for j,v in enumerate(f):
            txt=v.get_text()
            report["pdf"].append(dict(n=len(txt),first=txt[:34],last=txt[-36:],links=len(v.get_links()),images=len(v.get_images())))
    print(pdf,pdf.stat().st_size,report["pages"],flush=True)
    (out/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False)+"\n")
    if not initial:
        assert report["pages"]==8
        assert all(ov<=1 and bottom>=26 and padding>=8 for ov,padding,bottom in report["gaps"])
        assert all(x["n"]>500 and x["links"]>=2 and f"{j:02}" in x["last"] for j,x in enumerate(report["pdf"],1))
    if shutil.which("pdftoppm"):
        subprocess.run(["pdftoppm","-scale-to","655","-png",pdf,out/"p"],check=True)
    else:
        with fitz.open(pdf) as f:
            for j,page in enumerate(f,1):page.get_pixmap(matrix=fitz.Matrix(0.78,0.78)).save(out/f"p-{j}.png")

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("html",type=Path)
    p.add_argument("folder",type=Path)
    p.add_argument("--initial",action="store_true")
    a=p.parse_args()
    render(a.html,a.folder,initial=a.initial)
