"""Isolated read-only browser. No personal profiles, scripts, downloads or forms."""
from pathlib import Path
from contextlib import contextmanager, nullcontext
from contextvars import ContextVar
from urllib.parse import urlsplit,unquote,quote,urljoin
from urllib.request import Request
import ipaddress,socket,re
from qwen import NoRedirect
import ssl,certifi,urllib.request
from agent import safe,require

LOCAL='https://workspace.invalid/'
_batch=ContextVar('isolated_browser_batch',default=None)

@contextmanager
def isolated_batch():
    """Reuse a headless process only. Each document still gets a fresh restricted context."""
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browsers={}
        token=_batch.set((pw,browsers))
        try:yield
        finally:
            _batch.reset(token)
            for browser in browsers.values():browser.close()


class BrowserUnavailable(RuntimeError):
    """Raised only when no browser instance was launched."""
def permitted_link(url,task):
    u=urlsplit(url)
    require(url in re.findall(r'https://[^\s<>"“”《》，；。！？、）]+',task),'只允许访问本次用户指令明确给出的完整 HTTPS 地址')
    require(u.scheme=='https' and u.hostname and u.port in (None,443) and not u.username and not u.password and not u.fragment and not u.query and '\\' not in url,'只支持不含参数、账号或片段的 HTTPS 地址')
    require(all(ipaddress.ip_address(info[4][0]).is_global for info in socket.getaddrinfo(u.hostname,443,type=socket.SOCK_STREAM)),'仅允许公网地址')
def local_page(root,name):
    p=safe(root,name,True)
    require(p.is_file() and p.suffix.lower() in ('.html','.htm') and p.stat().st_size<1000000,'需要工作区内小于 1 MB 的 HTML 文件')
    return LOCAL+quote(p.relative_to(root).as_posix()),p.read_text(encoding='utf-8-sig')
def load_source(root,source,task):
    if not source.startswith('https://'):return local_page(root,source)
    permitted_link(source,task)
    ctx=ssl.create_default_context()
    ctx.load_verify_locations(cafile=certifi.where())
    client=urllib.request.build_opener(urllib.request.ProxyHandler({}),NoRedirect(),urllib.request.HTTPSHandler(context=ctx))
    with client.open(Request(source,headers={'Accept':'text/html','User-Agent':'QwenDesktop/2.0'}),timeout=12) as res:
        require(res.headers.get_content_type()=='text/html','网页类型错误')
        data=res.read(1000001)
        require(len(data)<=1000000,'网页过大')
        return source,data.decode(res.headers.get_content_charset() or 'utf-8','replace')
def read_grid(page,pages):
    import hashlib
    table=page.locator('table')
    require(table.count()==1 and table.is_visible(),'请提供恰好一张可见的标准 HTML 表格')
    # Only this fixed extraction script runs. Page scripts stay disabled.
    rows=table.evaluate("""t=>{
      const visible=e=>e.getClientRects().length && e.checkVisibility({checkOpacity:true,checkVisibilityCSS:true});
      if(t.rows.length>201 || t.querySelector('input,select,button,textarea,iframe,[contenteditable]'))return null;
      return Array.from(t.rows,r=>Array.from(r.cells,c=>
        c.colSpan===1 && c.rowSpan===1 && visible(c) && c.innerText.trim()===c.textContent.trim()
          ? c.innerText.trim() : null));
    }""")
    require(rows and len(rows)>1 and 2<=len(rows[0])<=12 and all(
        len(r)==len(rows[0]) and all(isinstance(c,str) and len(c)<=90 for c in r) for r in rows),
        '表格须含表头和 1–200 行明细、2–12 列，不支持合并、隐藏、交互控件或多段内容')
    return dict(grid=rows,inputs={unquote(u[len(LOCAL):]):hashlib.sha256(v.encode()).hexdigest()
                                 for u,v in pages.items()})

def browse(root,source,link,task,dual=False,*,channel='msedge',table=False,expected_target=None):
    from playwright.sync_api import sync_playwright
    require(channel in ('msedge','chrome'),'仅支持本机 Edge 或 Chrome')
    if table:require(not source.startswith('https://'),'组合只接受工作区内的网页')
    url,html=load_source(root,source,task)
    pages={url:html}
    local=url.startswith(LOCAL)
    visual=None
    if link:
        require(link in task,'只允许点击用户点名的链接')
    pool=_batch.get()
    with (nullcontext(pool[0]) if pool else sync_playwright()) as pw:
        try:
            if pool and channel in pool[1]:
                browser=pool[1][channel]
            else:
                browser=pw.chromium.launch(channel=channel,headless=True,chromium_sandbox=True,
                    args=['--disable-background-networking','--disable-extensions','--no-first-run'])
                if pool:pool[1][channel]=browser
        except Exception as exc:
            if table:raise BrowserUnavailable('浏览器未能启动') from exc
            raise
        context=None
        try:
            context=browser.new_context(java_script_enabled=False,service_workers='block',accept_downloads=False)
            def route(r):
                req=r.request
                if req.method=='GET' and req.resource_type=='document' and req.url in pages:
                    r.fulfill(status=200,content_type='text/html; charset=utf-8',body=pages[req.url],
                      headers={'Content-Security-Policy':"default-src 'none'; style-src 'unsafe-inline'; form-action 'none'; base-uri 'none'; frame-src 'none'"})
                else:r.abort()
            context.route('**/*',route)
            page=context.new_page()
            page.set_default_timeout(7000)
            if not urlsplit(url).path:
                url=url+'/'
                pages[url]=html
            page.goto(url,wait_until='domcontentloaded')
            if link:
                item=page.get_by_role('link',name=link,exact=True)
                require(item.count()==1 and not item.get_attribute('download') and item.get_attribute('target') in (None,'','_self'),'链接不唯一或不支持此操作')
                href=item.get_attribute('href')
                require(href and not href.startswith(('#','javascript:', 'data:')),'需要普通页面链接')
                dest=urljoin(url,href)
                if local:
                    require(dest.startswith(LOCAL) and not urlsplit(dest).query and not urlsplit(dest).fragment,'只能跟随工作区内的页面')
                    target=unquote(urlsplit(dest).path[1:])
                    require(expected_target is None or target==expected_target,'链接目标已变化，未读取落地页')
                    next_url,body=local_page(root,target)
                else:
                    require(urlsplit(dest).netloc==urlsplit(url).netloc,'只允许同站点')
                    next_url,body=load_source(root,dest,task)
                pages[next_url]=body
                if dual and local:
                    from grounding import browser_click
                    visual=browser_click(page,item,link)
                else:item.click()
                page.wait_for_url(next_url,wait_until='domcontentloaded')
                url=next_url
            require(page.url==url,'不支持网页重定向')
            text=page.locator('body').inner_text()
            return dict(title=page.title()[:200],source=unquote(url[len(LOCAL):]) if local else url,
                         text=text[:5400],clipped=len(text)>5400,links=[x[:100] for x in page.locator('a').all_inner_texts()[:20]],
                         engine='Edge' if channel=='msedge' else 'Chrome',followed=link,**({'visual':visual} if visual else {}),
                         **(read_grid(page,pages) if table else {}))
        finally:
            if not pool:browser.close()
            elif context:context.close()
