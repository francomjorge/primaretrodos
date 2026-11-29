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
s=s[:start]+a+s[end:]
# Dirty row inference is not valid for scan-doubled planar geometry.
s=rep(s,"(s.attr[0x12]&15)!=1&&s.w%8==0","(s.attr[0x12]&15)!=1&&s.w%8==0&&!(s.seq[1]&8)&&!(s.crt[9]&128)")
# Native optimized path assumes standard BIOS mode 13h, chain-4, start
# address zero and 40-word CRTC offset. Other modes retain snapshot fallback.
s=rep(s,"(s.crt[9]&31)==1&&biosMode>=0x0d","(s.crt[9]&31)==1&&biosMode==0x13&&(s.seq[4]&8)&&s.crt[0x13]==40&&s.crt[12]==0&&s.crt[13]==0")
s=rep(s,"const uint8_t biosMode=s.bios;",r'''const uint8_t biosMode=s.bios;
            static uint32_t lastGeometry=0xffffffff;
            uint32_t geometry=uint32_t(biosMode)|(uint32_t(s.shift)<<8)|(uint32_t(s.seq[1])<<10)|(uint32_t(s.crt[9])<<18);
            if(geometry!=lastGeometry){
              lastGeometry=geometry;
              printf("SC033 VGA bios=%02x size=%ux%u shift=%u seq1=%02x seq4=%02x crt9=%02x offset=%u start=%04x\n",biosMode,s.w,s.h,s.shift,s.seq[1],s.seq[4],s.crt[9],s.crt[0x13],(unsigned(s.crt[12])<<8)|s.crt[13]);
            }''')
p.write_text(s)
print("SC033 VGA: explicit doubled planar rows, standard-only fused path, mode diagnostics")
