#!/usr/bin/env python3
"""Host check of exact target FAT16 adapter using mtools, with no firmware stubs in target."""
from pathlib import Path
import tempfile,subprocess,hashlib
header=Path(__file__).with_name("folder_disk027.h").resolve()
with tempfile.TemporaryDirectory() as td:
    d=Path(td);g=d/"game";g.mkdir();(g/"DATA").mkdir()
    (g/"GAME.EXE").write_bytes(bytes(range(256))*19)
    (g/"DATA"/"LEVEL.DAT").write_bytes(b"PRISMA"*999)
    (g/"EMPTY.TXT").touch()
    cpp=r'''
#include <cstdio>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <algorithm>
#include <strings.h>
using std::min;
static unsigned micros(){return 0;}
static void delay(unsigned){}
static void* ps_calloc(size_t n,size_t size){return calloc(n,size);}
struct SerialStub{void println(const char* s){std::puts(s);} template<class... T> void printf(const char* f,T... t){std::printf(f,t...);}} Serial;
static unsigned diskReads=0,diskReadUs=0,diskHits=0;
namespace Faux86 {
struct DiskInterface{
virtual ~DiskInterface()=default;
virtual bool isValid()=0;
virtual uint64_t getSize()=0;
virtual uint64_t seek(uint64_t)=0;
virtual int read(uint8_t*,unsigned)=0;
virtual int write(const uint8_t*,unsigned)=0;
};}
#include "folder_disk027.h"
int main(int argc,char**argv){
 FolderDisk disk(argv[1]);
 if(!disk.isValid())return 1;
 if(argc==3&&!strcmp(argv[2],"CLASSIC071"))return disk.useClassic071()?0:19;
 if(argc==3&&!strcmp(argv[2],"CURRENT"))return !disk.useClassic071()?0:20;
 if(argc==5){
   if(disk.launchCount()!=unsigned(atoi(argv[4])))return 11;
   int idx=disk.automaticChoice();
   if(!strcmp(argv[3],"-"))return idx<0?0:12;
   char dir[96],cmd[13];
   if(idx<0||!disk.launchParts(idx,dir,sizeof(dir),cmd))return 13;
   return strcmp(dir,argv[2])||strcmp(cmd,argv[3])?14:0;
 }
 FILE* out=fopen(argv[2],"wb");
 if(!out)return 2;
 uint8_t buf[4096];
 while(auto n=disk.read(buf,sizeof(buf)))if(fwrite(buf,1,n,out)!=unsigned(n))return 3;
 if(ftell(out)!=disk.getSize())return 4;
 fclose(out);
 if(strcmp(disk.launchCommand(),"GAME.EXE"))return 5;
 if(!diskHits)return 6;
 if(disk.primeSmallGame(16))return 15;
 if(!disk.primeSmallGame(65536))return 16;
 FILE* original=fopen(argv[2],"rb");if(!original)return 17;
 disk.seek(0);uint8_t expected[4096];
 while(auto n=disk.read(buf,sizeof(buf))){if(fread(expected,1,n,original)!=unsigned(n)||memcmp(expected,buf,n))return 18;}
 fclose(original);
 disk.seek(512);memset(buf,0x5a,512);
 if(disk.write(buf,512)!=512)return 7;
 disk.seek(512);memset(buf,0,512);
 if(disk.read(buf,512)!=512)return 8;
 for(unsigned i=0;i<512;i++)if(buf[i]!=0x5a)return 9;
 FolderDisk fresh(argv[1]);fresh.seek(512);
 if(fresh.read(buf,512)!=512||buf[0]!=0)return 10;
 return 0;
}
'''
    (d/"test.cpp").write_text(cpp)
    subprocess.run(["g++","-std=c++17","-O2","-I"+str(header.parent),str(d/"test.cpp"),"-o",str(d/"test")],check=True)
    img=d/"game.img"
    subprocess.run([str(d/"test"),str(g),str(img)],check=True)
    assert img.stat().st_size==32*1024*1024
    spec=str(img)+"@@"+str(63*512)
    subprocess.run(["mdir","-i",spec,"::/"],check=True)
    for path in ("GAME.EXE","DATA/LEVEL.DAT","EMPTY.TXT"):
        target=d/("check-"+Path(path).name)
        subprocess.run(["mcopy","-i",spec,"::/"+path,str(target)],check=True)
        assert target.read_bytes()==(g/path).read_bytes(),path
    outrun=d/"Outrun";outrun.mkdir();(outrun/"GAME").mkdir()
    (outrun/"GAME"/"OUTRUN.EXE").write_bytes(b"MZ")
    (outrun/"GAME"/"SETUP.EXE").write_bytes(b"MZ")
    (outrun/"README.COM").write_bytes(b"x")
    subprocess.run([str(d/"test"),str(outrun),r"\GAME","OUTRUN.EXE","3"],check=True)
    unknown=d/"UNKNOWN";unknown.mkdir()
    (unknown/"ONE.EXE").write_bytes(b"MZ");(unknown/"TWO.EXE").write_bytes(b"MZ")
    subprocess.run([str(d/"test"),str(unknown),"-","-","2"],check=True)
    # Explicit profile overrides ambiguity, including working directory.
    (unknown/"PRISMA.TXT").write_text("EXEC=TWO.EXE\nCONTROLS=PAD\n")
    subprocess.run([str(d/"test"),str(unknown),"\\","TWO.EXE","2"],check=True)
    (outrun/"PRISMA.TXT").write_text("EXEC=GAME/SETUP.EXE\nCONTROLS=MOUSE\n")
    subprocess.run([str(d/"test"),str(outrun),r"\GAME","SETUP.EXE","3"],check=True)
    (unknown/"PRISMA.TXT").write_text("EXEC=ABSENT.EXE\n")
    assert subprocess.run([str(d/"test"),str(unknown),str(img)]).returncode==1
    (unknown/"PRISMA.TXT").write_text("EXEC=../TWO.EXE\n")
    assert subprocess.run([str(d/"test"),str(unknown),str(img)]).returncode==1
    (unknown/"PRISMA.TXT").write_text("EMULATOR=CLASSIC071\n")
    subprocess.run([str(d/"test"),str(unknown),"CLASSIC071"],check=True)
    (unknown/"PRISMA.TXT").write_text("EMULATOR=CURRENT\nEXEC=TWO.EXE\n")
    subprocess.run([str(d/"test"),str(unknown),"CURRENT"],check=True)
    subprocess.run([str(d/"test"),str(unknown),"\\","TWO.EXE","2"],check=True)
    (unknown/"PRISMA.TXT").write_text("EMULATOR=INVALID\n")
    assert subprocess.run([str(d/"test"),str(unknown),str(img)]).returncode==1
    # Long names map to virtual aliases; exact names take precedence.
    (g/"LONGFILENAME.TXT").write_bytes(b"long original")
    (g/"LONGFI~1.TXT").write_bytes(b"exact original")
    (g/"!!-README-!!.txt").write_bytes(b"readme")
    for i in range(600):
        (g/"DATA"/f"F{i:04}.DAT").write_bytes(bytes([i%256]))
    subprocess.run([str(d/"test"),str(g),str(img)],check=True)
    for alias,original in (("LONGFI~1.TXT","LONGFI~1.TXT"),("LONGFI~2.TXT","LONGFILENAME.TXT"),("README~1.TXT","!!-README-!!.txt"),("DATA/F0599.DAT","DATA/F0599.DAT")):
        target=d/("alias-"+Path(alias).name)
        subprocess.run(["mcopy","-i",spec,"::/"+alias,str(target)],check=True)
        assert target.read_bytes()==(g/original).read_bytes(),alias
    for i in range(600): (g/f"R{i:04}.DAT").touch()
    subprocess.run([str(d/"test"),str(g),str(img)],check=True)
    overflow=d/"OVERFLOW";overflow.mkdir()
    for i in range(2049): (overflow/f"F{i:04}.DAT").touch()
    assert subprocess.run([str(d/"test"),str(overflow),str(img)]).returncode==1
print("SC027 FAT16: MBR/BPB, nested file, multi-cluster file, empty file, exact bytes, launch detection, cache hits, volatile writes and unchanged original, virtual aliases, 600 nested files, root overflow rejected")
