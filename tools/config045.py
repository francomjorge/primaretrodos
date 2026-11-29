#!/usr/bin/env python3
from pathlib import Path
import sys
src=Path(sys.argv[1])/"src"
p=src/"main.cpp";s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a,s.count(a))
    s=s.replace(a,b,1)
rep('static void homeUI(){','static bool config045=false,confirm045=false;\nstatic void configUI045(const char* msg=nullptr);\nstatic void homeUI(){\n    config045=false;confirm045=false;')
rep('    RetroUI::button(d,12,418,220,48,"ADMIN SD",RetroUI::themes[0]);\n    RetroUI::button(d,248,418,220,48,adminSessionOff()?"WIFI OFF":"WIFI APAGAR",RetroUI::themes[0]);','    RetroUI::button(d,56,418,368,48,"CONFIGURACION",RetroUI::themes[0]);')
rep('#include "auto044b.h"\nvoid loop(){',r'''#include "auto044b.h"
static void configUI045(const char* msg){
    config045=true;confirm045=false;
    auto& d=ui();const auto& t=RetroUI::themes[0];
    d.fillScreen(BG);
    RetroUI::center(d,240,24,"CONFIGURACION",3,0xffff);
    RetroUI::button(d,24,76,432,54,"ADMIN SD",t);
    RetroUI::button(d,24,140,432,54,adminSessionOff()?"WIFI ENCENDER":"WIFI APAGAR",t);
    RetroUI::button(d,24,204,432,54,"CORRER TESTS COMPLETOS",t);
    RetroUI::button(d,24,268,432,54,"APAGAR",t);
    RetroUI::button(d,24,332,432,54,"VOLVER",t);
    RetroUI::center(d,240,410,msg?msg:!autoUploadConfigured()?"SUBIDA NO CONFIGURADA":arun[0]&&!autoUploadDone(arun)?"SUBIDA PENDIENTE":"DIAGNOSTICOS GITHUB",1,0x9cfa);
    showUI();
}
static void powerUI045(){
    confirm045=true;
    auto& d=ui();const auto& t=RetroUI::themes[0];
    d.fillScreen(BG);
    RetroUI::center(d,240,130,"SUSPENDER EQUIPO?",2,0xffff);
    RetroUI::center(d,240,170,"Reencender con RESET o alimentacion",1,0x9cfa);
    RetroUI::button(d,24,240,432,60,"CONFIRMAR",t);
    RetroUI::button(d,24,320,432,60,"CANCELAR",t);
    showUI();
}
void loop(){''')
rep('          if(hit(p,12,418,220,48))adminStart();\n          else if(hit(p,248,418,220,48)){adminNetworkStop(true);homeUI();}',r'''          if(config045){
              if(confirm045){
                  if(hit(p,24,240,432,60)){
                      debug042Flush(true);adminNetworkStop(true);
                      pinMode(38,OUTPUT);digitalWrite(38,LOW);
                      esp_deep_sleep_start();
                  }else if(hit(p,24,320,432,60))configUI045();
              }else if(hit(p,24,76,432,54)){adminOffMagic=0;adminStart();}
              else if(hit(p,24,140,432,54)){
                  if(adminSessionOff()){adminOffMagic=0;adminNetworkStart();}
                  else adminNetworkStop(true);
                  configUI045();
              }else if(hit(p,24,204,432,54)){
                  if(!autoUploadConfigured())configUI045("SUBIDA NO CONFIGURADA");
                  else if(arun[0]&&aphase=='F'&&!autoUploadDone(arun)){aRetry();configUI045("REINTENTANDO SUBIDA PENDIENTE");}
                  else if(aStart(AUTO_SECONDS)){config045=false;homeUI();}
                  else configUI045("NO SE PUDO INICIAR TEST");
              }else if(hit(p,24,268,432,54))powerUI045();
              else if(hit(p,24,332,432,54))homeUI();
          }else if(hit(p,56,418,368,48))configUI045();''')
s='#include <esp_sleep.h>\n'+s
p.write_text(s.replace("SC044D-DOS","SC045-DOS"))
p=src/"retro_ui.h";p.write_text(p.read_text().replace("SC044D","SC045"))
print("SC045 configuration menu and direct automatic tests")
