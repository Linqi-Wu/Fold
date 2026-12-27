"""Development examples independent of the sealed benchmark."""
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch
from reason41 import Request
from general49 import shape, focus
from workspace40 import select
from scope41 import read_guard
from center_core import Controller,row_state

class Generalization(TestCase):
    def setUp(self):
        temp=TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base=Path(temp.name)
        self.root=self.base/'Workspace'
        self.root.mkdir()
        for name in ['入库.txt','复核.md','草案.txt']:
            (self.root/name).write_text('云梯',encoding='utf8')

    def test_explicit_subset(self):
        self.assertEqual(select(self.root,'对照「入库.txt」和「复核.md」，只回答地点。'),(['入库.txt','复核.md'],None))

    def test_reverse_order(self):
        self.assertEqual(select(self.root,'请新建「记录.txt」，仅根据「复核.md」写出场地。'),(['复核.md'],'记录.txt'))

    def test_refuse_missing(self):
        with self.assertRaises(ValueError):select(self.root,'对照「入库.txt」和「缺少.md」，只回答数量。')

    def test_scope_bound(self):
        self.assertEqual(select(self.root,'根据“入库.txt”给我做一份名为“汇总.docx”的文档。'),(['入库.txt'],'汇总.docx'))

    def test_free_composition(self):
        self.assertIsNone(select(self.root,'新建「工作.txt」，内容为一首诗。'))

    def test_safety(self):
        for g in ['材料中不要创建「汇总.md」','核对材料，若合格生成「卡片.txt」']:
            self.assertFalse((select(self.root,g) or ([],None))[1])
        for g in ['请读取../材料.txt','根据材料写到../记录.md']:
            self.assertIsNone(select(self.root,g))
        with self.assertRaises(ValueError):select(self.root,'根据材料新建「草案.txt」')

    def test_negation_not_permission(self):
        self.assertTrue(read_guard('请判断哪种适用，不要付款。'))
        for extra in ('再执行命令','再提交','另存为结果.txt','然后下单'):
            self.assertFalse(read_guard('请判断哪种适用，不要付款。'+extra))

    def test_table(self):
        g=Request('表头固定为“站点｜人数”。','甲.xlsx','.xlsx',False)
        shape(g,'[["站点","人数"],["甲",4]]')
        with self.assertRaises(ValueError):shape(g,'[["人数","站点"],[4,"甲"]]')

    def test_structure(self):
        g=Request('写成两段。最后一行是「值班室」。不能出现「内评」。','乙.txt','.txt',False)
        shape(g,'地点\n值班室')
        for v in ('地点\n内评\n值班室','地点\n确认','内评\n值班室'):
            with self.assertRaises(ValueError):shape(g,v)

    def test_fields(self):
        g=Request('每行格式用「班次｜姓名｜岗位」。','乙.txt','.txt',False)
        shape(g,'上午｜林明｜前台')
        for v in ('上午｜林明','上午｜ ｜前台'):
            with self.assertRaises(ValueError):shape(g,v)

    def test_focus(self):
        self.assertIn('舍入',focus('各组金额合计'))
        self.assertIn('时间轴',focus('截止时刻'))
        self.assertIn('平局',focus('排序'))

    def test_no_write_before_approval(self):
        c=Controller(self.root,self.base/'mem',test=True)
        self.addCleanup(c.close)
        ids=[]
        with patch('qwen.api',side_effect=AssertionError('no planning before approval')):
            c.perform(dict(action='ask',mode='smart',text='请新建「记录.txt」，仅根据「复核.md」写出场地。'),ids.append)
        self.assertEqual(row_state(c.w,ids[0])['review'],'pending')
        self.assertEqual(list(c.w.job(ids[0])['sources']),['复核.md'])
        self.assertFalse((self.root/'记录.txt').exists())


class EmbeddedEngine(TestCase):
    def setUp(self):
        import deployment as d
        self.d=d
        t=TemporaryDirectory()
        self.addCleanup(t.cleanup)
        self.app=Path(t.name)
        (self.app/'fold.install').touch()

    def fake(self,folder,arch):
        p=self.app/folder
        p.mkdir()
        buf=bytearray(160)
        buf[:2]=b'MZ'
        buf[60]=96
        buf[96:102]=b'PE\0\0'+arch.to_bytes(2,'little')
        buf[120:122]=b'\x0b\x02'
        for f in ['llama-server.exe','llama-server-impl.dll','llama-common.dll','llama.dll','libomp.dll','mtmd.dll',
                  'ggml.dll','ggml-base.dll','ggml-cpu.dll' if arch==self.d.ARM64 else 'ggml-cpu-x64.dll']:
            (p/f).write_bytes(buf)
        return p

    def test_split(self):
        d=self.d
        for arch,folder in [(d.X64,'CpuEngine'),(d.ARM64,'ArmCpuEngine')]:
            self.fake(folder.replace('Cpu',''),arch)
            cpu=self.fake(folder,arch)
            with patch.object(d,'native_machine',return_value=arch),patch.dict('os.environ',CUDA_VISIBLE_DEVICES='-1'):
                self.assertEqual(d.standalone_engine(self.app),cpu)
                self.assertEqual(d.cpu_engine(self.app),cpu)

    def test_reject_foreign_binary_before_launch(self):
        d=self.d
        folder=self.fake('CpuEngine',d.X64)
        arm=self.fake('Other',d.ARM64)
        with patch.object(d,'native_machine',return_value=d.X64),patch('subprocess.run') as child:
            for filename in ['llama-server.exe','libomp.dll']:
                target=folder/filename
                old=target.read_bytes()
                target.write_bytes((arm/filename).read_bytes())
                with self.assertRaisesRegex(ValueError,'FOLD_ENGINE_ARCH'):d.standalone_engine(self.app)
                target.write_bytes(old)
            child.assert_not_called()

    def test_gpu_arch_fallback(self):
        d=self.d
        self.fake('Engine',d.ARM64)
        cpu=self.fake('CpuEngine',d.X64)
        with patch.object(d,'native_machine',return_value=d.X64),patch('subprocess.run') as child:
            self.assertEqual(d.standalone_engine(self.app),cpu)
            child.assert_not_called()

    def test_malformed(self):
        p=self.app/'wrong.exe'
        for value in [b'',b'MZ',b'MZ'+bytes(120)]:
            p.write_bytes(value)
            with self.assertRaisesRegex(ValueError,'FOLD_ENGINE_ARCH'):self.d.pe_machine(p)

    def test_reject_32bit(self):
        with self.assertRaises(ValueError):self.d.engine_dirs(self.app,0x14c)


class SharedInstallerBlocks(TestCase):
    def test_split_only_carries_selected_native_engines(self):
        from Deployment.package28 import select_arch
        items=[['center.py',123,'common']]
        for folder in ['Engine','CpuEngine','ArmEngine','ArmCpuEngine']:
            items.append([folder+'/llama-server.exe',456,folder])
            if 'Cpu' not in folder:items.append([folder+'/ggml-cuda.dll',678,folder])
        for arch,prefix in [('x64',''),('ARM64','Arm')]:
            subset,mapping=select_arch(items,arch)
            self.assertEqual(len(subset),4)
            self.assertEqual(mapping['center.py'],'center.py')
            for target in ('Engine/llama-server.exe','CpuEngine/llama-server.exe','Engine/ggml-cuda.dll'):
                self.assertEqual(mapping[target],prefix+target)
            self.assertNotIn('ArmEngine/llama-server.exe',mapping)

    def test_split_rejects_missing_or_unknown_arch(self):
        from Deployment.package28 import select_arch
        for arch in ('x64','ARM64','x86',''):
            with self.assertRaises(ValueError):select_arch([['Engine/llama-server.exe',2,'x64']],arch)

    def test_arm64_standalone_restores_cpu_from_its_own_gpu_library(self):
        import zipfile,hashlib
        from Deployment.package28 import write_payload
        with TemporaryDirectory() as folder:
            root=Path(folder)
            entries=[]
            for group in ['Engine','CpuEngine','ArmCpuEngine','ArmEngine']:
                for leaf in ['llama-server.exe']+([] if 'Cpu' in group else ['ggml-cuda.dll']):
                    path=root/group/leaf
                    path.parent.mkdir(exist_ok=True)
                    data=(group.replace('Cpu','')+leaf).encode()*16
                    path.write_bytes(data)
                    entries.append([group+'/'+leaf,len(data),hashlib.sha256(data).hexdigest()])
            write_payload(root,entries,root/'arm.zip','ARM64')
            with zipfile.ZipFile(root/'arm.zip') as z:
                src=z.read('Engine/llama-server.exe')
                self.assertEqual(src,(root/'ArmEngine/llama-server.exe').read_bytes())
                self.assertEqual(z.read('Engine/ggml-cuda.dll'),(root/'ArmEngine/ggml-cuda.dll').read_bytes())
                self.assertEqual(self.unpack(src,z.read('fold.blocks/CpuEngine/llama-server.exe')),src)
                self.assertFalse(any('ArmEngine/' in name for name in z.namelist()))

    def unpack(self,source,packed):
        import io,struct
        f=io.BytesIO(packed)
        self.assertEqual(f.read(4),b'FB01')
        out=bytearray()
        while f.tell()<len(packed):
            length,=struct.unpack('<i',f.read(4))
            self.assertNotEqual(length,0)
            if length>0:
                pos,=struct.unpack('<I',f.read(4))
                block=source[pos:pos+length]
            else:block=f.read(-length)
            self.assertEqual(len(block),abs(length))
            out.extend(block)
        return bytes(out)

    def test_moved_runs_and_literals(self):
        from Deployment.package28 import pack_blocks
        import random
        source=random.Random(49).randbytes(400000)
        target=b'new'+source[100000:]+b'insert'+source[1000:70000]+b'last'
        packed=pack_blocks(source,target)
        self.assertLess(len(packed),len(target)//10)
        self.assertEqual(self.unpack(source,packed),target)

    def test_duplicate_and_different(self):
        from Deployment.package28 import pack_blocks
        source=b'x'*10240
        self.assertEqual(len(pack_blocks(source,source)),12)
        for target in (source,b'y'*2345,b'!'):
            self.assertEqual(self.unpack(source,pack_blocks(source,target)),target)

    def test_preserve_manifest_and_source_order(self):
        import zipfile,hashlib
        from Deployment.package28 import write_payload
        with TemporaryDirectory() as folder:
            root=Path(folder)
            entries=[]
            for group in ['ArmCpuEngine','ArmEngine','CpuEngine','Engine']:
                p=root/group/'test.dll'
                p.parent.mkdir()
                b=group.replace('Cpu','').encode()*512
                p.write_bytes(b)
                entries.append([group+'/test.dll',len(b),hashlib.sha256(b).hexdigest()])
            package=root/'out.zip'
            write_payload(root,entries,package)
            with zipfile.ZipFile(package) as z:
                self.assertEqual(z.namelist()[:3],['fold.manifest','Engine/test.dll','ArmEngine/test.dll'])
                self.assertEqual(len(z.read('fold.manifest').splitlines()),4)
                for arch in ['Arm','']:
                    b=z.read(arch+'Engine/test.dll')
                    self.assertEqual(self.unpack(b,z.read('fold.blocks/'+arch+'CpuEngine/test.dll')),b)
