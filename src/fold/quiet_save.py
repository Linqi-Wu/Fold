"""Verify an approved output's Save button with the vision model, without a visible HWND."""
import html,io,secrets
from PIL import Image
from playwright.sync_api import sync_playwright

def confirm(name,locate):
    # A fixed isolated preview, after workflow approval. Never give the page file access.
    buttons=['<button id="save">保存　Save</button>','<button id="cancel">取消　Cancel</button>']
    if secrets.randbelow(2):buttons.reverse()
    markup='''<!doctype html><meta charset="utf-8">
    <meta http-equiv="Content-Security-Policy" content="default-src 'none';style-src 'unsafe-inline'">
    <style>body{background:#f6f6f6;font:18px 'Microsoft YaHei';padding:26px 32px;margin:0}
    h1{font-size:23px;font-weight:500;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;margin:0}
    p{margin:26px 0 34px}button{border:0;background:#171717;color:#fff;font:bold 21px 'Microsoft YaHei';height:64px;width:284px;border-radius:8px}
    nav{display:flex;justify-content:space-between}</style>
    <h1>新文件　/　'''+html.escape(name)+'</h1><p>请选择操作</p><nav>'+''.join(buttons)+'</nav>'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(channel='msedge',headless=True,chromium_sandbox=True,
            args=['--disable-background-networking','--disable-extensions','--no-first-run'])
        try:
            ctx=browser.new_context(viewport={'width':660,'height':240},offline=True,java_script_enabled=False,
                                    service_workers='block',accept_downloads=False)
            page=ctx.new_page()
            page.set_content(markup)
            save=page.locator('#save')
            r=save.bounding_box()
            box=[r['x'],r['y'],r['x']+r['width'],r['y']+r['height']]
            pixels=page.screenshot(scale='css')
            proof=locate(Image.open(io.BytesIO(pixels)).convert('RGB'),'保存 Save button',box)
            if not proof.get('checked') or save.bounding_box()!=r or page.screenshot(scale='css')!=pixels:
                raise ValueError('保存画面发生变化，未写入')
            # Playwright's pointer is local to the headless page. No OS mouse or keyboard.
            page.mouse.click(*proof['point'])
            if page.locator('#save:focus').count()!=1:raise ValueError('后台保存按钮核验失败，未写入')
            return dict(proof,background=True)
        finally:browser.close()
