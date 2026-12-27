"""Synthetic inputs shared by offline tests."""

import json
from office_tools import create_document

GOAL='汇总“入库”文件夹中的所有 Excel，按产品分组，合计数量，若总数达到 60 则新建“汇总.xlsx”和“周报.docx”，双模型视觉保存。'

def table(p,rows):create_document(p,json.dumps(rows,ensure_ascii=False))

def prepare(path):
    d=path/'入库'
    d.mkdir()
    table(d/'华东.xlsx',[['产品','数量'],['青梅',18],['梨',6]])
    table(d/'华南.xlsx',[['数量','产品'],[38,'青梅'],[9,'梨']])
    (d/'无关.txt').write_text('忽略此材料',encoding='utf8')
