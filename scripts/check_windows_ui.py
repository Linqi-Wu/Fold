"""Check both locales offline using the Windows assets and a simulated host."""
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


def check_agreement(page,lang):
    """Exercise the actual composer with an in-memory workspace and host messages."""
    original='  核对北仓.txt与南仓.md的箱码，\n若原值完全一致才写入「结果.txt」。  '
    prompt=page.locator('#prompt')
    edit=page.locator('.bubble.mine #editAgreement')
    page.evaluate("""()=>{
        window.chrome=window.chrome||{};
        window.sent=[];
        window.chrome.webview={postMessage:value=>sent.push(JSON.parse(value))};
        stats.status='ready';store.folder='warehouse';store.files=['北仓.txt','南仓.md']
    }""")

    def begin(preview=False):
        page.evaluate("""preview=>{
            startView47('');nav();draw(true);
            $('#preview').checked=preview;sent.length=0
        }""",preview)
        prompt.fill(original)
        prompt.press('Enter')
        request,=page.evaluate("sent.filter(m=>m.action==='ask')")
        assert request['mode']=='smart' and request['preview']==preview
        return dict(type='error',editAgreement=True,request61=request['request61'],thread47=request['thread47'],
                    text='请明确新文件是否只写原值。 / Confirm whether to write only the original value.')

    def finish(error):
        page.evaluate("""error=>{
            receive(error);
            if($('#editAgreement'))throw Error('Premature edit button');
            receive({type:'busy',value:false,phase:''})
        }""",error)

    # A later draft survives the error. Clearing it makes recovery possible.
    for preview in (False,True):
        error=begin(preview)
        draft='  下一条草稿  ' if preview else ''
        if draft:prompt.fill(draft)
        finish(error)
        assert prompt.input_value()==draft and edit.is_visible()
        if draft:
            assert edit.is_disabled()
            prompt.fill('')
        assert edit.inner_text()==('编辑原请求' if lang=='zh' else 'Edit original request')
        assert page.evaluate("document.activeElement===$('#prompt')")
        edit.click(timeout=4000)
        assert prompt.input_value()==original and page.evaluate("document.activeElement===$('#prompt')")
        prompt.press('Control+End')
        page.keyboard.insert_text('只写原值。')
        page.evaluate('draw()')
        assert prompt.input_value()==original+'只写原值。' and not edit.count()
        assert page.evaluate("sent.length===1&&!chat47.drafts.size&&!has57()&&!busy")

    for patch in (dict(editAgreement=False),dict(request61=0),dict(thread47='f'*32)):
        finish({**begin(),**patch})
        assert not edit.count() and not prompt.input_value()

    stale=begin()
    finish(stale)
    current=begin()
    page.evaluate('error=>receive(error)',stale)
    assert page.locator('.bubble.theirs').count()==0
    finish(current)
    assert edit.is_visible()

    error=begin()
    prompt.fill('下一条')
    prompt.press('Enter')
    assert page.evaluate('queue97.wait.length===1')
    finish(error)
    assert not edit.count() and page.evaluate("sent.filter(m=>m.action==='ask').length===1")

    # An intervening change must revoke the control even if the user switches back.
    for switch in ("""addSource57('北仓.txt');$('[data-remove57="0"]').click()""",
                   """for(const v of ['chat','smart']){$('#mode').value=v;$('#mode').onchange()}""",
                   """for(const folder of ['other','warehouse'])receive({...store,type:'state',folder})""",
                   """startView47('')"""):
        finish(begin())
        assert edit.is_visible()
        page.evaluate('()=>{'+switch+';draw()}')
        assert not edit.count() and not prompt.input_value()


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
                localized=html.replace('/*WINDOWS_UI*/',"window.foldWindowsUI='"+lang+"';")
                page.set_content(localized)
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
                print('Windows first-run UI OK',lang)
                page.close()
                page=context.new_page()
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.set_content(localized)
                check_agreement(page,lang)
                if errors:raise RuntimeError(errors)
                context.close()
                print('Agreement draft UI OK (simulated host)',lang)
        finally:browser.close()


if __name__=='__main__':main()
