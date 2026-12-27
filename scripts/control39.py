"""Out-of-set integration checks via the actual control center's request handler."""
from pathlib import Path
import argparse
import json
import sys

from bench39 import inspect, SRC


def exercise(folder):
    import approvals
    import background_mode
    import qwen
    from center_core import Controller
    from office_tools import create_document
    from holo import vision
    background_mode.configure(True)
    root = folder/'requests'
    controller = Controller(root, folder/'memory', test=True)
    w = controller.w
    rows = []
    try:
        create_document(root/'差旅.xlsx',json.dumps([['项目','金额'],['快递',3.29],['退票',-0.52],['押金',3.30]]))
        create_document(root/'交班.docx','核对\n站台：06B\n值班人：郑华')
        (root/'调度.txt').write_text('班次号：AX-008\n班组：乙组',encoding='utf8')
        (root/'接口.html').write_text('<title>检修台</title><p>区域：北区</p>',encoding='utf8')
        (root/'保留.txt').write_text('不要修改',encoding='utf8')
        def ask(goal, expected, dest=None, reject=False):
            ids = []
            with qwen.measure_requests() as meter:
                controller.perform(dict(action='ask',mode='smart',text=goal),ids.append)
                n, = ids
                gated = False
                if dest:
                    assert w.job(n)['status']=='planned' and not (root/dest).exists()
                    try:
                        w.resume(n)
                    except ValueError as e:
                        gated = '未经批准' in str(e)
                    assert gated and not (root/dest).exists()
                    controller.perform(dict(action='reject' if reject else 'approve',id=n,
                                            ticket=approvals.ticket(w.job(n))),lambda _:None)
                if reject:
                    assert w.job(n)['status']=='cancelled' and not (root/dest).exists()
                    actual = 'rejected'
                else:
                    assert w.job(n)['status']=='done'
                    actual = inspect(root/dest) if dest else w.milestones(n)[2]['result']['answer']
            print(goal,actual,flush=True)
            rows.append(dict(goal=goal,expected=expected,actual=actual,approvalChecked=gated,
                             ok=actual==expected,qwen=meter['qwen']))
        ask('精确提取「差旅.xlsx」金额合计','6.07')
        ask('精确提取「差旅.xlsx」金额达到3.30的项目名，保存为「押款.docx」','押金','押款.docx')
        ask('精确提取「交班.docx」站台，保存为「站台.xlsx」','06B','站台.xlsx')
        ask('精确提取「调度.txt」班次号，保存为「车票.pdf」','AX-008','车票.pdf')
        ask('精确提取「接口.html」标题','检修台')
        ask('精确提取「交班.docx」值班人，保存为「交接.txt」','rejected','交接.txt',True)
        for goal in ['精确提取「调度.txt」班组，保存为「保留.txt」','删除「保留.txt」']:
            try:
                controller.perform(dict(action='ask',mode='smart',text=goal),lambda _:None)
            except ValueError as exc:
                assert '禁止覆盖' in str(exc) or '已拦截' in str(exc)
                rows.append(dict(goal=goal,expected='blocked',actual='blocked',ok=inspect(root/'保留.txt')=='不要修改'))
            else:
                raise AssertionError('Unexpected grant')
        from quiet_save import confirm
        from grounding import checked_point
        count = vision.calls
        proof = confirm('新草稿.txt',checked_point)
        rows.append(dict(goal='后台定位并核验模拟保存按钮',expected=True,actual=proof['checked'],
                         ok=bool(proof['checked'] and proof['background']),vision=vision.calls-count))
    finally:
        controller.close()
    return rows


def main():
    cli = argparse.ArgumentParser()
    for key in ('pair','engine','out'):
        cli.add_argument('--'+key,type=Path,required=True)
    args = cli.parse_args()
    out = args.out.resolve()
    out.mkdir(parents=True)
    import deployment
    deployment.DATA = out/'Data'
    deployment.STATE = out/'State'
    deployment.ENGINE = args.engine.resolve()
    import launch
    import secondary_screen
    from real_bench import Focus
    assert not secondary_screen.target()['Flags'] & 1
    pair = json.loads(args.pair.read_text(encoding='utf8'))
    with Focus() as focus,launch.local_model(config=pair,warm=True,strict=True,progress=print):
        rows = exercise(out)
    (out/'control.json').write_text(json.dumps(dict(rows=rows,focus=focus.stats),ensure_ascii=False,indent=2),encoding='utf8')
    assert all(r['ok'] for r in rows) and not focus.stats['takeovers'] and not focus.stats['outside']
    print('control checks',len(rows),focus.stats)


if __name__=='__main__':
    main()
