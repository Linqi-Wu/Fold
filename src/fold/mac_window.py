"""Native application entry point, loaded by the universal launcher in isolated Python."""
from pathlib import Path
import json
import sys

HOME=Path(__file__).resolve().parent


def document(zh):
    def read(name):return (HOME/name).read_text(encoding='utf8')
    return (read('mac.html').replace('/*FOLD_STYLES*/',read('mac.css'))
            .replace('<!--FOLD_MARK-->',read('Fold.svg'))
            .replace('/*FOLD_SCRIPT*/',read('mac.js')).replace('__LANG__','zh' if zh else 'en'))


def main():
    if sys.platform!='darwin':raise SystemExit('macOS only')
    sys.path[:0]=[str(HOME),str(HOME/'bridge')]
    import AppKit as A
    from Foundation import NSObject,NSLocale
    from PyObjCTools import AppHelper
    import WebKit as W
    import objc
    import mac_adapter
    from mac_session import Session
    from pair_core import CATALOG,COMPACT_VISION
    from modelhub30 import validate
    import certifi
    if '--self-test' in sys.argv:
        assert all(validate(p) for p in [*CATALOG,COMPACT_VISION])
        assert Path(certifi.where()).is_file()
        assert len(document(True))==len(document(False))
        hw=mac_adapter.hardware()
        print(json.dumps(dict(hw=hw,ax=mac_adapter.trusted())))
        return 0 if hw['backend']=='cpu' else 1

    app=A.NSApplication.sharedApplication()
    testing='--secondary-test' in sys.argv
    screens=list(A.NSScreen.screens())
    if testing and len(screens)<2:
        print('No secondary display. No window opened.')
        return 3
    screen=screens[1 if testing else 0]
    frame=screen.visibleFrame()
    w,h=min(1000,frame.size.width-64),min(756,frame.size.height-100)
    if w<540 or h<460:return 3
    zh=str(NSLocale.preferredLanguages()[0]).lower().startswith('zh')
    title='折页' if zh else 'Fold'
    app.setActivationPolicy_(A.NSApplicationActivationPolicyRegular)
    menu=A.NSMenu.new()
    for label,items in [(title,[('退出折页' if zh else 'Quit Fold','terminate:','q')]),
          ('编辑' if zh else 'Edit',[(cn if zh else en,sel,key) for cn,en,sel,key in
          [('撤销','Undo','undo:','z'),('剪切','Cut','cut:','x'),('拷贝','Copy','copy:','c'),
           ('粘贴','Paste','paste:','v'),('全选','Select All','selectAll:','a')]])]:
        sub=A.NSMenu.alloc().initWithTitle_(label)
        item=menu.addItemWithTitle_action_keyEquivalent_(label,None,'')
        item.setSubmenu_(sub)
        for text,sel,key in items:sub.addItemWithTitle_action_keyEquivalent_(text,sel,key)
    app.setMainMenu_(menu)
    rect=A.NSMakeRect(frame.origin.x+(frame.size.width-w)/2,frame.origin.y+(frame.size.height-h)/2,w,h)
    style=(A.NSWindowStyleMaskTitled|A.NSWindowStyleMaskClosable|
           A.NSWindowStyleMaskMiniaturizable|A.NSWindowStyleMaskResizable)
    win=A.NSWindow.alloc().initWithContentRect_styleMask_backing_defer_(rect,style,A.NSBackingStoreBuffered,False)
    win.setReleasedWhenClosed_(False)
    win.setRestorable_(False)
    win.setTitle_(title)
    win.setContentMinSize_((540,440))
    config=W.WKWebViewConfiguration.new()
    config.setWebsiteDataStore_(W.WKWebsiteDataStore.nonPersistentDataStore())

    class FoldDelegate(NSObject,protocols=[objc.protocolNamed('WKScriptMessageHandler'),
                                         objc.protocolNamed('NSApplicationDelegate')]):
        def userContentController_didReceiveScriptMessage_(self,controller,msg):
            if not msg.frameInfo().isMainFrame() or str(msg.name())!='fold':return
            # Only the bundled HTML loaded without a base URL may use this bridge.
            url=view.URL()
            if url is not None and str(url.absoluteString())!='about:blank':return
            raw=str(msg.body())
            if len(raw)>360000:return
            try:data=json.loads(raw)
            except (ValueError,RecursionError):return
            if testing and data!={'action':'inspect'}:return
            session.dispatch(data)

        def applicationShouldTerminateAfterLastWindowClosed_(self,app):
            return True

        def applicationWillTerminate_(self,note):
            session.shutdown()

    def update(payload):
        if not session.closed:
            view.evaluateJavaScript_completionHandler_('window.receive('+json.dumps(payload,ensure_ascii=True)+')',None)
    session=Session(lambda event:AppHelper.callAfter(update,event))
    delegate=FoldDelegate.alloc().init()
    app.setDelegate_(delegate)
    config.userContentController().addScriptMessageHandler_name_(delegate,'fold')
    view=W.WKWebView.alloc().initWithFrame_configuration_(win.contentView().bounds(),config)
    view.setAutoresizingMask_(A.NSViewWidthSizable|A.NSViewHeightSizable)
    win.setContentView_(view)
    view.loadHTMLString_baseURL_(document(zh),None)
    if testing:
        f=win.frame()
        primary=screens[0].frame()
        if A.NSIntersectsRect(f,primary) or not (frame.origin.x<=f.origin.x and frame.origin.y<=f.origin.y
                and f.origin.x+f.size.width<=frame.origin.x+frame.size.width
                and f.origin.y+f.size.height<=frame.origin.y+frame.size.height):return 3
        win.orderFrontRegardless()
        AppHelper.callLater(10,win.close)
    else:win.makeKeyAndOrderFront_(None)
    try:app.run()
    finally:session.shutdown()
    return 0


if __name__=='__main__':sys.exit(main())
