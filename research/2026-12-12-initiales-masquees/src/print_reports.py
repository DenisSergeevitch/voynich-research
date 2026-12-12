"""Offline QA and local printing with Playwright + Chrome. No external requests."""
from pathlib import Path
import argparse,json,sys,tempfile,itertools,csv
from playwright.sync_api import sync_playwright
from urllib.parse import urlsplit
BASE=Path(__file__).resolve().parents[1]

def check(page,name,work):
    report=page.locator(".sheet")
    expected=8 if name=="resultats" else 4
    assert report.count()==expected
    plate=page.locator(".plate")
    assert plate.count()==(5 if name=="resultats" else 16)
    page.evaluate("document.fonts.ready")
    page.wait_for_function("""()=>[...document.querySelectorAll('.deck image')].every(i=>i.getAttribute('href').startsWith('data:image/jpeg;base64,'))""")
    page.evaluate("""async ()=>{for (const node of document.querySelectorAll('.deck image')){
        let img=new Image();img.src=node.getAttribute('href');await img.decode();
        if(img.naturalWidth!==Number(node.getAttribute('width'))||img.naturalHeight!==Number(node.getAttribute('height')))throw Error("Scan dimensions");
    }}""")
    for width in [390,1240]:
        page.set_viewport_size({"width":width,"height":900})
        info=page.evaluate("""()=>[innerWidth,document.documentElement.scrollWidth, [...document.querySelectorAll('.plate svg')].map(e=>e.getBoundingClientRect().height)]""")
        assert info[0]==info[1] and min(info[2])>28,info
        if work:
            page.screenshot(path=work/(name+str(width)+".png"))
    if name=="resultats":
        with (BASE/"resultats/31-bibliotheque/comparison.csv").open() as f:
            reference=list(csv.DictReader(f))
        for ch,st,k in itertools.product("01","01",["20","50"]):
            for elem,value in [("chars",ch),("state",st),("k",k)]:
                page.select_option("#"+elem,value)
            actual=page.locator("#limits tbody tr").evaluate_all("""rows=>rows.map(row=>Array.from(row.cells).map(c=>c.textContent.replace(/\\s/g,'')))""")
            intended=[[r[key] for key in ("page","width","guaranteed","original","new_peak","prior_bound","new_bound")]
                  for r in reference if (r["chars"],r["state"],r["k"])==(ch,st,k)]
            assert len(actual)==18 and actual==intended
        page.locator("#limits tbody button").last.click()
        assert "f116r" in page.locator("#explain").inner_text()
        page.click("#reset")
        assert "f107r" in page.locator("#explain").inner_text()
        assert page.locator("#limits tr.focus").count()==1
        for href in page.locator('a[href^="#"]').evaluate_all("links=>links.map(x=>x.getAttribute('href'))"):
            assert page.locator(href).count()==1
        print("Interactive table OK. All 144 records agree with the CSV.")
    else:
        assert page.locator('main a').count()==0
        for token in ["qokeey","chdain","qokeeey","f105r","f76r","f116r","ZL3b","IT2a"]:
            assert token not in page.locator("body").inner_text()
        page.locator("button[data-zoom]").first.click()
        assert page.locator("dialog[open] .plate").count()==1
        page.click("#close")
        page.fill("[data-code=R01] input[data-answer=lecture]","?")
        page.select_option("[data-code=R01] select","Illisible")
        assert page.locator("#counter").inner_text().startswith("1 / 16")
        with page.expect_download() as d:
            page.click("#export")
        result=json.loads(Path(d.value.path()).read_text())
        assert len(result["observations"])==16 and result["observations"][0]["lecture"]=="?"
        assert result["observations"][0]["confiance"]=="Illisible"
        page.fill("[data-code=R01] input[data-answer=lecture]","")
        page.select_option("[data-code=R01] select","")
        assert page.locator("#counter").inner_text().startswith("0 / 16")
        print("Anonymous sheet, zoom, confidence, JSON export and reset OK.")
    page.set_viewport_size(dict(width=794,height=1123))
    page.emulate_media(media="print")
    page.wait_for_timeout(200)
    gaps=page.locator(".sheet").evaluate_all("""ss=>ss.map(s=>{
      const end=s.querySelector('.foot').getBoundingClientRect().top;
      const y=Math.max(...Array.from(s.children).filter(c=>!c.matches('.foot')).map(c=>c.getBoundingClientRect().bottom));
      return Math.round(end-y);
    })""")
    print(name,"white space to footer in CSS pixels",gaps)
    if work:
        for i in range(expected):
            report.nth(i).screenshot(path=work/(name+str(i+1)+".png"))
    return gaps

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path)
    p.add_argument("--preview",type=Path)
    p.add_argument("--diagnostic",action="store_true")
    a=p.parse_args()
    if a.preview:a.preview.mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel="chrome",headless=True,
                  args=["--disable-background-networking","--disable-sync","--no-first-run"])
        for name in ["resultats","relecture"]:
            src=(a.directory/f"Voynich-{name}-2026-12-12.html").resolve()
            pdf=src.with_suffix(".pdf")
            if pdf.exists():
                raise FileExistsError(pdf)
            ctx=browser.new_context(accept_downloads=True,service_workers="block",locale="fr-CA")
            page=ctx.new_page()
            errors=[]
            def protect(route):
                if urlsplit(route.request.url).scheme in ("file","data","blob"):
                    route.continue_()
                else:
                    errors.append(route.request.url[:100])
                    route.abort()
            page.route("**/*",protect)
            page.on("pageerror",lambda msg:errors.append(str(msg)[:250]))
            page.on("console",lambda msg:errors.append(msg.text[:250]) if msg.type=="error" else None)
            page.goto(src.as_uri())
            page.wait_for_timeout(400)
            gaps=check(page,name,a.preview)
            page.pdf(path=pdf,format="A4",prefer_css_page_size=True,print_background=True,tagged=True)
            if errors:
                raise ValueError(errors)
            if min(gaps)<11 and not a.diagnostic:
                raise ValueError("Insufficient footer margin")
            ctx.close()
        browser.close()

if __name__=="__main__":
    main()
