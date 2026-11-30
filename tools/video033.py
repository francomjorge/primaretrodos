#!/usr/bin/env python3
"""SC033: repair doubled planar pixels; bound optimized VGA path to standard mode.
Keep snapshot ownership, CPU, native SCUMM renderer and partition layout.
Apply after original 071 Faux86 patch."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
paths=[p for p in (root/".pio/libdeps").rglob("Video.cpp") if "void Video::prismaRenderSnapshot()" in p.read_text(errors="ignore")]
assert len(paths)==1,paths
p=paths[0];s=p.read_text()
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
start=s.index("static void prismaSnapshotUpdate(")
end=s.index("void Video::prismaRenderSnapshot()",start)
a=s[start:end]
# Original generic planar path consumes one byte for every eight displayed
# pixels, although its stride is computed from native width. In a doubled
# 320px mode this reads twice the intended row. Explicit expansion fixes it.
a=rep(a,"case VGA_MODE_GRAPHICS_4BPP:",r'''case VGA_MODE_GRAPHICS_4BPP:
    if(xscanpixels!=1||yscanpixels!=1){
      const unsigned nativeWidth=vga_w/xscanpixels;
      uint16_t colors[16];
      for(unsigned i=0;i<16;i++){
        unsigned index=vga_attrd[i&(vga_attrd[0x12]&15)]|((vga_attrd[0x14]&12)<<4);
        if(vga_attrd[0x10]&128)index=(index&0xcf)|((vga_attrd[0x14]&3)<<4);
        colors[i]=vgaColor[index];
      }
      // Decode each planar byte once, then replicate native pixels.
      for(unsigned dy=start_y;dy<=end_y;dy++){
        unsigned sy=dy/yscanpixels;
        uint16_t* dst=vga_framebuffer+dy*VGA_FRAMEBUFFER_WIDTH;
        if(dy>start_y&&sy==(dy-1)/yscanpixels){
          memcpy(dst+start_x,dst-VGA_FRAMEBUFFER_WIDTH+start_x,(end_x-start_x+1)*sizeof(uint16_t));
          continue;
        }
        unsigned lastAddr=65536;
        uint8_t planes[4]={};
        for(unsigned dx=start_x;dx<=end_x;){
          unsigned sx=dx/xscanpixels;
          unsigned stop=(sx+1)*xscanpixels;
          if(stop>end_x+1)stop=end_x+1;
          uint16_t color=0;
          if(sx<nativeWidth){
            unsigned addr=(startaddr+sy*xstride+sx/8)&65535;
            if(addr!=lastAddr){
              for(unsigned plane=0;plane<4;plane++)planes[plane]=vga_RAM[plane][addr];
              lastAddr=addr;
            }
            unsigned bit=7-(sx&7),idx=0;
            for(unsigned plane=0;plane<4;plane++)idx|=((planes[plane]>>bit)&1)<<plane;
            color=colors[idx];
          }
          while(dx<stop)dst[dx++]=color;
        }
      }
      break;
    }
''')

# Replace only the 256-color snapshot raster. Address each VGA plane in its
# own 64 KiB space, use the CRTC line pitch (80 bytes/plane in mode 13h),
# clip partial scanlines, and stage output in internal RAM before PSRAM.
v0=a.index("case VGA_MODE_GRAPHICS_8BPP:")
v1=a.index("case VGA_MODE_GRAPHICS_4BPP:",v0)
a=a[:v0]+r'''case VGA_MODE_GRAPHICS_8BPP:
    {
      const unsigned nativeWidth=(vga_w+xscanpixels-1)/xscanpixels;
      const unsigned pitch=vga_crtcd[0x13]?unsigned(vga_crtcd[0x13])*2:(nativeWidth+3)/4;
      static uint16_t* row=nullptr;
      static bool tried=false;
      if(!tried){tried=true;row=(uint16_t*)heap_caps_malloc(VGA_FRAMEBUFFER_WIDTH*sizeof(uint16_t),MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT);}
      for(unsigned dy=start_y;dy<=end_y;dy++){
        uint16_t* target=vga_framebuffer+dy*VGA_FRAMEBUFFER_WIDTH;
        if(dy>start_y&&dy/yscanpixels==(dy-1)/yscanpixels){
          memcpy(target+start_x,target-VGA_FRAMEBUFFER_WIDTH+start_x,(end_x-start_x+1)*sizeof(uint16_t));
          if(start_x==0&&end_x+1==vga_w)prismaScaleAlias[dy]=uint16_t(dy);
          continue;
        }
        uint16_t* dst=row?row:target;
        unsigned base=(startaddr+(dy/yscanpixels)*pitch)&65535;
        for(unsigned dx=start_x;dx<=end_x;){
          unsigned sx=dx/xscanpixels;
          unsigned stop=(sx+1)*xscanpixels;if(stop>end_x+1)stop=end_x+1;
          uint16_t color=vgaColor[vga_RAM[sx&3][(base+(sx>>2))&65535]];
          while(dx<stop)dst[dx++]=color;
        }
        if(row)memcpy(target+start_x,row+start_x,(end_x-start_x+1)*sizeof(uint16_t));
      }
    }
    break;
  '''+a[v1:]

s=s[:start]+a+s[end:]
# Dirty row inference is not valid for scan-doubled planar geometry.
s=rep(s,"(s.attr[0x12]&15)!=1&&s.w%8==0","(s.attr[0x12]&15)!=1&&s.w%8==0&&!(s.seq[1]&8)&&!(s.crt[9]&128)")
# Native optimized path assumes standard BIOS mode 13h, chain-4, start
# address zero and 40-word CRTC offset. Other modes retain snapshot fallback.
s=rep(s,"(s.crt[9]&31)==1&&biosMode>=0x0d","(s.crt[9]&31)==1&&biosMode==0x13&&(s.seq[4]&8)&&s.crt[0x13]==40&&s.crt[12]==0&&s.crt[13]==0")

# Differential raster must use precisely the same address mapping as the
# corrected snapshot renderer, including doubled planar modes and VGA pitch.
# Register/palette changes still invalidate the entire frame in prismaCapture.
d0=s.index("if(!prismaFullRender&&(s.gfx[6]&1)&&s.shift==0",s.index("void Video::prismaRenderSnapshot()"))
tail="}else prismaSnapshotUpdate(0,0,s.w-1,s.h-1);"
d1=s.index(tail,d0)+len(tail)
assert "prismaRangeDirty" in s[d0:d1] and "s.shift&2" in s[d0:d1]
s=s[:d0]+r'''if(!prismaFullRender&&(s.gfx[6]&1)&&s.shift==0&&(s.attr[0x12]&15)!=1){
              const unsigned xs=(s.seq[1]&8)?2:1,ys=(s.crt[9]&128)?2:1;
              if(s.w%(xs*8))prismaSnapshotUpdate(0,0,s.w-1,s.h-1);
              else{
                const unsigned pitch=s.w/(xs*8),start=(unsigned(s.crt[12])<<8)|s.crt[13];
                for(unsigned y=0;y<s.h;y+=ys){
                  const unsigned base=(start+(y/ys)*pitch)&65535;
                  bool dirty=false;
                  for(unsigned p=0;p<4&&!dirty;p++)dirty=prismaRangeDirty(p,base,pitch);
                  if(dirty){unsigned end=y+ys-1;if(end>=s.h)end=s.h-1;prismaSnapshotUpdate(0,y,s.w-1,end);}
                }
              }
            }else if(!prismaFullRender&&(s.gfx[6]&1)&&(s.shift&2)){
              const unsigned ys=(s.crt[9]&31)+1,width=(s.w+1)/2;
              const unsigned span=(width+3)/4,pitch=s.crt[0x13]?unsigned(s.crt[0x13])*2:span;
              const unsigned start=(unsigned(s.crt[12])<<8)|s.crt[13];
              for(unsigned y=0;y<s.h;y+=ys){
                const unsigned base=(start+(y/ys)*pitch)&65535;
                bool dirty=false;
                for(unsigned p=0;p<4&&!dirty;p++)dirty=prismaRangeDirty(p,base,span);
                if(dirty){unsigned end=y+ys-1;if(end>=s.h)end=s.h-1;prismaSnapshotUpdate(0,y,s.w-1,end);}
              }
            }else prismaSnapshotUpdate(0,0,s.w-1,s.h-1);'''+s[d1:]
s=rep(s,"const uint8_t biosMode=s.bios;",r'''const uint8_t biosMode=s.bios;
            static uint8_t oldRegs[12]={};
            static bool firstGeometry=true;
            static unsigned framesSinceLog=0;
            const bool cga=(s.gfx[6]&0x0d)==0x0d&&biosMode>=4&&biosMode<=6;
            const uint8_t regs[]={biosMode,uint8_t(s.shift),s.seq[1],s.seq[4],s.crt[9],s.crt[0x13],s.crt[12],s.crt[13],s.gfx[6],s.attr[0x12],s.attr[0x10],s.attr[0x13]};
            const bool changed=firstGeometry||memcmp(oldRegs,regs,sizeof(regs));
            if(changed||++framesSinceLog>=120){
              firstGeometry=false;framesSinceLog=0;memcpy(oldRegs,regs,sizeof(regs));
              unsigned unique=0;
              for(unsigned i=0;i<256;i++){bool seen=false;for(unsigned j=0;j<i;j++)if(s.palette[i]==s.palette[j]){seen=true;break;}if(!seen)++unique;}
              const char* mode=!(s.gfx[6]&1)?"TEXT":cga?"CGA":(s.shift&2)?"VGA8":(s.shift==0)?"PLANAR":"SHIFT2";
              debug042Logf("SC033 VGA bios=%02x mode=%s size=%ux%u shift=%u chain4=%d offset=%u start=%04x palette_unique=%u",biosMode,mode,s.w,s.h,s.shift,!!(s.seq[4]&8),s.crt[0x13],(unsigned(s.crt[12])<<8)|s.crt[13],unique);
              debug042Logf("VGA REGS gfx6=%02x seq1=%02x seq4=%02x crt9=%02x attr10=%02x attr12=%02x pan=%02x BDA487=%02x BDA48a=%02x",s.gfx[6],s.seq[1],s.seq[4],s.crt[9],s.attr[0x10],s.attr[0x12],s.attr[0x13],vm.memory.RAM[0x487],vm.memory.RAM[0x48a]);
            }''')
s="extern void debug042Logf(const char*,...);\n"+s

p.write_text(s)
print("SC033 VGA: explicit doubled planar rows, standard-only fused path, mode diagnostics")
