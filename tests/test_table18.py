"""Offline Smart handoff. Exercise the real dialogue, ledger and plan with a model stub."""
import json
from pathlib import Path
import shutil
import subprocess
import unittest
from unittest.mock import patch

import test_stage24 as src
from dialogue26 import Dialogue


def model(system, request, limit, structured):
    if '本轮用户原话' in request:
        return {}
    return src.fake(system, request, limit, structured)


class SmartHandoff(src.Base):
    def setUp(self):
        super().setUp()
        self.m=Dialogue(self.root,self.db,True,set(),clock=lambda:self.time,model=model)
        self.book=self.enterContext(patch('mission24.workbook',return_value=src.GRID))

    def start(self,goal='帮我汇总一下销售数据',cmd='start',**flags):
        self.act(cmd,goal=goal,**flags)
        self.assertEqual(self.m.data['field'],'source')
        self.assertFalse(self.m.brief['facts']['source'])

    def columns(self,text='按门店汇总金额'):
        self.act('pick26',index=0)
        self.assertEqual(self.m.data['field'],'columns')
        self.act('reply26',text=text)

    def test_only_review_before_authorization(self):
        with patch('mission24.read_bytes',side_effect=AssertionError):
            self.start(smartTable=True)
            self.columns()
            self.assertEqual(self.m.state,'review')
            self.assertTrue(self.m.view()['defaultRead26'])
            self.assertEqual(self.m.data['steps'],['sheet','table','answer'])
            self.assertEqual(self.m.p['slots'][0]['options'],['明细.xlsx'])
            self.assertFalse(self.m.bound or self.m.inputs or self.m.data['files'])
            self.deny('write')
        self.book.assert_not_called()
        self.act('authorize',sources=[0],dest='')
        self.assertEqual(self.m.state,'done')
        self.assertEqual(self.m.data['table']['total'],'100')
        self.assertEqual(list(self.root.iterdir()),[self.file])

    def test_one_reply_with_source_and_columns_and_cancel(self):
        self.start(smartTable=True)
        self.act('reply26',text='用“明细.xlsx”，按门店汇总预算')
        self.assertEqual(self.m.state,'review')
        self.assertEqual(self.m.p['measure'],'预算')
        self.act('clear')
        self.assertEqual(self.m.state,'idle')
        self.book.assert_not_called()

    def test_explicit_read_and_ordinal(self):
        self.start(smartTable=True)
        self.act('reply26',text='第一个')
        self.act('reply26',text='按门店汇总金额，只回答')
        self.assertEqual(self.m.state,'review')
        self.assertFalse(self.m.data.get('defaultRead26'))
        self.assertEqual(self.m.p['out'],'read')
        self.book.assert_not_called()

    def test_explicit_column_choice_only(self):
        self.m.book.save('示例分组',src.spec())
        self.start(smartTable=True)
        self.act('pick26',index=0)
        self.assertEqual(self.m.data['field'],'columns')
        self.act('pick26',index=0)
        self.assertEqual(self.m.state,'review')
        self.assertEqual(self.m.p['out'],'read')
        self.assertFalse(self.m.p['gate'] or self.m.data['files'])
        self.book.assert_not_called()

    def test_conflicting_sources_stay_unresolved(self):
        (self.root/'备用').mkdir()
        (self.root/'备用'/'明细.xlsx').write_bytes(b'other')
        self.start(smartTable=True)
        self.act('reply26',text='用“明细.xlsx”，按门店汇总金额')
        self.assertEqual(self.m.data['field'],'source')
        self.deny('build26')
        self.book.assert_not_called()

    def test_user_control(self):
        for options in ({},{'smartTable':1},{'cmd':'discuss26','smartTable':True},
                        {'smartTable':True,'goal':'请先问我再汇总数据'},
                        {'smartTable':True,'goal':'帮我整理一下今天的数据'}):
            with self.subTest(options=options):
                self.start(**options)
                self.columns()
                self.assertEqual(self.m.data['field'],'output')
                self.act('clear')
        self.book.assert_not_called()

    def test_output_and_qualifiers(self):
        for tail in ('，生成 Excel','，生成报告并归档','，合计超过 100 元才生成报告，否则只回答',
                     '或预算','，先问我','，只回答并说明原因'):
            with self.subTest(tail=tail):
                self.start(smartTable=True)
                self.columns('按门店汇总金额'+tail)
                self.assertEqual(self.m.state,'clarify')
                self.assertFalse(self.m.data.get('defaultRead26'))
                self.act('clear')
        self.book.assert_not_called()

    def test_change_invalidates_ticket(self):
        self.start(smartTable=True)
        self.columns()
        old=self.m.data['ticket']
        self.act('amend26',text='改为仅生成 Excel')
        self.assertEqual(self.m.state,'clarify')
        self.assertEqual(self.m.brief['facts']['out'],'sheet')
        self.assertRaises(ValueError,self.m.act,dict(cmd='authorize',ticket=old,sources=[0],dest=''))
        self.book.assert_not_called()

    def test_partial_columns_and_header_mismatch(self):
        self.start(smartTable=True)
        self.columns('按地区分组')
        self.assertEqual(self.m.data['field'],'columns')
        self.assertEqual(self.m.brief['facts']['group'],'地区')
        self.act('clear')
        self.start(smartTable=True)
        self.columns('按地区汇总金额')
        self.act('authorize',sources=[0],dest='')
        self.assertEqual(self.m.state,'columns')
        self.assertEqual(self.m.data['proposed'],['地区','金额'])

    @unittest.skipUnless(shutil.which('node'),'Node is needed to check the desktop message')
    def test_smart_desktop_message(self):
        # Evaluate the shipped JS without a window or native bridge.
        js=Path(__file__).resolve().parents[1]/'src/fold/mission24.js'
        script="""
          const document={addEventListener(){}},ui31=x=>x,bind31=f=>f();
          let busy=false,page='chat',phase='',mode='smart',preview=false;
          const $=id=>id==='#mode'?{value:mode}:{checked:preview};
          const nav=()=>{},draw=()=>{},ready=()=>true,recordingState=()=>false;
          const post=(action,m)=>console.log(JSON.stringify(m));
        """+js.read_text(encoding='utf8')+"""
          const goal='帮我汇总一下销售数据';
          if (!missionIntent(goal)) throw Error('unreachable');
          missionStart(goal);
          busy=false;page='chat';preview=true;missionStart(goal);
          busy=false;page='chat';preview=false;mode='mission';missionStart(goal);
          busy=false;page='chat';mode='smart';missionStart('边聊边定，'+goal);
        """
        output=subprocess.run(['node','-'],input=script,encoding='utf8',capture_output=True,check=True,timeout=10)
        start,*others=map(json.loads,output.stdout.splitlines())
        self.assertEqual([m['cmd'] for m in others],['start','start','discuss26'])
        self.assertFalse(any('smartTable' in m for m in others))
        self.m.act(start)
        self.columns()
        self.assertEqual(self.m.state,'review')
        self.book.assert_not_called()
