#!/usr/bin/env python3
"""PRISMA014: persistent NES-only PAD outside the guest image.
Apply to stable PRISMA013. Preserve Nofrendo, DOS, SCUMM and LCD worker.
"""
from pathlib import Path
import hashlib,re,sys
src=Path(sys.argv[1])/"src"
protected=["scumm_clean.cpp","dos_runtime.cpp","nes_core.c","async_video.h"]
before={n:hashlib.sha256((src/n).read_bytes()).hexdigest() for n in protected}
def rep(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
p=src/"game_video.h";s=p.read_text()
s=rep(s,'struct Options {uint8_t layout;bool overlay;};',r'''struct Options {
 uint8_t layout;bool overlay;bool nesPad;
 Options(uint8_t l=FULL,bool o=false,bool n=false):layout(l),overlay(o),nesPad(n){}
};''')
anchor='// Only the display owner calls these routines.'
s=rep(s,anchor,r'''
// NES-only 120px fixed controls. Main keys are four directions and A/B.
// Small utility keys retain the original SELECT, START and EXIT functions.
static constexpr int NES_GAME_H=360;
static constexpr Key nesPadKeys[]={
 {56,362,52,37,"^",64},
 {3,401,52,37,"<",32},
 {109,401,52,37,">",16},
 {56,440,52,37,"v",128},
 {308,385,78,77,"B",2},
 {395,385,78,77,"A",1},
 {174,362,120,36,"START",8},
 {174,401,120,36,"SELECT",4},
 {174,440,120,37,"EXIT",0}
};
static uint8_t nesPadInput(int x,int y,bool& exit){
 uint8_t v=0;
 for(const auto& k:nesPadKeys){
   if(hit(k,x,y)){if(k.bit)v|=k.bit;else exit=true;}
 }
 return v;
}
static void nesPadDraw(Arduino_RGB_Display& lcd){
 lcd.fillRect(0,NES_GAME_H,480,480-NES_GAME_H,0x0842);
 lcd.drawFastHLine(0,NES_GAME_H,480,0x5e9e);
 for(const auto& k:nesPadKeys){
   bool action=k.bit==1||k.bit==2;
   int sz=action?4:2;
   lcd.fillRoundRect(k.x,k.y,k.w,k.h,action?12:5,action?0x3186:0x2124);
   lcd.drawRoundRect(k.x,k.y,k.w,k.h,action?12:5,0x7bef);
   lcd.setTextSize(sz);lcd.setTextColor(0xffff);
   lcd.setCursor(k.x+(k.w-int(strlen(k.label))*6*sz)/2,k.y+(k.h-8*sz)/2);
   lcd.print(k.label);
 }
}
static void nesPadGeometry(int sw,int sh,uint8_t layout,int& x,int& y,int& w,int& h){
 if(layout==FULL){w=480;h=NES_GAME_H;}
 else if(layout==NATIVE){w=sw;h=sh;}
 else if(sw*NES_GAME_H>=sh*480){w=480;h=sh*480/sw;}
 else{h=NES_GAME_H;w=sw*NES_GAME_H/sh;}
 x=(480-w)/2;y=(NES_GAME_H-h)/2;
}
'''+anchor)
s=rep(s,'static bool oldOverlay=false;','static bool oldOverlay=false,oldNesPad=false;')
s=rep(s,'static void reset(){oldLayout=255;oldW=oldH=0;oldOverlay=false;}','static void reset(){oldLayout=255;oldW=oldH=0;oldOverlay=false;oldNesPad=false;}')
s=rep(s,' int x,y,w,h;geometry(sw,sh,o.layout,x,y,w,h);',r''' int x,y,w,h;
 if(o.nesPad){
   o.overlay=false;
   nesPadGeometry(sw,sh,o.layout,x,y,w,h);
   if(x<0||y<0||x+w>480||y+h>NES_GAME_H||w<=0||h<=0)return;
 }else geometry(sw,sh,o.layout,x,y,w,h);''')
s=rep(s,' if(oldLayout!=o.layout||oldW!=w||oldH!=h||(o.layout!=FULL&&oldOverlay&&!o.overlay)){',' if(oldNesPad!=o.nesPad||oldLayout!=o.layout||oldW!=w||oldH!=h||(o.layout!=FULL&&oldOverlay&&!o.overlay)){')
s=rep(s,'  lcd.fillScreen(0);oldLayout=o.layout;oldW=w;oldH=h;',r'''  lcd.fillScreen(0);oldLayout=o.layout;oldW=w;oldH=h;oldNesPad=o.nesPad;
  // LCD owner draws the static PAD once, never on each guest frame.
  if(o.nesPad)nesPadDraw(lcd);''')
p.write_text(s)
# Only NES takes the new input/rendering route. Existing overlay for other
# callers, original frame timing and worker ownership remain unchanged.
p=src/"main.cpp";s=p.read_text()
a='''  if(launchRelease){if(!npoints)launchRelease=false;}
  else if(npoints){
    overlayMs=millis();'''
s=rep(s,a,r'''  if(launchRelease){if(!npoints)launchRelease=false;}
  else if(nesMode){
    // Read every physical touch every guest frame, including held buttons.
    // No overlay arming or hide timer: direction+B+A can coexist.
    for(int i=0;i<npoints;i++)keys|=GameVideo::nesPadInput(points[i].x,points[i].y,exit);
    // Ignore opposed directions if two fingers hit opposite buttons.
    if((keys&48)==48)keys&=~48;
    if((keys&192)==192)keys&=~192;
  }
  else if(npoints){
    overlayMs=millis();''')
s=rep(s,'  const GameVideo::Options videoOptions{layoutMode,overlay};','  const GameVideo::Options videoOptions{layoutMode,nesMode?false:overlay,nesMode};')
p.write_text(s)
for n,digest in before.items():
    assert hashlib.sha256((src/n).read_bytes()).hexdigest()==digest,n
# Verify all touch rectangles live entirely below the game and are disjoint.
h=(src/"game_video.h").read_text()
block=h.split("static constexpr Key nesPadKeys[]={",1)[1].split("};",1)[0]
keys=re.findall(r'\{(\d+),(\d+),(\d+),(\d+),"([^"]+)",(\d+)\}',block)
assert len(keys)==9
used=set()
for x,y,w,z,label,bit in keys:
    x,y,w,z=map(int,(x,y,w,z))
    assert x>=0 and y>=360 and x+w<=480 and y+z<=480
    pixels={(i,j) for i in range(x,x+w) for j in range(y,y+z)}
    assert not pixels&used,label
    used.update(pixels)
assert {int(k[-1]) for k in keys}=={0,1,2,4,8,16,32,64,128}
print("PRISMA014: static NES PAD 120px, distinct multitouch keys, original worker/SCUMM/DOS/Nofrendo verified unchanged")
