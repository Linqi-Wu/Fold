"""Same-image, same-prompt comparison on generated static pages. No mouse actions."""
import json,io,time,random
from PIL import Image
from playwright.sync_api import sync_playwright
import qwen
from holo import vision
from grounding import parse,prompt,inside

LABELS=[
    ['入库登记','出库登记','批次详情','库存查询','上月报表','本月报表'],
    ['客户信息','资料预览','版本记录','历史草稿','最近打开','收藏列表'],
    ['Calendar','Receipts','Contacts','Dashboard','Archives','Reviews'],
    ['汇总表','交接班','值班表','订单明细','运单信息','预约记录'],
    ['园艺笔记','种植计划','花圃照片','植物档案','养护指南','观察记录']]
def fixture(i):
    group,index=divmod(i,6)
    labels=LABELS[group].copy()
    target=labels[index]
    random.Random(81273+i).shuffle(labels)
    width,height=[(1050,600),(1280,720),(1000,690),(1180,660),(960,540)][group]
    cols=[3,2,3,2,3][group]
    dark=group in (1,3)
    bg,fg,card=('#122734','#f8ffff','#255167') if dark else ('#eef3f7','#153259','#ffffff')
    font=[24,22,23,21,20][group]
    css=f'''body{{font-family:"Microsoft YaHei","Segoe UI",sans-serif;background:{bg};color:{fg};margin:0}}
    main{{padding:{30+index*4}px 55px}}h1{{font-size:30px}}nav{{display:grid;grid-template-columns:repeat({cols},1fr);gap:{16+index}px}}
    a{{border-radius:8px;border:1px solid #509892;text-align:center;color:{fg};background:{card};padding:{24+index*2}px 0;font-size:{font}px;text-decoration:none}}
    p{{font-size:18px}}'''
    title=['物流中心','工作文档','Office tools','服务台','植物园'][group]
    markup=f'<!doctype html><style>{css}</style><main><p>Workspace / {group+1}</p><h1>{title}</h1><nav>'
    markup+=''.join(f'<a href="#t{j}">{label}</a>' for j,label in enumerate(labels))
    return width,height,markup+'</nav></main>',target

def trial(fn,im,target,box):
    start=time.monotonic()
    raw=fn(im,prompt(target))
    result=dict(seconds=round(time.monotonic()-start,3),hit=False)
    try:
        x,y=parse(raw)
        pt=(min(im.width-1,round(x*im.width/1000)),min(im.height-1,round(y*im.height/1000)))
        result.update(point=pt,hit=inside(pt,box))
    except ValueError:result['invalid']=True
    return result

def paired(base):
    vision.start()
    measurements=[]
    with sync_playwright() as pw:
        b=pw.chromium.launch(channel='msedge',headless=True,chromium_sandbox=True,
                 args=['--disable-background-networking','--disable-extensions','--no-first-run'])
        try:
            ctx=b.new_context(offline=True,java_script_enabled=False,service_workers='block',accept_downloads=False)
            page=ctx.new_page()
            with (base/'points.jsonl').open('x',encoding='utf8') as f:
                for i in range(30):
                    w,h,html,target=fixture(i)
                    page.set_viewport_size(dict(width=w,height=h))
                    page.set_content(html)
                    rect=page.get_by_role('link',name=target,exact=True).bounding_box()
                    box=[rect['x'],rect['y'],rect['x']+rect['width'],rect['y']+rect['height']]
                    if box[2]>w or box[3]>h:raise ValueError('目标超出画面')
                    image=page.screenshot(scale='css')
                    im=Image.open(io.BytesIO(image)).convert('RGB')
                    if i%6==0:(base/f'sample-{i+1}.png').write_bytes(image)
                    r=dict(id=i+1,target=target,box=box,size=[w,h])
                    order=['holo','qwen'] if i%2==0 else ['qwen','holo']
                    for name in order:
                        r[name]=trial(qwen.vision_point if name=='qwen' else lambda im,t:vision.ask(im,t,64),im,target,box)
                    print('视觉',i+1,target,'Holo',r['holo']['hit'],'Qwen',r['qwen']['hit'],flush=True)
                    f.write(json.dumps(r,ensure_ascii=False)+'\n')
                    f.flush()
                    measurements.append(r)
        finally:b.close()
    return measurements
