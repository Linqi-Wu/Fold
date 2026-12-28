"""Check both locales offline using the Windows assets and a simulated host."""
from pathlib import Path
import re
import runpy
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
    bubble=page.locator('.bubble.theirs')
    toast=page.locator('#toast.show')
    notices=runpy.run_path(str(ROOT/'agreement.py'))
    page.evaluate("""()=>{
        window.chrome=window.chrome||{};
        window.sent=[];
        window.chrome.webview={postMessage:value=>sent.push(JSON.parse(value))};
        stats.status='ready';store.folder='warehouse';store.files=['北仓.txt','南仓.md']
    }""")

    # Reopen an archived chat and verify the untrusted note remains plain text.
    title='撰写依据' if lang=='zh' else 'Draft basis'
    note=title+'\n<em>source</em> & text'
    reply='Draft\n\n'+note
    page.evaluate("""reply=>{
        startView47('');nav();messages=transcript47({turns:[{ask:'Draft',reply,seq:7}]});draw(true)
    }""",reply)
    assert bubble.text_content()==reply
    basis=bubble.locator('.draftBasis19')
    assert basis.is_visible() and basis.text_content()==note and not basis.locator('em').count()
    for literal in ('{"note":"source"}','Draft\n\n'+title+'\n',reply+'\n\n'+note):
        assert page.evaluate("text=>draftText19(text)===esc(text)",literal)

    def begin(preview=False,text=original,*,prior=False,thread='',git=False):
        page.evaluate("""({preview,prior,thread,git})=>{
            startView47(thread);
            if(thread){
                chat47.data={id:thread,jobs:[],turns:[]};
                chat47.folder59=store.folder
            }
            if(prior)messages=[{user:true,text:'上一条'},{user:false,text:'尚未保存'}];
            if(git)view47.status={root:'project',request:77};
            nav();draw(true);
            $('#preview').checked=preview;sent.length=0
        }""",dict(preview=preview,prior=prior,thread=thread,git=git))
        prompt.fill(text)
        prompt.press('Enter')
        request,=page.evaluate("sent.filter(m=>m.action==='ask')")
        assert request['mode']=='smart' and request['preview']==preview
        return dict(type='error',editAgreement=True,request61=request['request61'],thread47=request['thread47'],
                    text=notices['_BODY'])

    def finish(error):
        page.evaluate("""error=>{
            receive(error);
            if($('#agreementActions'))throw Error('Premature edit button');
            receive({type:'busy',value:false,phase:''})
        }""",error)

    # Workflow, handoff and watch keywords in a filename or field are data.
    # Exercise the actual Smart composer and verify the original text on the wire.
    workflow_name='我想比一下「北站.md」和「南站.txt」，关键是「票号」这一栏\n两份原值完全一致才新建「车票汇总.md」，正文只写一次原值。'
    watch_name='请帮我比一下「观察记录.md」和「南站.txt」，关键是「票号」这一栏。两份原值完全一致才新建「票据.md」，正文只写一次原值。'
    mission_name=workflow_name.replace('北站.md','合计超过2.md').replace('\n','。')
    suggested='读取「北站.md」、「南站.txt」，核对「观察窗口」，仅当原值完全相同时，写入新文件「票据.md」，只写原值。'
    for text in (workflow_name,watch_name,mission_name,suggested,
                 suggested.replace('北站.md','汇总.md').replace('观察窗口','归档').replace('票据.md','观察窗口.md'),
                 watch_name.replace('「观察记录.md」','“watch window.md”'),
                 workflow_name.replace('车票汇总','车票').replace('「票号」','《统计号》')):
        error=begin(text=text)
        request,=page.evaluate('sent')
        assert request['text']==text and request['request61']==error['request61']
        assert page.evaluate("page==='chat'&&busy&&messages.length===1&&!!queue97.active")
        finish(error)
        assert edit.is_enabled() and page.evaluate("sent.length===1&&!busy")

    # Real commands outside quotes and explicit task modes retain their
    # own routes and receive the unmodified goal, including quoted values.
    for mode,text,action,cmd in (
            ('smart','请帮我观察窗口。'+watch_name,'watch45','choose'),
            ('smart','暂停观察','watch45','pause'),
            ('smart','读取“销售.xlsx”，合计超过 300 元才生成报告并归档。','mission','start'),
            ('smart',workflow_name+'合计超过2才归档。','mission','start'),
            ('mission',mission_name,'mission','start'),
            ('smart',workflow_name+'再汇总两份原件。','studio','generate'),
            ('flow',workflow_name,'studio','generate')):
        page.evaluate("""mode=>{
            page='chat';startView47('');$('#mode').value=mode;nav();draw(true);sent.length=0
        }""",mode)
        prompt.fill(text)
        prompt.press('Enter')
        command,=page.evaluate('sent')
        assert command['action']==action and command['cmd']==cmd,command
        if cmd!='pause':assert command['goal']==text
        page.evaluate("page='chat';receive({type:'busy',value:false,phase:''})")
    print('Local agreement quoted names and shortcut routing OK (simulated host)',lang)

    # Use the actual host notices and an unrelated synthetic request. Changing
    # the interface language must never change the submitted text or draft.
    sample='核对「素锦.txt」和「青纱.md」的「纬线 / code」，写入「绢样.txt」。'
    for notice in (notices['_HINT'],notices['_QUOTE_HINT'],notices['_SOURCES'],*notices['_MESSAGES'].values(),
                   '请先替换草稿里的占位文字。 / Replace the draft placeholders first.'):
        finish(dict(begin(text=sample),text=notice))
        assert bubble.text_content()==notice.split(' / ')[lang=='en'] and not toast.count()
        assert page.locator('.bubble.mine').text_content().startswith(sample) and edit.is_enabled()
    prompt.fill('D:/样本 / custom')
    for choice in ('en' if lang=='zh' else 'zh',lang):
        page.evaluate("choice=>receive({type:'language31',choice,system:'zh'})",choice)
        assert bubble.text_content()==notice.split(' / ')[choice=='en'] and not toast.count()
        assert prompt.input_value()=='D:/样本 / custom' and edit.is_disabled()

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
        error.update(agreementGap=key,text=notices['_MESSAGES'][key])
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
        slot_hint=page.locator('#agreementSlot')
        assert not toast.count() and slot_hint.count()==int(bool(slot))
        if slot:
            selected=prompt.evaluate('p=>p.value.slice(p.selectionStart,p.selectionEnd)')
            assert selected==slot and slot in slot_hint.text_content()
            assert ('替换' if lang=='zh' else 'Replace') in slot_hint.text_content()
            assert slot_hint.bounding_box()['y']+slot_hint.bounding_box()['height']<=prompt.bounding_box()['y']
            prompt.focus()
            page.keyboard.insert_text(replacement)
            assert prompt.input_value()==expected.replace(slot,replacement) and not slot_hint.count()
        page.evaluate('draw()')
        assert not edit.count() and not fill.count()
        assert page.evaluate("sent.length===1&&!chat47.drafts.size&&!has57()&&!busy&&$('#preview').checked")

    # A notice is localized only on the live, correlated error. Other errors,
    # path separators, quoted messages and independent alerts stay intact.
    path='无法读取 D:/衣料/青纱.md / Access denied'
    for patch in (dict(text=path),dict(editAgreement=False),dict(request61=0)):
        error={**begin(text=notices['_HINT']),**patch}
        finish(error)
        assert bubble.text_content()==toast.text_content(timeout=1000)==error['text']
        assert page.locator('.bubble.mine').text_content().startswith(notices['_HINT'])
    finish(begin())
    assert edit.is_enabled() and toast.text_content(timeout=1000)==error['text']
    # Clear only the simulated independent alert between scenarios.
    page.evaluate("clearTimeout(toastTimer);$('#toast').className=''")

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

    # A separate, explicit two-click path. No source contents or request text
    # are sent in the second command. A real browser gesture is required twice.
    token='0a19'*8
    request_text='新文件叫「结果.txt」。帮忙对对「北仓.txt」和「南仓.md」的「箱码」，一模一样才建，里面就写一遍原值。'
    draft='读取「北仓.txt」、「南仓.md」，核对「箱码」，仅当原值完全相同时，写入新文件「结果.txt」，只写原值。'
    review=page.locator('.bubble.mine #reviewAgreement')
    use=page.locator('.bubble.mine #useAgreement')
    suggestion=page.locator('#agreementDraft')
    roles=page.locator('#agreementActions #agreementRoles')
    note=page.locator('#agreementActions .agreementReview')

    def check_summary(names,field='箱码',target='结果.txt'):
        zh=lang=='zh'
        assert roles.is_visible() and suggestion.is_visible() and not review.count()
        assert roles.locator('dt').all_text_contents()==(
            ['来源','字段','条件','新文件','正文'] if zh else ['Sources','Field','Condition','New file','Contents'])
        assert roles.locator('dd').all_text_contents()==[
            ('、' if zh else ', ').join(names),field,
            '所有来源的原值完全相同时才新建。' if zh else 'Create only if the original values match exactly across all sources.',
            target,'只写一次原值。' if zh else 'Write the original value once and nothing else.']
        assert ('手动发送并审批新计划' if zh else 'send it yourself and approve the new plan') in note.inner_text()
        assert page.evaluate("sent.map(m=>m.action).join(',')==='ask,reviewAgreement'")

    def offer(text=request_text,**patch):
        error=dict(begin(text=text),reviewToken=token,text=notices['_HINT'])
        error.update(patch)
        finish(error)
        return error

    def start_review(text=request_text):
        error=offer(text)
        assert review.count()==1 and review.inner_text()==('本机模型整理' if lang=='zh' else 'Suggest with local model'),text
        page.evaluate("$('#reviewAgreement').click()")
        assert page.evaluate('sent.length===1')
        review.click(timeout=4000)
        assert not review.count() and not use.count() and not roles.count() and not prompt.input_value()
        payload=dict(request61=error['request61'],thread47=error['thread47'],reviewToken=token)
        assert page.evaluate('sent.slice(1)')==[dict(action='reviewAgreement',**payload)]
        page.evaluate("receive({type:'busy',value:true,phase:'review'})")
        assert not edit.count() and not use.count()
        return dict(type='reviewAgreement',draft=draft,**payload)

    def finish_review(reply=None):
        if reply is not None:
            page.evaluate('m=>receive(m)',reply)
            assert not use.count() and not roles.count()
        page.evaluate("receive({type:'busy',value:false,phase:''})")

    # Offsets refer to the trimmed request in UTF-16, not Python characters.
    # Keep the original whitespace, and treat even markup as literal text.
    span=page.locator('#agreementSpan')
    clause='保持原有排版'
    unclear='  '+request_text+' \n  '+clause+'。  '
    evidence=['一模一样才建','里面就写一遍原值']

    def offsets(text,part=clause):
        prefix=text.strip().split(part,1)[0]
        return [len(s.encode('utf-16-le'))//2 for s in (prefix,prefix+part)]

    def check_selection(text,part=clause):
        assert edit.is_enabled() and not prompt.input_value()
        page.evaluate("$('#editAgreement').click()")
        assert not prompt.input_value()
        prompt.focus()
        edit.click(timeout=4000)
        assert not span.count() and prompt.input_value()==text
        assert prompt.evaluate('p=>p.value.slice(p.selectionStart,p.selectionEnd)')==part
        assert page.evaluate("document.activeElement===$('#prompt')&&!busy")

    markup='<b id="forged">保留原文</b>'
    raw_text='  📄'+request_text+'\n  '+markup+'。 \n'
    offer(raw_text,clarifySpan=offsets(raw_text,markup))
    assert span.text_content()==markup and not page.locator('#forged').count()
    assert not review.count() and not fill.count()
    check_selection(raw_text,markup)
    assert page.evaluate("sent.length===1")

    bounds=offsets(unclear)
    for bad in (None,[],[0],[0,0],[-1,1],[0,9000],[True,2],[0.5,2],['0',2],
                [bounds[0]+1,bounds[1]],bounds+[1],[0,bounds[1]]):
        offer(unclear,reviewOnly=True,clarifySpan=bad)
        assert not span.count() and not review.count() and not fill.count() and edit.is_enabled()
    for extra in (dict(reviewOnly=False),dict(reviewOnly=1),dict(reviewOnly=True,reviewToken='X'*32),
                  dict(reviewOnly=True,agreementGap='body')):
        offer(unclear,clarifySpan=bounds,**extra)
        assert not review.count() and not fill.count() and not use.count() and edit.is_enabled()
    offer(unclear,reviewOnly=True)
    assert not review.count() and edit.is_enabled()

    # A fresh ordinary turn may start one local interpretation. Never post
    # the text again, overwrite a new draft, or render a suggested rewrite.
    context='今天轮班'
    auto='核对「北仓.txt」和「南仓.md」的「箱码」。'+context+'。两份原值完全一致才新建「结果.txt」。正文只写一次原值。'
    auto_span=offsets(auto,context)
    auto_flags=dict(reviewOnly=True,clarifySpan=auto_span,checkNow=True,reviewToken=token)
    for guard in ('preview','draft','invalid','nonbool','missingSpan','gap'):
        error={**begin(preview=guard=='preview',text=auto),**auto_flags}
        if guard=='draft':prompt.fill('有内容')
        if guard=='invalid':error['reviewToken']='broken'
        if guard=='nonbool':error['checkNow']=1
        if guard=='missingSpan':del error['clarifySpan']
        if guard=='gap':error['agreementGap']='equality'
        finish(error)
        assert page.evaluate('sent.length===1&&!busy'),guard
        if guard=='draft':
            assert prompt.input_value()=='有内容'
            prompt.fill('')
    error=offer(auto,**auto_flags)
    expected=dict(action='reviewAgreement',thread47='',request61=error['request61'],reviewToken=token)
    assert page.evaluate("sent.slice(1)")==[expected] and page.evaluate('busy')
    assert not fill.count() and not use.count() and not suggestion.count()
    page.evaluate("receive({type:'busy',value:true,phase:'review'})")
    answer=dict(type='reviewAgreement',draft='',reason='clarify',reviewToken=token,thread47='',
                request61=error['request61'],evidence=['两份原值完全一致才新建','正文只写一次原值'])
    finish_review(answer)
    assert roles.locator('dd').all_text_contents()[-2:]==answer['evidence']
    assert span.text_content()==context and not use.count() and not fill.count()
    assert not prompt.input_value() and not review.count() and edit.is_enabled()
    page.evaluate("receive({type:'busy',value:false,phase:''})")
    assert page.evaluate("sent.slice(1)")==[expected]
    check_selection(auto,context)

    def start_check(text=unclear):
        error=offer(text,clarifySpan=offsets(text),reviewOnly=True)
        assert span.text_content()==clause and not fill.count()
        assert review.inner_text()==('本机核对理解' if lang=='zh' else 'Check interpretation locally')
        page.evaluate("$('#reviewAgreement').click()")
        assert page.evaluate('sent.length===1')
        review.click(timeout=4000)
        payload=dict(request61=error['request61'],thread47=error['thread47'],reviewToken=token)
        assert page.evaluate('sent.slice(1)')==[dict(action='reviewAgreement',**payload)]
        page.evaluate("receive({type:'busy',value:true,phase:'review'})")
        return dict(type='reviewAgreement',draft='',reason='clarify',evidence=evidence,**payload)

    reply=start_check()
    page.evaluate('m=>receive(m)',dict(reply,reviewToken='f'*32,draft=draft))
    prompt.fill('  稍后再发  ')
    finish_review(reply)
    assert edit.is_disabled() and prompt.input_value()=='  稍后再发  '
    assert roles.locator('dd').all_text_contents()==[
        '北仓.txt、南仓.md' if lang=='zh' else '北仓.txt, 南仓.md','箱码','结果.txt',*evidence]
    assert ('只读' if lang=='zh' else 'read-only') in note.inner_text()
    assert ('核对所有限制' if lang=='zh' else 'Check every constraint') in note.inner_text()
    assert not review.count() and not fill.count() and not use.count() and not suggestion.count()
    prompt.fill('')
    check_selection(unclear)
    assert page.evaluate("sent.map(m=>m.action).join(',')==='ask,reviewAgreement'")

    # A matching but malformed first reply consumes the review. A valid
    # conventional draft must never be adoptable on this path.
    for patch in (dict(draft=draft),dict(draft=None),dict(reason='roles'),dict(evidence=None),
                  dict(evidence=evidence[::-1]),dict(evidence=[evidence[0]]*2),
                  dict(evidence=[evidence[0],markup]),dict(evidence=['一样',evidence[1]]),
                  dict(evidence=[evidence[0],['写原值']]),dict(evidence=[*evidence,'第三段'])):
        reply=start_check()
        page.evaluate('m=>receive(m)',dict(reply,**patch))
        finish_review(reply)
        assert edit.is_enabled() and not prompt.input_value() and not page.locator('#forged').count()
        assert not roles.count() and not use.count() and not suggestion.count() and not review.count()
    for bad in (unclear.replace('箱码',evidence[0]).replace('，'+evidence[0],'，完全相同才建'),
                unclear.replace('北仓.txt',evidence[1]+'.txt').replace('，'+evidence[1],'，只抄原值'),
                unclear.replace('新文件叫',''),unclear.replace('箱码','“箱码”')):
        finish_review(start_check(bad))
        assert not roles.count() and not use.count() and edit.is_enabled()
    reply=start_check()
    finish_review(dict(reply,reason='service',evidence=[],error=markup))
    assert ('本机模型请求失败' if lang=='zh' else 'request to the local model failed') in note.inner_text()
    check_selection(unclear)
    stale=start_check()
    page.evaluate("startView47('');draw()")
    finish_review(stale)
    assert not roles.count() and not edit.count() and not use.count() and not prompt.input_value()
    print('Local agreement passage selection and read-only review OK (simulated host)',lang)

    # The host can offer a suggestion on the first Smart turn only. Wait for
    # the original completion and send exactly the same four keys as a click.
    def start_suggestion(text=request_text):
        error=dict(begin(text=text),text=notices['_HINT'],reviewToken=token,suggestNow=True)
        page.evaluate('m=>receive(m)',error)
        assert page.evaluate("busy&&sent.length===1&&!$('#agreementActions')")
        page.evaluate("receive({type:'busy',value:false,phase:''})")
        payload=dict(request61=error['request61'],thread47='',reviewToken=token)
        assert page.evaluate('sent.slice(1)')==[dict(action='reviewAgreement',**payload)]
        assert page.evaluate("busy&&!$('#agreementActions')&&!$('#prompt').value")
        page.evaluate("receive({type:'busy',value:true,phase:'review'})")
        return dict(type='reviewAgreement',draft=draft,**payload)

    prepared=('已按原话整理好建议。请核对后再使用，尚未读取文件。',
              'I’ve prepared a suggestion based on your original request. Review it before use. No files have been read.')
    reply=start_suggestion()
    for patch in (dict(request61=0),dict(thread47='b'*32),dict(reviewToken='b'*32)):
        page.evaluate('m=>receive(m)',dict(reply,draft='',reason='service',**patch))
    finish_review(reply)
    finish_review()  # Duplicate completion cannot spend the same offer again.
    check_summary(['北仓.txt','南仓.md'])
    assert bubble.text_content()==prepared[lang=='en'] and suggestion.text_content()==draft
    assert edit.is_enabled() and use.is_enabled() and not fill.count() and not span.count()
    assert page.evaluate("document.activeElement===$('#prompt')&&!busy&&!has57()&&!selected")
    page.evaluate("$('#useAgreement').click()")
    assert not prompt.input_value() and page.evaluate('sent.length===2')
    use.click(timeout=4000)
    assert prompt.input_value()==draft and not use.count() and page.evaluate('sent.length===2')

    # A literal field can itself name a shortcut. Even after a real fill
    # click, only Enter submits the verified draft for a new Smart decision.
    reply=start_suggestion(watch_name.replace('观察记录.md','北站.md').replace('票号','观察窗口'))
    finish_review(dict(reply,draft=suggested))
    use.click(timeout=4000)
    assert prompt.input_value()==suggested and page.evaluate('sent.length===2')
    prompt.press('Enter')
    assert page.evaluate("sent.map(m=>m.action).join(',')==='ask,reviewAgreement,ask'")
    resubmitted=page.evaluate('sent.at(-1)')
    assert resubmitted['text']==suggested and resubmitted['mode']=='smart'
    assert resubmitted['request61']!=reply['request61']
    finish_review()

    # Invalid flags, tokens, conflicts (even null or false), and mixed
    # read-only offers cannot start either kind of automatic review.
    for patch in (dict(suggestNow=1),dict(suggestNow='true'),dict(suggestNow=False),
                  dict(reviewToken='A'*32),dict(reviewToken=[token]),dict(reviewToken=token+'\n'),
                  dict(agreementGap='body'),dict(agreementGap=None),dict(checkNow=False),
                  dict(reviewOnly=False),dict(clarifySpan=None),dict(draft=draft),auto_flags,
                  dict(editAgreement=False),dict(thread47='f'*32),dict(request61=0)):
        offer(auto if patch is auto_flags else request_text,**{'suggestNow':True,**patch})
        assert page.evaluate('sent.length===1&&!busy') and not use.count() and not prompt.input_value(),patch
    offer(request_text.replace('「箱码」','箱码'),suggestNow=True)
    assert page.evaluate('sent.length===1&&!busy') and not use.count()

    # A persisted conversation and an unsaved transcript both still support
    # a deliberate local review. Clearing the input never makes them fresh.
    for prior in (dict(thread='e'*32),dict(prior=True)):
        error=dict(begin(text=request_text,**prior),text=notices['_HINT'],reviewToken=token,suggestNow=True)
        finish(error)
        assert review.is_enabled() and page.evaluate('sent.length===1&&!busy')
        review.click(timeout=4000)
        payload=dict(request61=error['request61'],thread47=error['thread47'],reviewToken=token)
        assert page.evaluate('sent.slice(1)')==[dict(action='reviewAgreement',**payload)]
        page.evaluate("receive({type:'busy',value:true,phase:'review'})")
        finish_review(dict(type='reviewAgreement',draft=draft,**payload))
        check_summary(['北仓.txt','南仓.md'])

    # These submissions cannot acquire an agreement offer, even from a
    # forged error carrying the most recent request number.
    for kind in ('temporary47','once48','attachments'):
        page.evaluate("""kind=>{
            startView47('',kind==='temporary47');
            if(kind==='once48'){chat47.once='quote';$('#mode').value='chat'}
            if(kind==='attachments')addSource57('北仓.txt');
            nav();draw(true);sent.length=0
        }""",kind)
        prompt.fill(request_text)
        prompt.press('Enter')
        sent,=page.evaluate('sent')
        assert sent['action']=='ask' and sent[kind] and 'request61' not in sent,kind
        finish(dict(type='error',text=notices['_HINT'],editAgreement=True,thread47='',suggestNow=True,
                    reviewToken=token,request61=page.evaluate('source61.serial')))
        assert not review.count() and not edit.count() and page.evaluate("sent.length===1&&!busy")

    for guard in ('preview','git','edited','focus','blur','task','popup','ime','toggled','attachment','queued','stop'):
        error=dict(begin(text=request_text,preview=guard=='preview',git=guard=='git'),reviewToken=token,suggestNow=True)
        if guard=='preview':page.evaluate("$('#preview').checked=false")
        if guard=='git':page.evaluate("view47.status=null")
        if guard=='edited':
            prompt.fill('下一条')
            prompt.fill('')
        if guard=='focus':
            page.locator('#preview').focus()
            assert page.evaluate("document.activeElement===$('#preview')")
            prompt.focus()
        if guard=='blur':prompt.evaluate('p=>p.blur()')
        if guard=='task':page.evaluate("()=>{for(const id of [7,0])receive({type:'focus',id})}")
        if guard=='popup':page.evaluate("popup('test','test')")
        if guard=='ime':prompt.dispatch_event('compositionstart')
        if guard=='toggled':page.evaluate("$('#preview').click();$('#preview').click()")
        if guard=='attachment':assert page.evaluate("addSource57('北仓.txt')")
        if guard=='queued':
            prompt.fill('排队请求')
            prompt.press('Enter')
            assert page.evaluate('queue97.wait.length===1')
        if guard=='stop':page.evaluate("()=>{for(const stopped of [true,false])receive({type:'safety92',stopped})}")
        finish(error)
        if guard=='popup':page.evaluate("$('#popup').close()")
        if guard=='ime':prompt.dispatch_event('compositionend')
        finish_review()
        assert page.evaluate("sent.length===1&&!busy") and not use.count(),guard

    # Never convert an invalid first result, a refusal or a missing reply
    # into a suggestion. Preserve any next draft and allow original recovery.
    for bad in (None,dict(draft='',reason='service'),dict(reason='roles'),dict(evidence=[]),
                dict(draft=draft.replace('箱码','箱号')),dict(draft=draft.replace('完全相同','基本相同'))):
        reply=start_suggestion()
        finish_review(None if bad is None else dict(reply,**bad))
        prompt.fill('  仍在编辑  ')
        page.evaluate('m=>receive(m)',reply)
        assert bubble.text_content()==notices['_HINT'].split(' / ')[lang=='en']
        assert not roles.count() and not use.count() and not review.count() and not suggestion.count()
        assert edit.is_disabled() and prompt.input_value()=='  仍在编辑  '
        prompt.fill('')
        edit.click(timeout=4000)
        assert prompt.input_value()==request_text and page.evaluate("sent.length===2&&!busy")
    print('Local first-turn agreement suggestion and manual fallback OK (simulated host)',lang)

    # A changed composer revokes an in-flight automatic offer, even between
    # the matching response and its completion. Only the host can clear busy.
    for guard in ('edit','clear','preview','ime','context','afterReply','silent'):
        reply=start_suggestion()
        if guard in ('afterReply','silent'):page.evaluate('m=>receive(m)',reply)
        if guard in ('edit','clear','afterReply'):prompt.fill('  保留新草稿  ')
        if guard in ('clear','afterReply'):prompt.fill('')
        if guard=='preview':page.evaluate("$('#preview').click();$('#preview').click()")
        if guard=='ime':
            prompt.dispatch_event('compositionstart')
            prompt.dispatch_event('compositionend')
        if guard=='context':
            page.evaluate("""()=>{
                view47.waiting='status';
                receive({type:'panels47',request:view47.serial,root:'project'});
                view47.status=null
            }""")
        if guard=='silent':prompt.evaluate("p=>p.value='  保留新草稿  '")
        assert page.evaluate("busy&&$('#send').disabled&&sent.length===2"),guard
        finish_review(None if guard in ('afterReply','silent') else reply)
        page.evaluate('m=>{receive(m);receive({type:"busy",value:false,phase:""})}',reply)
        assert prompt.input_value()==('  保留新草稿  ' if guard in ('edit','silent') else ''),guard
        prompt.fill('')
        assert not page.locator('#agreementActions').count() and not suggestion.count(),guard
        assert bubble.text_content()==notices['_HINT'].split(' / ')[lang=='en']
        assert page.evaluate("!busy&&!$('#send').disabled&&sent.map(m=>m.action).join(',')==='ask,reviewAgreement'")
    print('Local in-flight agreement suggestion revocation OK (simulated host)',lang)

    # Isolate this regression from prior tests of generic error notifications.
    page.evaluate("clearTimeout(toastTimer);$('#toast').className=''")
    reason=note.locator('#agreementReason')
    reasons={
        'unavailable':('整理会话已变更或已过期。','The review session changed or expired.'),
        'service':('本机模型请求失败。','The request to the local model failed.'),
        'declined':('本机模型未给出完整建议。','The local model did not provide a complete suggestion.'),
        'abstained':('本机模型未能确认这条请求的含义。','The local model could not confirm what this request means.'),
        'roles':('建议中的文件或字段与原请求不符。','The suggested files or field do not match your original request.'),
        'evidence':('建议的依据与原请求不符。','The evidence for the suggestion does not match your original request.'),
    }
    guidance=('点击“编辑原请求”可将原文填回空白草稿。检查后需手动发送。',
              'Choose “Edit original request” to restore the text to an empty draft. Review it and send it yourself.')

    # A recognized reason belongs only to the first matching empty reply.
    # Simulate an unrelated error detail that must never enter the UI.
    raw='RAW_HOST_ERROR<button id="forged">X</button>'
    original_review='  '+request_text.replace('。帮忙','。\n帮忙')+'  '
    for code,labels in reasons.items():
        reply=start_review(original_review)
        empty=dict(reply,draft='',reason=code,text=raw,error=raw)
        page.evaluate('m=>receive(m)',empty)
        assert not note.count() and not edit.count()
        finish_review(reply)  # A later valid draft cannot replace a refusal.
        assert reason.is_visible() and reason.inner_text()==labels[lang=='en'],note.text_content()
        assert note.locator('small').inner_text()==guidance[lang=='en']
        assert not toast.count() and 'RAW_HOST_ERROR' not in page.content() and not page.locator('#forged').count()
        assert not use.count() and not review.count() and not fill.count() and not roles.count() and not suggestion.count()
        assert edit.is_enabled() and not prompt.input_value()
        page.evaluate("$('#editAgreement').click()")
        assert not prompt.input_value() and edit.is_enabled()
        edit.click(timeout=4000)
        assert prompt.input_value()==original_review and not note.count() and not edit.count()
        prompt.press('Control+End')
        page.keyboard.insert_text('再核对一次。')
        page.evaluate('m=>{receive(m);draw()}',empty)
        assert prompt.input_value()==original_review+'再核对一次。' and not note.count()
        assert page.evaluate("sent.map(m=>m.action).join(',')==='ask,reviewAgreement'&&!busy")
    print('Local agreement failure reasons and manual recovery OK (simulated host)',lang)

    # Language changes redraw only the message. Neither a late reply nor a
    # stale enabled button may replace text entered while waiting.
    normal_size=page.viewport_size
    page.set_viewport_size(dict(width=560,height=720))
    reply=start_review()
    prompt.fill('  保留我的下一条草稿\n')
    finish_review(dict(reply,draft='',reason='evidence'))
    for choice in ('en' if lang=='zh' else 'zh',lang):
        page.evaluate("choice=>receive({type:'language31',choice,system:'zh'})",choice)
        page.evaluate('m=>receive(m)',dict(reply,draft='',reason='service'))
        assert reason.inner_text()==reasons['evidence'][choice=='en']
        assert note.locator('small').inner_text()==guidance[choice=='en']
        assert edit.is_disabled() and prompt.input_value()=='  保留我的下一条草稿\n'
        assert note.evaluate("el=>el.scrollWidth<=el.clientWidth+1&&el.getBoundingClientRect().right<=innerWidth+1")
    prompt.fill('')
    assert edit.is_enabled()
    prompt.evaluate("p=>p.value='unannounced change'")
    edit.click(timeout=4000)
    assert edit.is_disabled() and prompt.input_value()=='unannounced change'
    prompt.fill('')
    edit.click(timeout=4000)
    assert prompt.input_value()==request_text and not note.count()
    assert page.evaluate("sent.map(m=>m.action).join(',')==='ask,reviewAgreement,localeChanged31,localeChanged31'")
    page.set_viewport_size(normal_size)

    # Absence, malformed codes and invalid drafts use the existing generic
    # failure text. Do not coerce a code or display extra host fields.
    invalid=[dict(reason=x,draft='') for x in ('__proto__','SERVICE',raw,['service'],{'code':'roles'},1,None)]
    invalid.extend(dict(reason='service',draft=x) for x in (None,False,0,[],[draft],' ',raw))
    for patch in [dict(reason='service'),dict(draft=''),*invalid]:
        reply=start_review()
        del reply['draft']
        finish_review(dict(reply,**patch))
        assert not reason.count() and ('成对的引号' if lang=='zh' else 'Quote each source filename') in note.text_content(),patch
        assert not toast.count() and 'RAW_HOST_ERROR' not in page.content() and edit.is_enabled() and not prompt.input_value()
    print('Local agreement invalid replies, draft protection and locale changes OK (simulated host)',lang)

    for value in ('a'*31,'a'*33,'A'*32,'q'*32,[token],None):
        offer(reviewToken=value)
        assert edit.count() and not review.count()
    offer(agreementGap='body')
    assert fill.count() and not review.count()
    offer()
    prompt.fill('正在写下一条')
    assert review.is_disabled() and edit.is_disabled()
    prompt.fill('')
    assert review.is_enabled()

    reply=start_review()
    assert not toast.count() and bubble.text_content()==notices['_HINT'].split(' / ')[lang=='en']
    for patch in (dict(request61=0),dict(thread47='d'*32),dict(reviewToken='b'*32)):
        page.evaluate('m=>receive(m)',{**reply,**patch,'draft':'','reason':'service'})
    prompt.fill('手头的草稿')
    page.locator('#mode').focus()
    finish_review(dict(reply,reason='roles'))
    assert not reason.count()
    assert suggestion.text_content()==draft and request_text in page.locator('.bubble.mine').inner_text()
    check_summary(['北仓.txt','南仓.md'])
    assert use.is_disabled() and edit.is_disabled() and prompt.input_value()=='手头的草稿'
    assert page.evaluate("document.activeElement===$('#mode')")
    prompt.fill('')
    page.evaluate("$('#useAgreement').click()")
    assert use.is_enabled() and not prompt.input_value()
    assert use.inner_text()==('填入空白草稿' if lang=='zh' else 'Fill empty draft')
    page.locator('#mode').focus()
    use.click(timeout=4000)
    assert prompt.input_value()==draft and page.evaluate("document.activeElement===$('#mode')")
    assert not toast.count() and not page.locator('#agreementSlot').count()
    page.evaluate('m=>{receive(m);draw()}',reply)
    assert not use.count() and not edit.count() and not review.count() and not suggestion.count() and not roles.count()
    assert page.evaluate("sent.length===2&&!chat47.drafts.size&&!has57()&&!busy")

    six='「北仓.txt」、「南仓.md」、「东仓.md」、「西仓.txt」、「中仓.txt」、「总仓.md」'
    reply=start_review(request_text.replace('「北仓.txt」和「南仓.md」',six))
    expanded=draft.replace('「北仓.txt」、「南仓.md」',six)
    finish_review(dict(reply,draft=expanded))
    assert use.is_visible() and suggestion.text_content()==expanded
    check_summary(['北仓.txt','南仓.md','东仓.md','西仓.txt','中仓.txt','总仓.md'])
    page.evaluate("post('reconnect');draw()")
    assert not use.count() and not suggestion.count() and not roles.count() and not prompt.input_value()

    # Six different quote pairs. Only the fixed Chinese draft is adoptable.
    mixed='“北仓.txt”、‘南仓.md’、《东仓.md》、"西仓.txt"、\x60中仓.txt\x60、「总仓.md」'
    test_text='帮我比对'+mixed+'的“箱码”，只有原值完全相同才另建一个名为《结果.txt》的新文件，只写一次原值。'
    reply=start_review(test_text)
    finish_review(dict(reply,draft=expanded))
    check_summary(['北仓.txt','南仓.md','东仓.md','西仓.txt','中仓.txt','总仓.md'])
    assert test_text in page.locator('.bubble.mine').inner_text() and suggestion.text_content()==expanded
    use.click(timeout=4000)
    assert prompt.input_value()==expanded and not roles.count() and page.evaluate('sent.length===2')

    for target in ('要求创建一个叫做“结果.txt”的新文件','创建一份叫做“结果.txt”',
                   '我想要一个叫《结果.txt》的新文件','保存到"结果.txt"'):
        text=target+'。请核对‘箱码’在「北仓.txt」以及\x60南仓.md\x60中的原值，完全相同才新建，只写一次原值。'
        finish_review(start_review(text))
        check_summary(['北仓.txt','南仓.md'])
        assert use.is_enabled() and suggestion.text_content()==draft
        edit.click(timeout=4000)
        assert prompt.input_value()==text and not roles.count()
    finish_review(start_review('请核对两份原件“北仓.txt”和《南仓.md》的‘箱码’，原值完全相同才新建，只写一次原值。新文件名：“结果.txt”。'))
    check_summary(['北仓.txt','南仓.md'])
    offer('新文件名：“结果.txt”。')
    assert not edit.count() and not review.count() and not roles.count()

    # Long unbroken literals must wrap, including next to the English labels.
    normal_size=page.viewport_size
    page.set_viewport_size(dict(width=560,height=720))
    long_name='A'*60+'.txt'
    long_field='F'*40
    long_target='B'*60+'.md'
    def long_literals(text):
        return text.replace('北仓.txt',long_name).replace('箱码',long_field).replace('结果.txt',long_target)
    reply=start_review(long_literals(request_text))
    finish_review(dict(reply,draft=long_literals(draft)))
    check_summary([long_name,'南仓.md'],long_field,long_target)
    assert page.evaluate("""()=>['#agreementActions','.agreementReview','#agreementRoles','#agreementDraft',
                                '#agreementRoles dd','#agreementActions .btn'].every(selector=>
        Array.from(document.querySelectorAll(selector)).every(el=>el.clientWidth>0&&el.scrollWidth<=el.clientWidth+1&&
            el.getBoundingClientRect().right<=innerWidth+1))""")
    use.click(timeout=4000)
    assert prompt.input_value()==long_literals(draft) and page.evaluate('sent.length===2')
    page.set_viewport_size(normal_size)

    # Recheck the exact visible draft on a real click, even after rendering.
    finish_review(start_review())
    suggestion.evaluate("el=>el.textContent='changed after review'")
    use.click(timeout=4000)
    assert not prompt.input_value() and not use.count() and not roles.count() and edit.is_enabled()
    assert page.evaluate('sent.length===2')

    # Missing, invalid, ungrounded and late responses leave original editing available.
    switched=draft.replace('北仓.txt','结果.txt',1).replace('新文件「结果.txt」','新文件「北仓.txt」')
    def declined(text,value):
        bad=start_review(text)
        finish_review(None if value is None else dict(bad,draft=value))
        page.evaluate('m=>receive(m)',bad)
        assert edit.is_enabled() and not use.count() and not review.count() and not page.locator('#forged').count()
        assert not roles.count() and not suggestion.count() and not prompt.input_value()
        assert ('成对的引号' if lang=='zh' else 'Quote each source filename') in note.text_content()
        assert text in page.locator('.bubble.mine').text_content()
        edit.click(timeout=4000)
        assert prompt.input_value()==text and page.evaluate('sent.length===2')

    for value in (switched,None,'',[draft],draft.replace('箱码','新字段'),draft.replace('南仓.md','虚构.md'),
                  draft.replace('「北仓.txt」、「南仓.md」','「南仓.md」、「北仓.txt」'),
                  draft.replace('南仓.md」','南仓.md」、「第三份.txt」'),
                  draft.replace('完全相同','基本相同'),draft.replace('只写原值','写两次原值'),
                  draft+'<button id="forged" data-a="send">X</button>'):
        declined(request_text,value)

    # Simulate an incorrect offer even when the host should refuse one.
    # Mask only the actual destination cue when counting the sources.
    declined('请核对一份原件“北仓.txt”和《南仓.md》的‘箱码’，完全相同才创建一份叫做“结果.txt”，只写一次原值。',draft)
    declined(request_text.replace('新文件叫','一份新文件叫'),draft)
    print('Local agreement destination count checks OK (simulated host)',lang)
    for text in (request_text.replace('新文件叫',''),request_text.replace('新文件叫','建'),
                 request_text.replace('帮忙对对','核对三份原件'),
                 request_text.replace('和','和新建'),request_text.replace('和','和“多余.txt”、'),
                 request_text.replace('和','和多余.txt、'),request_text.replace('和','以及别读'),
                 request_text.replace('「北仓.txt」','北仓.txt'),request_text.replace('「箱码」','箱码'),
                 request_text.replace('箱码','“箱码”'),request_text.replace('「箱码」','“箱码」'),
                 request_text.replace('「箱码」','「箱码」和《单号》'),request_text+'”',request_text+'\x60'):
        declined(text,draft)
    for old,new in (('北仓.txt','ＮORTH.txt'),('结果.txt','ＮORTH.txt')):
        def alias(text):
            return text.replace('南仓.md','north.TXT').replace(old,new)
        declined(alias(request_text),alias(draft))
    for names in ('「北仓.txt」',six+'、「最后.txt」'):
        declined(request_text.replace('「北仓.txt」和「南仓.md」',names),draft.replace('「北仓.txt」、「南仓.md」',names))
    print('Local agreement role checks OK (simulated host)',lang)

    # A hung response may expire locally. It cannot clear global host busy.
    for interrupted in (False,True):
        late=start_review()
        if interrupted:page.evaluate('m=>receive(m)',dict(late,draft='',reason='service'))
        page.evaluate('id=>expireAgreement(id)',late['request61'])
        page.evaluate('m=>receive(m)',dict(late,draft='',reason='roles'))
        assert edit.is_enabled() and not reason.count() and page.evaluate("busy&&$('#send').disabled")
        edit.click(timeout=4000)
        finish_review(late)
        assert prompt.input_value()==request_text and not use.count() and page.evaluate('sent.length===2')

    # Display the original as plain text. Never accept nested quotes or
    # markup as a field, even when the reply copies the malicious literal.
    for literal in ('<b id="forged">箱码</b>','<b id=forged>箱码</b>'):
        declined(request_text.replace('箱码',literal),draft.replace('箱码',literal))

    for switch in ("""addSource57('北仓.txt');$('[data-remove57="0"]').click()""",
                   """for(const v of ['chat','smart']){$('#mode').value=v;$('#mode').onchange()}""",
                   """for(const folder of ['other','warehouse'])receive({...store,type:'state',folder})""",
                   """for(const stopped of [true,false])receive({type:'safety92',stopped})""",
                   """startView47('')"""):
        stale=start_review()
        page.evaluate('()=>{'+switch+';draw()}')
        finish_review(stale)
        assert not edit.count() and not use.count() and not review.count() and not prompt.input_value()

    current=start_review()
    page.evaluate('m=>receive(m)',stale)
    page.evaluate('m=>receive(m)',dict(stale,draft='',reason='unavailable'))
    finish_review()
    assert edit.count() and not use.count() and not reason.count() and current['request61']!=stale['request61']

    # An intervening request revokes even a suggestion that was already visible.
    previous=start_review()
    finish_review(previous)
    assert use.count()
    prompt.fill('下一次提问')
    prompt.press('Enter')
    page.evaluate('m=>receive(m)',previous)
    finish_review()
    assert not use.count() and not suggestion.count() and not review.count()
    assert page.evaluate("sent.map(m=>m.action).join(',')==='ask,reviewAgreement,ask'")

    error=dict(begin(text=request_text),reviewToken=token)
    prompt.fill('排队请求')
    prompt.press('Enter')
    finish(error)
    assert not review.count() and not edit.count() and not use.count()
    print('Local agreement review UI OK (simulated host)',lang)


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
