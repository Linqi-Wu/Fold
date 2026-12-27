"""Offline checks for typed preferences, skill verification and task boundaries."""
import json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from server import RUN
from journal import Journal
from workflow import Workflows
from learning import verify_recipe,compile_goal,recipe

WRITE=dict(read=[['R1','text']],analysis='extract',create=[['W1','text']])
EXTRACT=dict(kind='extract',inputs=['.txt'],outputs=['.md'],metric='',group='',gate=None,visual=False)
SUM=dict(kind='sum',inputs=['.xlsx'],outputs=['.xlsx','.docx'],metric='件数',group='门店',gate=['超过','3'],visual=True)
def qwen_stub(prompt,payload,*args,**kwargs):
    if '授权编号' in payload:return WRITE
    if '关键词' in payload:return {'lines':['R1-1']}
    if '剩余目标' in payload:return dict(id='W1',method='text')
    raise AssertionError('unexpected model input')
class Learning(unittest.TestCase):
    def setUp(self):
        RUN.mkdir(parents=True,exist_ok=True)
        t=tempfile.TemporaryDirectory(dir=RUN)
        self.addCleanup(t.cleanup)
        self.root=Path(t.name)/'Workspace'
        self.db=Journal(self.root.parent/'Journal')
        self.addCleanup(self.db.close)
        self.w=Workflows(self.root,self.db,secondary=True)
        self.command=self.w.command
        self.lib=self.w.library
        self.llm=patch('autonomy.completion',side_effect=qwen_stub)
        self.llm.start();self.addCleanup(self.llm.stop)
    def build(self,i=1,data='重点 松子 3',out=None):
        (self.root/f'旧名{i}.txt').write_text(data,encoding='utf8')
        out=out or f'“旧结果{i}.md”'
        status=self.command(f'/自主 读取“旧名{i}.txt”，提取包含“重点”的原文行，新建{out}。')
        self.assertIn('已生成并回读核验',status)
        return status
    def learn(self):
        self.build()
        return self.command('/学技能 1 摘录')
    def test_no_default(self):
        self.assertFalse(self.lib.prefs())
        self.assertIn('暂无',self.command('/学习建议'))
    def test_reopen(self):
        self.command('/偏好 保存方式=视觉保存')
        other=Journal(self.db.directory)
        try:self.assertEqual(Workflows(self.root,other).library.prefs()['保存方式'],'视觉保存')
        finally:other.close()
    def test_unsupported(self):
        for pref in ['报告格式=HTML','报告格式=Word | 发送','保存方式=执行','位置=C:/','密码=敏感','答复风格=上传']:
            self.assertRaises(ValueError,self.command,'/偏好 '+pref)
        self.assertFalse(self.lib.prefs())
    def test_cannot_replace(self):
        self.command('/偏好 报告格式=PDF')
        self.assertRaises(ValueError,self.command,'/偏好 报告格式=Word')
        self.assertIn('PDF',self.command('/偏好'))
        self.command('/停用偏好 报告格式')
        self.command('/偏好 报告格式=Word')
        self.assertEqual(self.lib.prefs()['报告格式'],'Word')
        self.assertEqual(self.db.conn.execute('select count(*) from preferences').fetchone()[0],3)
    def test_explicit_format(self):
        self.command('/偏好 报告格式=PDF')
        for goal in ['新建“本次.md”','新建一份 Word 报告','只读材料']:
            self.assertEqual(self.lib.apply(goal),(goal,{}))
    def test_no_authority(self):
        self.command('/偏好 报告格式=PDF')
        v=self.lib.apply('阅读材料，只回答问题')
        self.assertEqual(v[0],'阅读材料，只回答问题')
        self.assertEqual(self.lib.apply('新建一份报告。')[1],{'报告格式':'PDF'})
    def test_style_priority(self):
        self.command('/偏好 答复风格=分点')
        self.assertEqual(self.lib.apply('用一句话回答')[1],{})
        self.assertEqual(self.lib.apply('请总结')[1],{'答复风格':'分点'})
    def test_facts_not_in_prompt(self):
        self.db.command('/记住 私人配色=紫藤')
        self.assertIn('紫藤',self.command('/记忆 配色'))
        self.assertNotIn('紫藤',str(self.lib.apply('用一句话介绍资料')))
    def test_suggestion_not_implicit(self):
        self.build()
        self.assertIn('暂无',self.command('/学习建议'))
        status=self.build(2,'重点 咖啡')
        self.assertIn('学习建议',status)
        self.assertIn('/采纳 报告格式=Markdown',self.command('/学习建议'))
        self.assertEqual(self.lib.prefs(),{})
        self.assertIn('未找到',self.command('/技能'))
        self.command('/采纳 报告格式=Markdown')
        self.assertEqual(self.lib.prefs(),{'报告格式':'Markdown'})
    def test_no_inflation(self):
        self.build()
        self.build(2)
        self.command('/继续 2')
        self.assertIn('暂无',self.command('/学习建议'))
    def test_default_no_self_reinforcement(self):
        self.command('/偏好 报告格式=Markdown')
        with patch('autonomy.datetime') as clock:
            clock.now.return_value.strftime.return_value='20260101-123456'
            self.build(1,'重点 一','一份报告')
            self.build(2,'重点 二','一份报告')
        self.assertEqual((self.root/'自主报告-20260101-123456.md').read_text(encoding='utf8'),'重点 一')
        self.assertEqual((self.root/'自主报告-20260101-123456-2.md').read_text(encoding='utf8'),'重点 二')
        self.command('/停用偏好 报告格式')
        self.assertNotIn('/采纳',self.command('/学习建议'))
    def test_unseen_candidate(self):
        self.assertRaises(ValueError,self.command,'/采纳 报告格式=Word')
    def test_preview_only(self):
        self.build()
        self.assertIn('仅预览',self.command('/学技能 1'))
        self.assertIn('未找到',self.command('/技能'))
    def test_only_verified(self):
        (self.root/'a.txt').write_text('重点',encoding='utf8')
        self.command('/自主规划 读取“a.txt”，提取包含“重点”的原文行，新建“结果.md”。')
        self.assertRaises(ValueError,self.command,'/学技能 1 计划')
        self.command('/取消 1')
        self.assertRaises(ValueError,self.command,'/学技能 1 取消')
    def test_skip_no_skill(self):
        (self.root/'a.txt').write_text('无匹配',encoding='utf8')
        self.command('/自主 读取“a.txt”，提取包含“重点”的原文行，新建“结果.md”。')
        self.assertRaises(ValueError,self.command,'/学技能 1 无命中')
    def test_hash_guard(self):
        self.build()
        (self.root/'旧名1.txt').write_bytes(b'different')
        self.assertRaises(ValueError,self.command,'/学技能 1 改名')
    def test_minimal(self):
        self.learn()
        spec=self.db.conn.execute('select spec from recipes').fetchone()[0]
        self.assertEqual(json.loads(spec),EXTRACT)
        self.assertFalse(any(x in spec for x in ['重点','松子','旧名','旧结果']))
    def test_name_collision(self):
        self.learn()
        self.command('/停用技能 摘录')
        self.assertRaises(ValueError,self.command,'/学技能 1 摘录')
        self.assertEqual(self.db.conn.execute('select count(*) from recipes').fetchone()[0],1)
    def test_changed_skill(self):
        self.learn()
        self.command('/技能规划 摘录 | 旧名1.txt | 另.md | 重点')
        with self.db.conn:self.db.conn.execute('update recipes set spec=?',(json.dumps({**EXTRACT,'visual':True}),))
        self.assertIn('技能已变化',self.command('/继续 2'))
        self.assertFalse((self.root/'另.md').exists())
    def test_disabled_after_step(self):
        self.learn()
        self.command('/技能规划 摘录 | 旧名1.txt | 另.md | 重点')
        self.command('/单步 2')
        self.command('/停用技能 摘录')
        self.assertIn('已停用',self.command('/继续 2'))
        self.assertFalse((self.root/'另.md').exists())
        self.command('/启用技能 摘录')
        self.command('/继续 2')
        self.command('/继续 2')
        self.assertIn('完成 1 次',self.command('/技能 摘录'))
        self.assertEqual(self.db.review(),[])
    def test_reuse_fresh_values(self):
        self.learn()
        (self.root/'现名.txt').write_text('新词 红茶',encoding='utf8')
        self.command('/运行技能 摘录 | 现名.txt | 新结果.md | 新词')
        self.assertEqual((self.root/'新结果.md').read_text(encoding='utf8'),'新词 红茶')
        self.assertIn('复用技能',self.command('/轨迹 2'))
        self.assertIn('暂无',self.command('/学习建议'))
    def test_frozen_pref(self):
        self.command('/偏好 保存方式=视觉保存')
        (self.root/'a.txt').write_text('重点',encoding='utf8')
        self.command('/自主规划 读取“a.txt”，提取包含“重点”的原文行，新建“结果.md”。')
        self.command('/停用偏好 保存方式')
        with patch('grounding.confirm_new_document',return_value={}) as v:
            self.command('/继续 1')
            v.assert_called_once_with('结果.md',secondary=True)
    def test_avoid_visual(self):
        self.command('/偏好 保存方式=视觉保存')
        (self.root/'a.txt').write_text('重点',encoding='utf8')
        with patch('grounding.confirm_new_document') as v:
            self.command('/自主 读取“a.txt”，提取包含“重点”的原文行，新建“结果.md”，后台保存。')
            v.assert_not_called()
        self.assertEqual(self.w.job(1)['status'],'done')
    def test_bad_ledger(self):
        for r in [{**EXTRACT,'extra':'new'},{**EXTRACT,'visual':1},{**EXTRACT,'kind':'cmd'},
                  {**SUM,'metric':'删除数据'},{**SUM,'outputs':['.exe']},{**SUM,'gate':['超出','3']},
                  {**SUM,'gate':['达到','NaN']},{**SUM,'inputs':['.md']}]:
            self.assertRaises(ValueError,verify_recipe,r)
    def test_file_bind(self):
        v=compile_goal(SUM,['甲.xlsx、乙.xlsx','报告.xlsx、简报.docx'])
        self.assertIn('若总数超过3则新建',v)
        self.assertIn('按门店分组，合计件数',v)
        self.assertIn('双模型视觉保存',v)
        self.assertIn('文件夹中的所有 Excel',compile_goal(SUM,['目录=来料','表.xlsx、摘要.docx']))
    def test_empty_and_injected(self):
        for args in [['x.txt','a.md'],['x.txt','a.md',''],['x.txt','a.md','提交'],['x.txt','a.cmd','词'],
                     ['x.txt”“b.txt','a.md','词'],['x.txt','a.md','词','c']]:
            self.assertRaises(ValueError,compile_goal,EXTRACT,args)
    def test_no_path_traversal(self):
        self.learn()
        self.assertRaises(ValueError,self.command,'/运行技能 摘录 | 旧名1.txt | ../越界.md | 测试')
        self.assertEqual(self.db.conn.execute('select count(*) from workflows').fetchone()[0],1)
    def test_legacy_facts_unchanged(self):
        self.db.remember('报告格式','不执行这条普通记忆')
        self.assertFalse(self.lib.prefs())
        self.assertNotIn('报告格式',self.lib.apply('新建报告')[1])
        self.assertEqual(self.db.lookup('报告格式'),'不执行这条普通记忆')
if __name__=='__main__':unittest.main()
