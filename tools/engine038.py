#!/usr/bin/env python3
"""Restore original 071 scheduler and VGA branches only when selected."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
def find(name,marker):
    paths=[p for p in (root/".pio/libdeps").rglob(name) if marker in p.read_text(errors="ignore")]
    assert len(paths)==1,paths
    return paths[0]
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
p=find("CPU.cpp","prismaStart037")
s=p.read_text()
s=rep(s,"prismaStart037 + 16000","prismaStart037 + (::prismaClassic071?12000:16000)")
p.write_text("extern bool prismaClassic071;\n"+s)
p=find("Video.cpp","SC033 VGA bios=")
s=p.read_text()
s=rep(s,"if(xscanpixels!=1||yscanpixels!=1){","if(!::prismaClassic071&&(xscanpixels!=1||yscanpixels!=1)){")
s=rep(s,"&&!(s.seq[1]&8)&&!(s.crt[9]&128)","&&(::prismaClassic071||(!(s.seq[1]&8)&&!(s.crt[9]&128)))")
s=rep(s,"biosMode==0x13&&(s.seq[4]&8)&&s.crt[0x13]==40&&s.crt[12]==0&&s.crt[13]==0","((::prismaClassic071&&biosMode>=0x0d)||(!::prismaClassic071&&biosMode==0x13&&(s.seq[4]&8)&&s.crt[0x13]==40&&s.crt[12]==0&&s.crt[13]==0))")
p.write_text("extern bool prismaClassic071;\n"+s)
print("SC038: original 071 video conditions and 12ms CPU quantum selectable; current remains default")
