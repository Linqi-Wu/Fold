"""Reproducible synthetic long conversations. No access to personal chats or model files."""
from random import Random

NAMES=['海棠','晨光','紫藤','秋叶','舟山','星河','望海','松林','飞燕','潮汐']
TOPICS=['纸张厚度','验收人数','出发站台','账单编号','取件时间','签收人','发货城市','仓位','格式','清单序号']
def seed(archive,number=4802):
    rng=Random(number)
    cases=[]
    for i in range(50):
        idx=i%10
        name=NAMES[idx]
        kind=['lookup','revision','english','note','one-off'][i//10]
        expected=f'{rng.randrange(10000,99999)}'
        stale=f'{rng.randrange(10000,99999)}'
        foreign=f'OTHER-{i:03d}-773'
        topic=TOPICS[idx]
        sid=archive.append('','这次讨论团队交付与活动安排。','我们可以先核对日期和分工。')
        alternate=archive.append('',name+'的演示批号为 '+foreign,'已记录。')
        evidence=None
        for k in range(24):
            text=f'{NAMES[(k+1+idx)%10]}的{TOPICS[(k+3+idx)%10]}是 {rng.randrange(10000,99999)}。'
            if k==2:
                if kind=='lookup':
                    text=f'{name}团队交付的样品编号为 {expected}。'
                    ask=f'之前说过的{name}的样品编号是多少？只答五位数字。'
                elif kind=='revision':
                    text=f'{name}的验收批号暂定为 {stale}。'
                    ask=f'{name}的验收批号最终是多少？只回答最新的五位数字。'
                elif kind=='english':
                    text=f'We agreed the {name} dispatch reference is {expected}.'
                    ask=f'What is the {name} dispatch reference? Reply with the five digits only.'
                elif kind=='note':
                    text=f'{name}的仓库区域原编号为 {stale}。'
                    ask=f'我确认过的{name}仓库区域新编号是多少？只回复五位数字。'
                else:
                    ask=f'本次引用的{name}活动的确认号是什么？只回答五位数字。'
                    archive.append(alternate,f'{name}活动的确认号是 {expected}。','好的。')
            if k==12 and kind=='revision':text=f'更正，{name}的验收批号最终改为 {expected}。'
            archive.append(sid,text,'收到。')
            if k==2 and kind=='note':
                seq=archive.db.execute('SELECT max(seq) FROM turns WHERE chat=?',(sid,)).fetchone()[0]
                archive.memory.command(sid,'save48',dict(seq=seq,scope='chat',label=name+'仓库区域新编号',value=expected))
        if kind=='one-off':
            evidence=archive.db.execute('SELECT max(seq) FROM turns WHERE chat=?',(alternate,)).fetchone()[0]
        cases.append(dict(kind=kind,sid=sid,expected=expected,stale=stale,foreign=foreign,ask=ask,once=evidence))
    return cases
