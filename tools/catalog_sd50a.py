#!/usr/bin/env python3
"""5.0A catalog-only candidate; external SD PNG and optional JSON metadata."""
from pathlib import Path
import sys,hashlib
root=Path(sys.argv[1]);src=root/"src"
def rep(s,a,b):
 assert s.count(a)==1,(a[:120],s.count(a))
 return s.replace(a,b,1)
# Shared menu-only helper; no retained image/decoder buffers.
(src/"prisma_catalog.h").write_text(r'''#pragma once
#include <Arduino.h>
#include <Arduino_GFX_Library.h>
#include <PNGdec.h>
#include <ArduinoJson.h>
#include <esp_heap_caps.h>
#include <stdio.h>
#include <new>
extern "C" bool prisma_nes_mount_sd();
namespace PrismaCatalog {
struct Decode {PNG *png;uint16_t *pixels;unsigned rows;};
static int row(PNGDRAW *p){
 auto *ctx=(Decode*)p->pUser;
 if(!ctx||p->iWidth!=320||p->y<0||p->y>=240)return 0;
 ctx->png->getLineAsRGB565(p,ctx->pixels+p->y*320,PNG_RGB565_LITTLE_ENDIAN,0xffffffffu);
 ++ctx->rows;return 1;
}
static bool validId(const char *s){
 if(!s||!*s||strlen(s)>64)return false;
 for(;*s;s++)if(!((*s>='a'&&*s<='z')||(*s>='0'&&*s<='9')||*s=='-'||*s=='_'))return false;
 return true;
}
static String nesId(String n){
 if(n=="Super Mario Bros.")return "mario";
 if(n=="Super Mario Bros. 3")return "mario3";
 if(n=="64-in-1")return "64in1";
 String id;for(unsigned i=0;i<n.length()&&id.length()<64;i++){
   char c=n[i];if(c>='A'&&c<='Z')c+=32;
   if((c>='a'&&c<='z')||(c>='0'&&c<='9'))id+=c;
   else if(c==' '||c=='-'||c=='_'){if(id.length()&&!id.endsWith("-"))id+='-';}
 }
 while(id.endsWith("-"))id.remove(id.length()-1);
 return id;
}
static String ascii(String s){
 String out;
 for(unsigned i=0;i<s.length()&&out.length()<160;i++){
   unsigned char c=s[i];
   if(c>=32&&c<127)out+=char(c);
   else if(c==0xc3&&i+1<s.length()){
     unsigned char d=s[++i];
     switch(d){case 0xa1:out+='a';break;case 0xa9:out+='e';break;case 0xad:out+='i';break;case 0xb3:out+='o';break;case 0xba:case 0xbc:out+='u';break;case 0xb1:out+='n';break;
       case 0x81:out+='A';break;case 0x89:out+='E';break;case 0x8d:out+='I';break;case 0x93:out+='O';break;case 0x9a:case 0x9c:out+='U';break;case 0x91:out+='N';break;default:break;}
   }
 }
 return out;
}
static void center(Arduino_GFX& d,String s,int y,uint8_t size,uint16_t color){
 s=ascii(s);unsigned limit=352/(6*size);if(s.length()>limit)s=s.substring(0,limit);
 d.setTextSize(size);d.setTextColor(color);d.setCursor(240-int(s.length())*3*size,y);d.print(s);
}
static String take(String &s,unsigned count){
 if(s.length()<=count){String r=s;s="";return r;}
 int split=s.lastIndexOf(' ',count);if(split<=0)split=count;
 String r=s.substring(0,split);s=s.substring(split);s.trim();return r;
}
static bool image(Arduino_GFX& d,const String& path){
 FILE *f=fopen(path.c_str(),"rb");if(!f)return false;
 if(fseek(f,0,SEEK_END)){fclose(f);return false;}
 long size=ftell(f);
 if(size<33||size>512*1024||fseek(f,0,SEEK_SET)){fclose(f);return false;}
 auto *data=(uint8_t*)heap_caps_malloc(size,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
 if(!data){fclose(f);return false;}
 bool ok=fread(data,1,size,f)==size;fclose(f);
 // Only accept 320x240 noninterlaced PNG; decoder never sees huge images.
 const uint8_t signature[]={137,80,78,71,13,10,26,10};
 if(!ok||memcmp(data,signature,8)||memcmp(data+12,"IHDR",4)||
    data[16]!=0||data[17]!=0||data[18]!=1||data[19]!=64||
    data[20]!=0||data[21]!=0||data[22]!=0||data[23]!=240||data[28]!=0){free(data);return false;}
 auto *pixels=(uint16_t*)heap_caps_malloc(320*240*2,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
 void *mem=heap_caps_malloc(sizeof(PNG),MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
 ok=false;
 if(pixels&&mem){
   PNG *png=new(mem) PNG;Decode ctx{png,pixels,0};
   if(png->openRAM(data,size,row)==PNG_SUCCESS){
     if(png->getWidth()==320&&png->getHeight()==240)
       ok=png->decode(&ctx,0)==PNG_SUCCESS&&ctx.rows==240;
     png->close();
   }
   png->~PNG();
   if(ok){for(int y=0;y<240;y++){d.draw16bitRGBBitmap(80,80+y,pixels+y*320,320,1);if((y&31)==31)delay(1);}}
 }
 free(mem);free(pixels);free(data);return ok;
}
static void card(Arduino_GFX& d,const char *category,const char *id,String title,String year="",String genre="",String description=""){
 const bool ready=validId(id)&&prisma_nes_mount_sd();
 String prefix=String("/sd/PRISMA/catalog/")+category+"/"+id;
 bool shown=false;
 if(ready){
   FILE *f=fopen((prefix+".json").c_str(),"rb");
   if(f){
     char data[2049];size_t n=fread(data,1,2048,f);bool end=feof(f);fclose(f);data[n]=0;
     JsonDocument doc;
     if(end&&!deserializeJson(doc,data,n)){
       if(doc["title"].is<const char*>())title=doc["title"].as<const char*>();
       if(doc["year"].is<const char*>())year=doc["year"].as<const char*>();
       else if(doc["year"].is<int>())year=String(doc["year"].as<int>());
       if(doc["genre"].is<const char*>())genre=doc["genre"].as<const char*>();
       if(doc["description"].is<const char*>())description=doc["description"].as<const char*>();
     }
   }
   shown=image(d,prefix+".png");
 }
 if(!shown){
   d.fillRect(80,80,320,240,0x18c3);d.drawRect(80,80,320,240,0x5e9e);
   center(d,"SIN CAPTURA",180,2,0x9cfa);center(d,id,208,1,0x9cfa);
 }
 title=ascii(title);description=ascii(description);
 String first=take(title,29);center(d,first,328,2,0xffff);
 if(title.length())center(d,take(title,29),348,2,0xffff);
 center(d,year+(year.length()&&genre.length()?" / ":"")+genre,369,1,0x9cfa);
 center(d,take(description,58),385,1,0xffff);
 center(d,take(description,58),399,1,0xffff);
 Serial.printf("CATALOG %s/%s sd=%d image=%d\n",category,id,ready,shown);
}
}
''')
# Only the detail cards are changed. Existing hitboxes, launch, engines and saves remain.
p=src/"dos_runtime.cpp";s=p.read_text();a=s.index("static void drawDosCarousel(){");b=s.index("static void openLauncher(){",a);part=s[a:b]
start=part.index("  if(i==0&&DosArt::large[0])");end=part.index('  dosButton(318,436',start)
part=part[:start]+r'''  static const char *ids[]={"carmen","prince","streetrod2","wolf3d"};
  static const char *years[]={"1985","1990","1991","1992"};
  static const char *genres[]={"Investigacion","Plataformas","Automovilismo","Accion FPS"};
  PrismaCatalog::card(*dosLcd,"DOS",ids[i],gameNames[i],years[i],genres[i]);
'''+part[end:]
s=s[:a]+part+s[b:];p.write_text('#include "prisma_catalog.h"\n'+s)
p=src/"main.cpp";s=p.read_text();a=s.index("static void nesCards(");b=s.index("#endif",a);part=s[a:b]
start=part.index(" String n=displayName(paths[page]);");end=part.index(" if(status.startsWith(",start)
part=part[:start]+r''' String n=displayName(paths[page]),id=PrismaCatalog::nesId(n);
 d.fillRoundRect(56,70,368,344,8,0x2124);d.drawRoundRect(56,70,368,344,8,0x5e9e);
 PrismaCatalog::card(d,"NES",id.c_str(),n,"","NES");
'''+part[end:]
s=s[:a]+part+s[b:];# Keep ArduinoJson's imported detail namespace out of conflict with the existing bool.
import re
s=re.sub(r'\bdetail\b','nesDetail',s)
p.write_text('#include "prisma_catalog.h"\n'+s)
p=src/"scumm_clean.cpp";s=p.read_text()
a=s.index("        const GameMeta& m=*findGameMeta(sdGames[catalogIndex-1].id);");b=s.index('    }\n    if(!sdMounted)',a)
s=s[:a]+r'''        const GameMeta& m=*findGameMeta(sdGames[catalogIndex-1].id);
        PrismaCatalog::card(d,"SCUMMVM",sdGames[catalogIndex-1].id,String(m.title1)+" "+m.title2,m.year,"Aventura grafica",String(m.desc1)+" "+m.desc2);
'''+s[b:]
p.write_text('#include "prisma_catalog.h"\n'+s)
# Libraries are pinned, and added only to the combined environment.
p=root/"platformio.ini";s=p.read_text()
s=rep(s,'[env:esp32-4848s040-combined]\nextends = env:esp32-4848s040-dos','[env:esp32-4848s040-combined]\nextends = env:esp32-4848s040-dos\nlib_deps =\n    ${env:esp32-4848s040-dos.lib_deps}\n    https://github.com/bitbank2/PNGdec.git#9a9c585fd39d148c5517597b02ce490e0fdb1bb4\n    https://github.com/bblanchon/ArduinoJson.git#v7.3.1')
p.write_text(s)
print("5.0A: detail-only catalog, 320x240 PNG + JSON, SD optional; dynamic engine IDs; no runtime changes")
