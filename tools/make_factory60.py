#!/usr/bin/env python3
"""Generate the complete private PRISMA 6.0 factory image locally.
Usage: python make_factory60.py PRISMA-Retro-4.0-factory-16MB.bin PRISMA-6.0-app.bin
No dependencies, no network, no modification of either input.
"""
import hashlib,sys,struct
from pathlib import Path
def require(ok,why):
    if not ok:raise SystemExit(why)
require(len(sys.argv)==3,"Usage: python make_factory60.py BASE-4.0.bin PRISMA-6.0-app.bin")
base=Path(sys.argv[1]).read_bytes()
app=Path(sys.argv[2]).read_bytes()
require(len(base)==0x1000000,"Base is not 16 MiB")
require(hashlib.sha256(base).hexdigest()=="ec982192b460778fb49ab11b066c3750d7593602461745b9aac499e7561c19a4","Base is not the verified private 4.0 image")
require(len(app)==3746832 and hashlib.sha256(app).hexdigest()=="62ec6d17625643f2403296ac45630617daef56f5fc02d301b526c293ad6bf734","App does not match the successful 5.0B artifact")
require(app[0]==0xe9 and struct.unpack_from("<H",app,12)[0]==9,"Not an ESP32-S3 app")
partitions={}
for pos in range(0x8000,0x9000,32):
    magic,typ,sub,addr,size,label,flags=struct.unpack_from("<HBBII16sI",base,pos)
    if magic!=0x50aa:break
    partitions[label.rstrip(b"\0").decode("ascii")]=(addr,size)
require(partitions.get("factory")== (0x10000,0x600000),"Unexpected factory partition")
require(partitions.get("storage")== (0x610000,0x240000),"Unexpected storage partition")
require(partitions.get("dosdata")== (0x850000,0x7b0000),"Unexpected DOS partition")
start,size=partitions["factory"];end=start+size
require(len(app)<=size,"Application does not fit")
out=base[:start]+app+b"\xff"*(size-len(app))+base[end:]
require(len(out)==0x1000000 and out[:start]==base[:start] and out[end:]==base[end:],"Non-app partition modified")
target=Path("PRISMA-Retro-6.0-factory-16MB.bin")
with target.open("xb") as f:f.write(out)
print(target, len(out), hashlib.sha256(out).hexdigest())
