"""Boot both locales offline using the same inline assets and order as the Windows host."""
from pathlib import Path
import re
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]/'src'/'fold'


def document():
    host=(ROOT/'CenterHost.cs').read_text(encoding='utf8')
    page=(ROOT/'center.html').read_text(encoding='utf8')
    pattern=r'\.Replace\("(/\*[A-Z_]+\*/)",File\.ReadAllText\(Path\.Combine\(MainApp\.Home,"([\w.]+)"\)'
    for marker,name in re.findall(pattern,host):
        page=page.replace(marker,(ROOT/name).read_text(encoding='utf8'))
    if re.search(r'/\*[A-Z_]+_(JS|CSS)\*/',page):raise ValueError('Unresolved UI asset')
    return page


def main():
    html=document()
    with sync_playwright() as api:
        browser=api.chromium.launch(channel='msedge',headless=True,chromium_sandbox=True,
            args=['--disable-background-networking','--disable-extensions','--no-first-run'])
        try:
            for lang,label in [('zh','按需轮换'),('en','On demand')]:
                context=browser.new_context(offline=True,service_workers='block')
                page=context.new_page()
                errors=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.set_content(html.replace('/*WINDOWS_UI*/',"window.foldWindowsUI='"+lang+"';"))
                if errors:raise RuntimeError(errors)
                page.evaluate("""()=>{
                    window.chrome=window.chrome||{};
                    window.chrome.webview={postMessage:()=>{}};
                    receive({type:'modelConfig',config:modelInfo.config,standalone:true,firstUse:true});
                    scanState.data={auto35:{profile:'serial',index:2,remaining:10,total:10,need:4.5,budget:4.76}};
                    paintPair35();
                }""")
                text=page.locator('#pair35').inner_text(timeout=4000)
                if label not in text or 'Qwen3-VL 2B' not in text or errors:raise RuntimeError((lang,errors,text))
                context.close()
                print('Windows first-run UI OK',lang)
        finally:browser.close()


if __name__=='__main__':main()
