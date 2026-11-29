from pathlib import Path
import tempfile,subprocess,zipfile
header=Path(__file__).with_name("zip044a.h").resolve()
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    (p/"a.log").write_bytes(bytes(range(256))*18000)
    (p/"b.csv").write_text("game,result\nCARMEN,OK\n")
    (p/"empty").touch()
    (p/"test.cpp").write_text(r'''
#include "zip044a.h"
int main(){
  PrismaZip::Entry e[]={{"absent","absent",0,0,0},{"a.log","PRISMA-DEBUG.LOG",0,0,0},{"b.csv","PRISMA-AUTO.CSV",0,0,0},{"empty","empty",0,0,0}};
  return PrismaZip::make("out.zip",e,4)?0:1;
}
''')
    subprocess.run(["g++","-std=c++17","-O2","-I"+str(header.parent),str(p/"test.cpp"),"-o",str(p/"test")],check=True)
    subprocess.run([str(p/"test")],cwd=p,check=True)
    with zipfile.ZipFile(p/"out.zip") as z:
        assert z.testzip() is None
        assert set(z.namelist())=={"PRISMA-DEBUG.LOG","PRISMA-AUTO.CSV","empty"}
        assert z.read("PRISMA-DEBUG.LOG")== (p/"a.log").read_bytes()
        assert z.read("PRISMA-AUTO.CSV")== (p/"b.csv").read_bytes()
        assert z.read("empty")==b""
print("SC044A ZIP: CRC, byte identity, missing optional file and empty file passed")
