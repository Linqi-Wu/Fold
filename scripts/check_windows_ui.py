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
    fill=page.locator('.bubble.mine #fillAgreement')
    page.evaluate("""()=>{
        window.chrome=window.chrome||{};
        window.sent=[];
        window.chrome.webview={postMessage:value=>sent.push(JSON.parse(value))};
        stats.status='ready';store.folder='warehouse';store.files=['北仓.txt','南仓.md']
    }""")

    def begin(preview=False,text=original):
        page.evaluate("""preview=>{
            startView47('');nav();draw(true);
            $('#preview').checked=preview;sent.length=0
        }""",preview)
        prompt.fill(text)
        prompt.press('Enter')
        request,=page.evaluate("sent.filter(m=>m.action==='ask')")
        assert request['mode']=='smart' and request['preview']==preview
        return dict(type='error',editAgreement=True,request61=request['request61'],thread47=request['thread47'],
                    text='请明确新文件是否只写原值。 / Confirm whether to write only the original value.')

    def finish(error):
        page.evaluate("""error=>{
            receive(error);
            if($('#editAgreement,#fillAgreement'))throw Error('Premature edit button');
            receive({type:'busy',value:false,phase:''})
        }""",error)

    # A later draft survives the error. Clearing it makes recovery possible.
    for preview in (False,True):
        error=begin(preview)
        draft='  下一条草稿  ' if preview else ''
        if draft:prompt.fill(draft)
        finish(error)
        assert prompt.input_value()==draft and edit.is_visible() and not fill.count()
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

    # The host specifies only a gap. The UI supplies a fixed clause, never a
    # field or filename. Keep the user's leading spaces, line breaks and focus.
    gaps=(
        ('field','核对北仓.txt与南仓.md，若完全一致才写入「结果.txt」，正文只写原值。  ',
         '核对「〔填写字段名〕」。','补充字段名','Add field name','〔填写字段名〕','箱码'),
        ('target','核对北仓.txt与南仓.md的箱码，若完全一致则写入，正文只写原值',
         '输出文件名：「〔填写新文件名〕」。','补充新文件名','Add new filename','〔填写新文件名〕','验单.md'),
        ('body',original,'正文只写原值。','补充“仅写原值”','Add “original value only”','',''),
        ('equality','核对北仓.txt与南仓.md的箱码，写入「结果.txt」，正文只写原值  ',
         '只有所有原件的原值完全一致时才新建。','要求全部一致','Require all values to match','',''),
    )
    for key,text,clause,zh,en,slot,replacement in gaps:
        error=begin(preview=True,text=text)
        error.update(agreementGap=key,text='请补充一项条件。 / Complete the missing requirement.')
        prompt.fill('保留这份草稿')
        finish(error)
        assert edit.is_disabled() and fill.is_disabled() and prompt.input_value()=='保留这份草稿'
        prompt.fill('')
        assert edit.is_enabled() and fill.inner_text()==(zh if lang=='zh' else en)
        active='#mode' if key in ('target','equality') else '#prompt'
        page.locator(active).focus()
        assert page.evaluate('selector=>document.activeElement===$(selector)',active)
        fill.click(timeout=4000)
        assert page.evaluate('selector=>document.activeElement===$(selector)',active)
        expected=text.rstrip().removesuffix('。')+'。'+clause
        assert prompt.input_value()==expected and not edit.count() and not fill.count()
        if slot:
            selected=prompt.evaluate('p=>p.value.slice(p.selectionStart,p.selectionEnd)')
            assert selected==slot and slot in page.locator('#toast').text_content()
            assert ('替换' if lang=='zh' else 'Replace') in page.locator('#toast').text_content()
            if active=='#prompt':
                page.keyboard.insert_text(replacement)
                assert prompt.input_value()==expected.replace(slot,replacement)
        page.evaluate('draw()')
        assert not edit.count() and not fill.count()
        assert page.evaluate("sent.length===1&&!chat47.drafts.size&&!has57()&&!busy&&$('#preview').checked")

    # The original request is always an independent choice. Unknown values
    # and non-string values never select a clause.
    for gap in ('body','unknown','__proto__',['field'],None):
        finish(dict(begin(),agreementGap=gap))
        assert edit.is_visible() and fill.count()==int(gap=='body')
        edit.click(timeout=4000)
        assert prompt.input_value()==original and not fill.count()
    for patch in (dict(editAgreement=False),dict(request61=0),dict(thread47='f'*32)):
        finish({**begin(),'agreementGap':'body',**patch})
        assert not edit.count() and not fill.count() and not prompt.input_value()

    stale=dict(begin(),agreementGap='body')
    finish(stale)
    current=begin()
    page.evaluate('error=>receive(error)',stale)
    assert page.locator('.bubble.theirs').count()==0
    finish(current)
    assert edit.is_visible() and not fill.count()

    error=dict(begin(),agreementGap='body')
    prompt.fill('下一条')
    prompt.press('Enter')
    assert page.evaluate('queue97.wait.length===1')
    finish(error)
    assert not edit.count() and not fill.count() and page.evaluate("sent.filter(m=>m.action==='ask').length===1")

    # An intervening change must revoke the control even if the user switches back.
    for switch in ("""addSource57('北仓.txt');$('[data-remove57="0"]').click()""",
                   """for(const v of ['chat','smart']){$('#mode').value=v;$('#mode').onchange()}""",
                   """for(const folder of ['other','warehouse'])receive({...store,type:'state',folder})""",
                   """startView47('')"""):
        finish(dict(begin(),agreementGap='body'))
        assert edit.is_visible() and fill.is_visible()
        page.evaluate('()=>{'+switch+';draw()}')
        assert not edit.count() and not fill.count() and not prompt.input_value()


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
