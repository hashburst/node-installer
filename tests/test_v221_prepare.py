import importlib.machinery,importlib.util,pathlib,tarfile,tempfile,io,unittest
R=pathlib.Path(__file__).resolve().parents[1]
l=importlib.machinery.SourceFileLoader('prepare',str(R/'bin/hb-v221-prepare')); s=importlib.util.spec_from_loader(l.name,l); m=importlib.util.module_from_spec(s); l.exec_module(m)
class Tests(unittest.TestCase):
    def test_members(self):
        for name,kind,ok in [('a/b',tarfile.REGTYPE,True),('../escape',tarfile.REGTYPE,False),('link',tarfile.SYMTYPE,False),('/absolute',tarfile.REGTYPE,False)]:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as d:
                p=pathlib.Path(d); a=p/'a.tar.gz'; dest=p/'out'; dest.mkdir()
                with tarfile.open(a,'w:gz') as t:
                    i=tarfile.TarInfo(name); i.type=kind
                    if kind==tarfile.REGTYPE: i.size=1; t.addfile(i,io.BytesIO(b'x'))
                    else: i.linkname='/etc/passwd'; t.addfile(i)
                if ok: m.unpack(a,dest); self.assertEqual((dest/name).read_bytes(),b'x')
                else:
                    with self.assertRaises(ValueError): m.unpack(a,dest)
    def test_safe_executable_modes(self):
        with tempfile.TemporaryDirectory() as d:
            p=pathlib.Path(d); a=p/'a.tar.gz'; dest=p/'out'; dest.mkdir()
            with tarfile.open(a,'w:gz') as t:
                for name,mode in [('run',0o4755),('config',0o666)]:
                    i=tarfile.TarInfo(name); i.mode=mode; i.size=1
                    t.addfile(i,io.BytesIO(b'x'))
            m.unpack(a,dest)
            self.assertEqual((dest/'run').stat().st_mode & 0o7777,0o700)
            self.assertEqual((dest/'config').stat().st_mode & 0o7777,0o600)
if __name__=='__main__': unittest.main()
