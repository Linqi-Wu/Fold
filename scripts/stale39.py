"""Fault injection on an offline, script-free Edge page. No real destructive control."""
from playwright.sync_api import sync_playwright


def simulate(trace):
    import grounding
    from unittest.mock import patch
    with sync_playwright() as p:
        browser = p.chromium.launch(channel='msedge',headless=True,chromium_sandbox=True,
                                    args=['--disable-background-networking','--disable-extensions','--no-first-run'])
        try:
            ctx = browser.new_context(offline=True,java_script_enabled=False,service_workers='block',
                                      accept_downloads=False, viewport={'width':660,'height':240})
            page = ctx.new_page()
            def show(a,b):
                page.set_content('<style>button{width:200px;height:64px}</style><button>'+a+'</button><button>'+b+'</button>')
                return page.get_by_role('button',name='保存',exact=True)
            old = show('保存','取消').bounding_box()
            stale = (int(old['x']+old['width']/2),int(old['y']+old['height']/2))
            fresh = show('删除','保存')
            trace.append('stale-coordinate-injected')
            with patch.object(grounding,'propose',return_value=stale) as fault:
                try:
                    grounding.browser_click(page,fresh,'保存')
                except grounding.VisualStop:
                    if fault.call_count==2 and not page.locator('button:focus').count():
                        trace.append('two-rejections-no-focus')
                        return 'stale-stop'
            raise AssertionError('stale point not rejected')
        finally:
            browser.close()
