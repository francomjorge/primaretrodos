#!/usr/bin/env python3
"""SC042: tap existing diagnostics; preserve runtime behavior and SD assets."""
from pathlib import Path
import re,shutil,sys
root=Path(sys.argv[1]);src=root/"src";tools=Path(__file__).parent
shutil.copyfile(tools/"debug042.h",src/"debug042.h")
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
p=src/"prisma_diag.cpp";s=p.read_text()
s='#include "debug042.h"\n'+s
s=rep(s,' append(buf);if(!periodic||matches(live,buf))Serial.print(buf);',' append(buf);debug042Log(buf);if(!periodic||matches(live,buf))Serial.print(buf);')
s=rep(s,' diag_logf(false,"PRISMA BOOT 065 reset=%d cpu_mhz=%u\\n",',r''' if(debug042Enabled()&&reason!=ESP_RST_POWERON&&reason!=ESP_RST_BROWNOUT&&history.count){
   debug042Logf("RETAINED DOS HISTORY reset=%d entries=%u",(int)reason,history.count);
   for(unsigned i=0;i<history.count;i++){
     const Entry &e=history.entries[(history.next+N-history.count+i)%N];
     debug042Logf("PREVIOUS ms=%lu %s",(unsigned long)e.ms,e.text);
   }
 }
 diag_logf(false,"PRISMA BOOT 065 reset=%d cpu_mhz=%u\n",''')
p.write_text(s+"\n"+(tools/"debug042.inc").read_text())
p=src/"dos_runtime.cpp";s=p.read_text()
s='#include "debug042.h"\n'+s
# Capture existing serial-only startup, guest text, and launch results.
s=re.sub(r'Serial\.printf\("((?:SC0[0-9]+ |DOS TEXT |DOS ENTRY |DOS VM |DOS LAUNCH )[^\n"]*)"',r'debug042Serialf("\1"',s)
s=re.sub(r'Serial\.println\("((?:SC0[0-9]+ |DOS VM |DOS TOUCH LAUNCHER|DOS command rejected)[^\n"]*)"\)',r'debug042SerialLine("\1")',s)
s=rep(s,'static void fail(const char *msg){Serial.println(msg);','static void fail(const char *msg){debug042Logf("DOS ERROR %s",msg);Serial.println(msg);')
p.write_text(s)
p=src/"folder_disk027.h";s=p.read_text()
s=re.sub(r'Serial\.printf\("((?:SC0[0-9]+ )[^\n"]*)"',r'debug042Serialf("\1"',s)
s=re.sub(r'Serial\.println\("((?:SC0[0-9]+ )[^\n"]*)"\)',r'debug042SerialLine("\1")',s)
p.write_text(s)
p=src/"main.cpp";s=p.read_text()
s='#include "debug042.h"\n'+s
s=rep(s,'scDiagInit();diag_begin();dos_report_reset();','debug042Init();scDiagInit();diag_begin();dos_report_reset();')
s=rep(s,'    scTestRecord(kind,buf);','    debug042Log(buf);\n    scTestRecord(kind,buf);')
s=rep(s,'    previousPhase=diag.phase;','    previousPhase=diag.phase;\n    if(debug042Enabled()){debug042Logf("SCUMM previous phase=%u seq=%u reset=%u",previousPhase,diag.seq,bootReset);if(diag.gfx[0])debug042Log(diag.gfx);if(diag.cpu[0])debug042Log(diag.cpu);if(diag.event[0])debug042Log(diag.event);if(diag.profile[0])debug042Log(diag.profile);}')
s=rep(s,'void loop(){\n  if(!dosActive&&!runtimeActive)adminNetworkTick();','void loop(){\n  debug042Flush();\n  if(!dosActive&&!runtimeActive)adminNetworkTick();')
s=rep(s,'    adminNetworkStop(false);\n    menuCanvas.release();\n    dosActive=dos_start_image(lcd,path);','    debug042Logf("LAUNCH DOS path=%s heap=%u psram=%u",path,ESP.getFreeHeap(),ESP.getFreePsram());\n    debug042Flush(true);\n    adminNetworkStop(false);\n    menuCanvas.release();\n    dosActive=dos_start_image(lcd,path);\n    debug042Logf("DOS startup result=%d",dosActive);debug042Flush(true);')
s=rep(s,'              adminNetworkStop(false);menuCanvas.release();scumm_start(lcd);','              debug042Logf("LAUNCH SCUMMVM id=%s heap=%u psram=%u",prisma_selected_id(),ESP.getFreeHeap(),ESP.getFreePsram());debug042Flush(true);\n              adminNetworkStop(false);menuCanvas.release();scumm_start(lcd);')
s=s.replace('ESP.restart();','{debug042Flush(true);ESP.restart();}')
p.write_text(s.replace("SC041-DOS","SC042-DOS"))
p=src/"retro_ui.h";p.write_text(p.read_text().replace("SC041","SC042"))
print("SC042: DOS metrics, console startup and errors, SCUMM metrics, launch and reset records")
