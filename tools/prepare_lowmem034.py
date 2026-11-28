#!/usr/bin/env python3
"""Build a second boot profile as a sparse immutable sector delta.
The standard FreeCOM floppy remains byte-for-byte unchanged."""
from pathlib import Path
import hashlib,re,subprocess,sys,tempfile,zipfile
root=Path(sys.argv[1]).resolve()
pkg=Path(sys.argv[2])
assert hashlib.sha1(pkg.read_bytes()).hexdigest()=="c11bd3bb34a92fc4c80ea26b3ddc48ec80447412","Unexpected SvarCOM package"
base=bytes(int(v,16) for v in re.findall(r"0x([0-9a-f]{2})\b",(root/"src/freedos_boot027.h").read_text()))
assert len(base)==1474560
with zipfile.ZipFile(pkg) as z:
    candidates=[n for n in z.namelist() if n.lower().endswith(("/svarcom.com","/command.com")) and not n.lower().startswith("source/")]
    assert len(candidates)==1,candidates
    shell=z.read(candidates[0])
    assert 1024<len(shell)<65536
with tempfile.TemporaryDirectory() as tmp:
    d=Path(tmp);img=d/"lite.img";img.write_bytes(base)
    def copy(name,data):
        f=d/name;f.write_bytes(data)
        subprocess.run(["mcopy","-o","-i",str(img),str(f),"::/"+name],check=True)
        out=d/("check-"+name)
        subprocess.run(["mcopy","-i",str(img),"::/"+name,str(out)],check=True)
        assert out.read_bytes()==data
    copy("SVARCOM.COM",shell)
    config=b"FILES=20\r\nBUFFERS=5\r\nLASTDRIVE=C\r\nSHELL=A:\\SVARCOM.COM /E:256 /P=A:\\AUTOEXEC.BAT\r\n"
    auto=b"@ECHO OFF\r\nPROMPT $P$G\r\nECHO PRISMA DOS LOWMEM\r\nA:\\PRMEM.COM\r\nC:\r\n"
    for name,data in [("FDCONFIG.SYS",config),("CONFIG.SYS",config),("AUTOEXEC.BAT",auto),("FDAUTO.BAT",auto)]:
        copy(name,data)
    # A real guest DOS query. First shrink this COM's allocation, then ask
    # DOS for the largest contiguous free block (INT 21h/48h, BX=FFFF).
    asm=r'''
bits 16
org 100h
start:
    mov ax,cs
    mov ss,ax
    mov sp,stacktop
    mov ds,ax
    mov es,ax
    mov bx,(stacktop-$$+100h+15)/16
    mov ah,4ah
    int 21h
    jc failure
    int 12h
    push ax
    mov dx,msg1
    mov ah,9
    int 21h
    pop ax
    call hex
    mov dx,msg2
    mov ah,9
    int 21h
    mov bx,0ffffh
    mov ah,48h
    int 21h
    jnc unexpected
    mov ax,bx
    call hex
    mov dx,newline
    mov ah,9
    int 21h
    mov ax,4c00h
    int 21h
unexpected:
    mov es,ax
    mov ah,49h
    int 21h
failure:
    mov dx,error
    mov ah,9
    int 21h
    mov ax,4c01h
    int 21h
hex:
    mov bx,ax
    mov cx,4
.next:
    rol bx,1
    rol bx,1
    rol bx,1
    rol bx,1
    mov dl,bl
    and dl,15
    add dl,'0'
    cmp dl,'9'
    jbe .out
    add dl,7
.out:
    push bx
    push cx
    mov ah,2
    int 21h
    pop cx
    pop bx
    loop .next
    ret
msg1 db 'PRMEM BASE_KB_HEX=','$'
msg2 db ' FREE_PARAS_HEX=','$'
newline db 13,10,'$'
error db 'PRMEM query failed',13,10,'$'
times 256 db 0
stacktop:
'''
    (d/"probe.asm").write_text(asm)
    subprocess.run(["nasm","-f","bin",str(d/"probe.asm"),"-o",str(d/"probe.com")],check=True)
    copy("PRMEM.COM",(d/"probe.com").read_bytes())
    lite=img.read_bytes()
    assert len(lite)==len(base) and lite[:512]==base[:512]
diff=[i for i in range(len(base)//512) if base[i*512:(i+1)*512]!=lite[i*512:(i+1)*512]]
assert 0<len(diff)<300,len(diff)
# Prove exact reconstruction from the unchanged standard image.
check=bytearray(base)
for i in diff:check[i*512:(i+1)*512]=lite[i*512:(i+1)*512]
assert bytes(check)==lite
p=root/"src/freedos_lite034.h"
with p.open("w") as f:
    f.write("#pragma once\n#include <stdint.h>\nstatic const uint16_t prismaLiteSectors[]={"+",".join(map(str,diff))+"};\n")
    f.write("static const uint8_t prismaLiteData[][512]={\n")
    for i in diff:f.write("{"+",".join(f"0x{x:02x}" for x in lite[i*512:(i+1)*512])+"},\n")
    f.write("};\n")
(root/"tools/svarcom034-origin.txt").write_text("SvarCOM 2025.1 MIT package, official FreeDOS 1.4 repository\nSHA1 "+hashlib.sha1(pkg.read_bytes()).hexdigest()+"\nPackage URL https://www.ibiblio.org/pub/micro/pc-stuff/freedos/files/repositories/1.4/util/svarcom/20250517.5/svarcom.zip\nLite boot SHA256 "+hashlib.sha256(lite).hexdigest()+"\nStandard boot unchanged. PRMEM probe source: tools/prepare_lowmem034.py in repository.\n")
print("SC034 low-memory boot delta sectors",len(diff),"bytes",len(diff)*512)
