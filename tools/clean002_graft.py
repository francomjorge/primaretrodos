#!/usr/bin/env python3
"""CLEAN002 compile candidate: transfer SC runtime, not its destructive shell."""
from pathlib import Path
import re, shutil, subprocess, sys
classic,stage,up=map(lambda p:Path(p).resolve(),sys.argv[1:4])
tools=Path(__file__).resolve().parent
chain="restore_071_shell attach_scumm004 menu_scale005 touch007 dirty_render008 gestures_timing009 reset_diag011 scroll_profile012 quiet_serial012 f5_save013 save_cards014 edge_scale015 outline_transition016 visual_lab017 hd_pixel019 live_lab020 mmpx022 native_scalers023 sd_library024".split()
def rep(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
def cut(s,a,b,new):
    i=s.index(a); j=s.index(b,i)
    return s[:i]+new+s[j:]
for n in chain:
    cmd=[sys.executable,str(tools/(n+".py")),str(stage)]
    if n=="attach_scumm004":cmd.append(str(up))
    subprocess.run(cmd,check=True)
src=classic/"src"; ss=stage/"src"
shutil.copytree(ss/"native",src/"native")
for n in ("monkey_cover016.h","prisma_mmpx022.h","MMPX-LICENSE.txt"):
    shutil.copy2(ss/n,src/n)
s=(ss/"main.cpp").read_text()
s=cut(s,"static Arduino_SWSPI","struct Point{",r'''extern Arduino_RGB_Display& clean_lcd();
extern MenuCanvas& clean_canvas();
extern Arduino_GFX& clean_ui();
extern void clean_show_ui();
extern void clean_home();
extern void clean_drain();
extern unsigned clean_touch(uint16_t*,uint16_t*,unsigned);
#define lcd (clean_lcd())
#define menuCanvas (clean_canvas())
static Arduino_GFX& ui(){return clean_ui();}
static void showUI(){clean_show_ui();}
''')
s=cut(s,"struct Point{","static const uint16_t BG",r'''struct Point{uint16_t x,y;};
static Point points[5],gestureStart{},gestureEnd{};
static uint8_t npoints=0;
static void pollTouch(){
    uint16_t xs[5]={},ys[5]={};
    npoints=clean_touch(xs,ys,5);
    for(unsigned i=0;i<npoints;i++)points[i]={xs[i],ys[i]};
}
''')
s=cut(s,'extern "C" int __real_vfprintf','extern "C" int prisma_scumm_run();',r'''static bool unexpectedReset=false;
static uint32_t bootReset=0,previousPhase=0;
extern "C" void prisma_diag_phase(uint32_t){}
extern "C" void prisma_diag_line(int kind,const char* fmt,...){
    char buf[192];va_list ap;va_start(ap,fmt);vsnprintf(buf,sizeof(buf),fmt,ap);va_end(ap);
    if(kind==0||kind==1||kind==3||strstr(buf,"ERROR")||strstr(buf,"SAVE"))Serial.printf("SCUMM %s\n",buf);
}
extern "C" void prisma_diag_poll(){}
''')
s=rep(s,"static void scanSD(){",'static const char* scRoot="/sd/486";\nstatic void scanSD(){')
s=rep(s,'    DIR* dir=opendir("/sd/roms/scummvm");\n    if(!dir)return;',r'''    scRoot="/sd/486";DIR* dir=opendir(scRoot);
    if(!dir){scRoot="/sd/roms/scummvm";dir=opendir(scRoot);}
    if(!dir)return;''')
s=rep(s,'snprintf(path,sizeof(path),"/sd/roms/scummvm/%s",n);','snprintf(path,sizeof(path),"%s/%s",scRoot,n);')
s=rep(s,'snprintf(path,256,"/sd/roms/scummvm/%s",name);','snprintf(path,256,"%s/%s",scRoot,name);')
s=rep(s,'    snprintf(summary,sizeof(summary),"1 FLASH / %u SD%s",sdCount,sdTruncated?"+":"");','    snprintf(summary,sizeof(summary),"%u JUEGOS SD%s",sdCount,sdTruncated?"+":"");')
s=rep(s,'snprintf(summary,sizeof(summary),"%u/%u",catalogIndex+1,sdCount+1);','snprintf(summary,sizeof(summary),"%u/%u",catalogIndex,sdCount);')
s=s.replace('"PRISMA DOS"','"486"')
s,n=re.subn(r"static void homeUI\(\)\{.*?\n\}", "static void homeUI(){selected=false;clean_home();}",s,count=1,flags=re.S)
assert n==1
s=rep(s,"bool dos_start(Arduino_RGB_Display& display)","static bool scumm_start(Arduino_RGB_Display& display)")
s=s[:s.index("void setup()")]+r'''
static bool detailOpen=false;
static unsigned firstRow=0;
static void scumm_list(){
    detailOpen=false;
    auto& d=ui();const auto& t=RetroUI::themes[0];
    d.fillScreen(BG);RetroUI::button(d,12,10,90,44,"HOME",t);
    RetroUI::text(d,114,10,"486",3,0xffff);
    char count[48];snprintf(count,sizeof(count),"%u JUEGOS / SD",sdCount);
    RetroUI::text(d,114,39,count,1,0x9cfa);
    if(!sdCount)RetroUI::center(d,240,220,sdMounted?"SIN JUEGOS":"INSERTAR SD",2,0xffff);
    for(unsigned i=0;i<5&&firstRow+i<sdCount;i++){
        const auto& m=*findGameMeta(sdGames[firstRow+i].id);
        int y=70+i*66;
        d.fillRoundRect(16,y,448,58,7,0x2124);d.drawRoundRect(16,y,448,58,7,0x5e9e);
        RetroUI::text(d,28,y+7,m.title1,2,0xffff);
        RetroUI::text(d,28,y+30,m.title2,2,0x9cfa);
        RetroUI::text(d,432,y+15,">",2,0xffff);
    }
    RetroUI::button(d,12,436,100,32,"<",t);
    RetroUI::button(d,368,436,100,32,">",t);
    showUI();
}
void clean_scumm_open(){scanSD();firstRow=0;catalogIndex=0;wasDown=false;scumm_list();}
void clean_scumm_tick(){
    if(runtimeActive){delay(20);return;}
    pollTouch();
    if(npoints){if(!wasDown)gestureStart=points[0];gestureEnd=points[0];}
    if(!npoints&&wasDown){
        Point p=gestureStart;
        int dx=int(gestureEnd.x)-p.x,dy=int(gestureEnd.y)-p.y;
        if(abs(dx)<36&&abs(dy)<36){
            if(hit(p,12,10,90,44)){if(detailOpen)scumm_list();else homeUI();}
            else if(!detailOpen){
                if(hit(p,12,436,100,32)){firstRow=firstRow>=5?firstRow-5:0;scumm_list();}
                else if(hit(p,368,436,100,32)){if(firstRow+5<sdCount)firstRow+=5;scumm_list();}
                else if(p.y>=70&&p.y<400&&p.x>=16&&p.x<464){
                    unsigned i=firstRow+(p.y-70)/66;
                    if(i<sdCount){catalogIndex=i+1;detailOpen=true;drawScummCarousel();}
                }
            }else if(catalogIndex&&catalogIndex<=sdCount&&hit(p,318,436,150,32)){
                clean_drain();menuCanvas.release();scumm_start(lcd);
            }
        }
    }
    wasDown=npoints>0;delay(12);
}
'''
(src/"scumm_clean.cpp").write_text(s)
p=src/"native/components/backends/platform/esp32/osystem-sdcard.cpp"
s=p.read_text()
s=cut(s,'extern "C" bool prisma_mount_games(){','namespace _Esp32 {',r'''extern "C" bool prisma_mount_games(){mountSaves();return prisma_game_from_sd();}
''')
p.write_text(s)
p=src/"main.cpp";s=p.read_text()
s=cut(s,"static void homeUI(){","static UIRect cardRect",r'''extern void clean_scumm_open();
extern void clean_scumm_tick();
static bool cleanScumm=false;
static void homeUI(){
 home=true;detail=false;cleanScumm=false;
 auto& d=ui();d.fillScreen(BG);
 RetroUI::text(d,20,16,"PRISMA RETRO",3,0xffff);
 RetroUI::text(d,20,47,"SELECT SYSTEM",2,0x94b2);
 const char* labels[]={"486","XT / 286","NES"};
 const char* subs[]={"AVENTURAS / SD","DOS CLASICO","8-BIT"};
 for(int i=0;i<3;i++){
    int y=88+i*118;const auto& t=RetroUI::themes[i==2?1:0];
    d.fillRoundRect(16,y,448,104,10,t.card);d.drawRoundRect(16,y,448,104,10,t.edge);
    RetroUI::console(d,32,y+15,2,i==2?1:0);
    RetroUI::text(d,126,y+18,labels[i],3,t.ink);
    RetroUI::text(d,126,y+59,subs[i],2,t.muted);
    RetroUI::text(d,432,y+36,">",3,t.muted);
 }
 showUI();
}
Arduino_RGB_Display& clean_lcd(){return lcd;}
MenuCanvas& clean_canvas(){return menuCanvas;}
Arduino_GFX& clean_ui(){return ui();}
void clean_show_ui(){showUI();}
void clean_home(){homeUI();}
void clean_drain(){AsyncVideo::drain();}
unsigned clean_touch(uint16_t* xs,uint16_t* ys,unsigned cap){
 pollTouch();unsigned n=npoints<cap?npoints:cap;
 for(unsigned i=0;i<n;i++){xs[i]=points[i].x;ys[i]=points[i].y;}return n;
}
''')
s=rep(s,"void loop(){\n  const uint32_t tickStart=micros();","void loop(){\n  if(cleanScumm){clean_scumm_tick();return;}\n  const uint32_t tickStart=micros();")
s=cut(s,"if(home){\n#ifdef PRISMA_COMBINED\n      if(abs(dy)","#ifdef PRISMA_COMBINED\n      else if(nesMode",r'''if(home){
        if(abs(dy)<36&&abs(dx)<36&&p.x>=16&&p.x<464&&p.y>=88&&p.y<442&&(p.y-88)%118<104){
          int category=(p.y-88)/118;
          if(category==0){AsyncVideo::drain();cleanScumm=true;wasDown=false;clean_scumm_open();return;}
          if(category==1){AsyncVideo::drain();menuCanvas.release();dosActive=dos_start(lcd);
            if(!dosActive){Serial.println("DOS init failed");Serial.flush();delay(1500);ESP.restart();}
            else startDosTouch();wasDown=false;return;}
          if(category==2){nesMode=true;scan();menu();}
        }
      }
''')
p.write_text(s)
# Keep original combined environment and pinned dependencies. Only add native sources.
ini=classic/"platformio.ini";s=ini.read_text()
native=[l.strip() for l in (stage/"platformio.ini").read_text().splitlines() if l.strip().startswith("+<native/")]
assert len(native)>50,len(native)
classic_sources=["main.cpp","dos_runtime.cpp","nes_core.c","gb_core.c","prisma_diag.cpp","scumm_clean.cpp"]
s=rep(s,"build_src_filter = +<*> -<md_core.c> -<dos_smoke.cpp>\n","build_src_filter = -<*>\n"+"".join("    +<"+n+">\n" for n in classic_sources)+"".join("    "+l+"\n" for l in native))
s=rep(s,"build_flags = ${env:esp32-4848s040.build_flags} -DPRISMA_COMBINED","build_flags = ${env:esp32-4848s040.build_flags} -DPRISMA_COMBINED -Isrc/native -Isrc/native/components -DENABLE_SCUMM_7_8 -fpermissive -Wno-narrowing".replace("\\$","$"))
# Above anchor is literal PlatformIO interpolation, not a shell expansion.
ini.write_text(s)
(classic/"partitions_combined.csv").write_text("""# Name,Type,SubType,Offset,Size
nvs,data,nvs,0x9000,0x6000
phy_init,data,phy,0xf000,0x1000
factory,app,factory,0x10000,0x600000
storage,data,spiffs,0x610000,0x240000
saves,data,fat,0x850000,0x80000
dosdata,data,0x40,0x8d0000,0x730000
""")
print("CLEAN002 graft complete",len(native),"native sources; original NES/DOS retained")
