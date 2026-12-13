"""Exercise the self-contained viewer without allowing any network traffic."""
from pathlib import Path
import argparse,json
from playwright.sync_api import sync_playwright
def test(src,out):
    out.mkdir(parents=True)
    errors=[];blocked=[];report={}
    with sync_playwright() as p:
        b=p.chromium.launch(channel="chrome",headless=True)
        tab=b.new_page(viewport={"width":1210,"height":1020})
        tab.set_default_timeout(7000)
        tab.on("pageerror",lambda ex:errors.append(str(ex)))
        def guard(route):
            if route.request.url.startswith(("data:","file:")):route.continue_()
            else:blocked.append(route.request.url);route.abort()
        tab.route("**/*",guard)
        tab.goto(src.resolve().as_uri(),wait_until="load")
        tab.evaluate("document.fonts.ready")
        assert not errors,errors
        for width in (1210,375,770,808):
            tab.set_viewport_size(dict(width=width,height=990))
            tab.click("#reset")if tab.is_visible("#reset")else None
            tab.click("#p1");tab.evaluate("window.scrollTo(0,0)")
            info=tab.evaluate("()=>[document.body.scrollWidth,document.getElementById('word').innerText,document.getElementById('plate').getBoundingClientRect().height]")
            assert info[0]<=width and info[1]=="otor"and info[2]>260,info
            tab.screenshot(path=str(out/f"first-{width}.png"))
            assert tab.locator(".item").count()==29
            tab.click("#detailnote button");assert tab.is_visible("#dialog")
            if width==1210:tab.screenshot(path=str(out/"context.png"))
            tab.keyboard.press("Escape")
            tab.click("#toggle");tab.wait_for_function("()=>getComputedStyle(document.querySelector('g.item')).opacity==='0'")
            tab.click("#toggle")
            tab.click("#p2");assert tab.locator(".item").count()==59
            assert tab.locator("#word").inner_text()=="oydchy"
            if width==1210:tab.screenshot(path=str(out/"second.png"))
            tab.click("#dot-S34 .arc");assert tab.locator("#word").inner_text()=="cheorol"
            tab.click("#next");assert tab.locator("#word").inner_text()=="odaiin"
            tab.click("#prev");tab.click("#bigger");tab.click("#less")
            assert tab.is_visible("#dialog")
            tab.click("#close")
            tab.select_option("#mode","none")
            assert tab.locator("#grid tr").count()==35
            tab.select_option("#mode","ring")
            assert tab.locator("#grid tr").count()==7
            tab.select_option("#mode","all");tab.fill("#search","S80")
            assert tab.locator("#word").inner_text()=="otor"
            tab.fill("#search","zzz");assert tab.is_visible("#empty")
            tab.click("#reset");tab.click('button[data-go="S26"]')
            tab.click("#detailnote button")
            if width==1210:tab.screenshot(path=str(out/"group.png"))
            tab.keyboard.press("Escape")
            tab.fill("#search","dchol")
            assert tab.locator("#word").inner_text()=="dchol"
            tab.fill("#search","")
            tab.click("#index summary");tab.click("#row-S49 button")
            assert tab.locator("#word").inner_text()=="odair · chol"
            tab.click("#index summary")
            report[width]=info
        for pg,sz in ((1,29),(2,59)):
            tab.click("#p"+str(pg))
            rows=tab.evaluate("""()=>[...document.querySelectorAll('.item')].map(g=>{
              g.dispatchEvent(new Event("click"));
              return [g.id,document.body.scrollWidth,document.getElementById("place").innerText,
                document.getElementById("detail").getAttribute("viewBox").split(' ').map(Number),
                document.getElementById('originalLink').href]})""")
            assert len(rows)==sz
            for identity,w,k,v,u in rows:
                assert w<=808 and identity[4:]in k and w>0
                x,y,a,d=v
                assert x>=0 and y>=0 and 7993>=a+x and 3828>=d+y and ",".join(map(str,v))in u
            report["panel"+str(pg)]=len(rows)
        assert not errors and not blocked,(errors,blocked)
        b.close()
    print(report)
    (out/"tests.json").write_text(json.dumps(report,ensure_ascii=False,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("document",type=Path)
    p.add_argument("out",type=Path)
    a=p.parse_args()
    test(a.document,a.out)
