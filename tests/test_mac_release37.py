"""No keychain, network, upload or OS signing commands in this suite."""
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch
import zipfile

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import mac_release as r
sys.path.pop(0)

TEAM='ABCDEF1234'
FP='8'*40
PROFILE='fold-test'
UID='11335577-0000-1111-2222-123456789abc'
AUTH='Developer ID Application: Test Org ('+TEAM+')'
TEXT='Authority='+AUTH+'\nTeamIdentifier='+TEAM+'\nTimestamp=Test\nflags=0x10000(runtime)\n'


class AppleDouble:
    def __init__(self):
        self.calls=[]
        self.verdict='Accepted'
        self.fail=None
        self.info=TEXT

    def __call__(self,*args,**kw):
        args=tuple(map(str,args))
        self.calls.append(args)
        if self.fail and args[:len(self.fail)]==self.fail:raise RuntimeError('Mock refusal')
        if args[:2]==('codesign','--display'):return self.info
        if args[:3]==('xcrun','notarytool','submit'):return json.dumps(dict(id=UID))
        if args[:3]==('xcrun','notarytool','wait'):return json.dumps(dict(id=UID,status=self.verdict))
        if args[:3]==('xcrun','stapler','staple'):
            with Path(args[-1]).open('ab') as f:f.write(b'test-ticket')
        if args[:2]==('hdiutil','attach'):(Path(args[-2])/r.APP).mkdir()
        return ''


class Release(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.work=Path(temp.name)
        self.run_tool=AppleDouble()
        self.disk=self.work/'pending.dmg'
        self.disk.write_bytes(b'mock image for offline tests')
        r.write_record(self.work/'signed.json',dict(sha256=r.digest(self.disk),team=TEAM,version=r.VERSION))

    def submit(self,resume=False):
        return r.notarize(self.run_tool,self.work,TEAM,PROFILE,resume)

    def test_select_application_only(self):
        valid='  1) '+FP+' "'+AUTH+'"'
        self.assertEqual(r.identities(valid,TEAM,''),FP)
        for bad in ('',valid.replace('Application','Installer'),valid.replace(TEAM,'1111111111'),
                    valid.replace('Developer ID Application','Apple Development'),valid+'\n'+valid):
            with self.assertRaises(ValueError):r.identities(bad,TEAM,'')

    def test_missing_runtime_or_timestamp(self):
        for marker in ['Timestamp=','runtime','Developer ID Application:',TEAM]:
            self.run_tool.info=TEXT.replace(marker,'missing')
            with self.assertRaises(ValueError):r.verify_signed(self.run_tool,self.disk,TEAM)

    def test_inside_out(self):
        r.sign_app(self.run_tool,'Fold.app',['extension.so','libpython.dylib','llama-server'],TEAM,FP)
        commands=[row for row in self.run_tool.calls if '--sign' in row]
        self.assertEqual([c[-1] for c in commands],['extension.so','libpython.dylib','llama-server','Fold.app'])
        for c in commands:
            self.assertTrue({'--timestamp','runtime','--sign',FP}<=set(c))
            self.assertNotIn('--deep',c)
            self.assertNotIn('--entitlements',c)

    def test_no_upload_on_signature_error(self):
        self.run_tool.fail=('codesign','--verify')
        with self.assertRaises(RuntimeError):self.submit()
        self.assertFalse(any('notarytool' in c for c in self.run_tool.calls))

    def test_image_mutation(self):
        self.disk.write_bytes(b'changed')
        with self.assertRaises(ValueError):self.submit()
        self.assertFalse(self.run_tool.calls)

    def test_rejection(self):
        self.run_tool.verdict='Invalid'
        with self.assertRaises(ValueError):self.submit()
        self.assertFalse((self.work/'release').exists())
        self.assertFalse(any('stapler' in c for c in self.run_tool.calls))

    def test_pending_resumes_once(self):
        self.run_tool.verdict='In Progress'
        with self.assertRaises(ValueError):self.submit()
        with self.assertRaises(ValueError):self.submit()
        self.run_tool.verdict='Accepted'
        self.assertEqual(self.submit(True),UID)
        self.assertEqual(sum('submit' in c for c in self.run_tool.calls),1)

    def test_sha_after_stapling(self):
        uid=self.submit()
        r.finalize(self.run_tool,self.work,TEAM,uid)
        disk=self.work/'release'/r.DISK
        self.assertNotEqual(r.digest(self.disk),r.digest(disk))
        self.assertEqual(r.digest(disk),disk.with_suffix('.sha256').read_text().split()[0])
        self.assertEqual(sum(c[0]=='spctl' for c in self.run_tool.calls),2)
        self.assertTrue(any('-nobrowse' in c and '-noautoopen' in c and '-readonly' in c for c in self.run_tool.calls))

    def test_bad_ticket(self):
        self.run_tool.fail=('xcrun','stapler','validate')
        uid=self.submit()
        with self.assertRaises(RuntimeError):r.finalize(self.run_tool,self.work,TEAM,uid)
        self.assertFalse((self.work/'release').exists())

    def test_gatekeeper_denial(self):
        self.run_tool.fail=('spctl','--assess','--type','execute')
        uid=self.submit()
        with self.assertRaises(RuntimeError):r.finalize(self.run_tool,self.work,TEAM,uid)
        self.assertFalse((self.work/'release').exists())
        self.assertEqual(self.run_tool.calls[-1][:2],('hdiutil','detach'))

    def test_no_duplicate_output(self):
        (self.work/'release').mkdir()
        with self.assertRaises(ValueError):r.finalize(self.run_tool,self.work,TEAM,UID)

    def test_reject_non_mac(self):
        with patch.object(sys,'platform','win32'),patch.object(sys,'argv',['release','sign','--team',TEAM]):
            with self.assertRaises(ValueError):r.main()

    def test_prevents_implicit_upload(self):
        with patch.object(sys,'platform','darwin'),patch.object(sys,'argv',['release','submit','--team',TEAM,
             '--work',str(self.work),'--profile',PROFILE]),patch.object(r,'command',self.run_tool):
            with self.assertRaisesRegex(ValueError,'Explicit'):r.main()
        self.assertFalse(any('submit' in c for c in self.run_tool.calls))

    def test_wrong_platform_and_sdk(self):
        def header(osver=0xa0f00,sdk=0xb0000,platform=1,cpu=0x1000007):
            return struct.pack('<14I',0xfeedfacf,cpu,3,2,1,24,0,0,0x32,24,platform,osver,sdk,0)
        self.assertEqual(r.architectures(header(),2),{0x1000007})
        for blob in [header(platform=2),header(cpu=7),header(osver=0xb0000),header(sdk=0xa0800),
                     header()[:-1],b'not a binary']:
            with self.assertRaises(ValueError):r.architectures(blob,2)

    def test_payload_path(self):
        payload=self.work/r.PAYLOAD
        with zipfile.ZipFile(payload,'x') as z:z.writestr('Fold.app/Contents/../../../outside',b'x')
        payload.with_suffix('.sha256').write_text(r.digest(payload)+'  '+r.PAYLOAD)
        with self.assertRaises(ValueError):r.unpack(payload,self.work/'stage')
        self.assertFalse((self.work/'outside').exists())
