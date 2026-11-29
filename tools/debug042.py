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
s=rep(s,' append(buf);if(!periodic||matches(live,buf))Serial.print(buf);',' append(buf);debug042Log(buf);if(!periodic||(!debug042Enabled()&&matches(live,buf)))Serial.print(buf);')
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
s=rep(s,'   if(bootPhase||loadingGame||folderBootPending||folderGamePending||folderCdPending)logGuestText();','   if(debug042Enabled()||bootPhase||loadingGame||folderBootPending||folderGamePending||folderCdPending)logGuestText();')
p.write_text(s)
p=src/"folder_disk027.h";s=p.read_text()
s=re.sub(r'Serial\.printf\("((?:SC0[0-9]+ )[^\n"]*)"',r'debug042Serialf("\1"',s)
s=re.sub(r'Serial\.println\("((?:SC0[0-9]+ )[^\n"]*)"\)',r'debug042SerialLine("\1")',s)
# SC043: instrument the generated adapter, keeping the host-tested semantics.
# Log every rejection with the original path and actual limit.
def fdrep(a,b):
    global s
    s=rep(s,a,b)
fdrep('   if(depth>6)return false;', '   if(depth>6){debug042Logf("SC043 FS ERROR depth=%u max=6 path=%s",depth,nodes[parent].path);return false;}')
fdrep('   if(!d)return false;', '   if(!d){debug042Logf("SC043 FS ERROR opendir errno=%d path=%s",errno,nodes[parent].path);return false;}')
fdrep('     if(count>=maxNodes){ok=false;break;}', '     if(count>=maxNodes){debug042Logf("SC043 FS ERROR node limit=%u parent=%s next=%s",maxNodes,nodes[parent].path,name);ok=false;break;}')
fdrep('     if(!shortName(name,n.name)){debug042Serialf("SC027 unsupported DOS 8.3 name: %s\\n",name);ok=false;break;}', '     if(!shortName(name,n.name)){debug042Logf("SC043 FS ERROR 8.3 parent=%s name=%s",nodes[parent].path,name);debug042Serialf("SC027 unsupported DOS 8.3 name: %s\\n",name);ok=false;break;}')
fdrep('     for(unsigned i=1;i<count;i++)if(nodes[i].parent==parent&&!memcmp(nodes[i].name,n.name,11)){ok=false;break;}','     for(unsigned i=1;i<count;i++)if(nodes[i].parent==parent&&!memcmp(nodes[i].name,n.name,11)){debug042Logf("SC043 FS ERROR duplicate short name parent=%s existing=%s next=%s",nodes[parent].path,nodes[i].path,name);ok=false;break;}')
fdrep('     if(len<0||len>=int(sizeof(n.path))||stat(n.path,&st)!=0){ok=false;break;}', '     if(len<0||len>=int(sizeof(n.path))||stat(n.path,&st)!=0){debug042Logf("SC043 FS ERROR stat/path len=%d errno=%d parent=%s name=%s",len,errno,nodes[parent].path,name);ok=false;break;}')
fdrep('     if(!S_ISREG(st.st_mode)&&!S_ISDIR(st.st_mode)){ok=false;break;}','     if(!S_ISREG(st.st_mode)&&!S_ISDIR(st.st_mode)){debug042Logf("SC043 FS ERROR type=%u path=%s",(unsigned)st.st_mode,n.path);ok=false;break;}')
fdrep('     if(st.st_size<0||uint64_t(st.st_size)>uint64_t(clusters)*spc*512){ok=false;break;}','     if(st.st_size<0||uint64_t(st.st_size)>uint64_t(clusters)*spc*512){debug042Logf("SC043 FS ERROR file size=%lld capacity=%llu path=%s",(long long)st.st_size,(unsigned long long)clusters*spc*512,n.path);ok=false;break;}')
fdrep('     if((count&15)==0)delay(1);','     if((count&15)==0){delay(1);if(debug042Enabled())debug042Flush();}')
fdrep('     unsigned id=count++;','     unsigned id=count++;\n     debug042Logf("SC043 FS NODE id=%u depth=%u dir=%d bytes=%u path=%s",id,depth,n.dir,n.bytes,n.path);')
fdrep('   if(!nodes||!fat||!owner||strlen(path)>=sizeof(nodes[0].path))return;','   debug042Logf("SC043 FS BEGIN path=%s max_nodes=%u max_depth=6 capacity=%llu",path,maxNodes,(unsigned long long)clusters*spc*512);\n   if(!nodes||!fat||!owner||strlen(path)>=sizeof(nodes[0].path)){debug042Logf("SC043 FS ERROR allocation/path nodes=%d fat=%d owner=%d len=%u heap=%u psram=%u",!!nodes,!!fat,!!owner,(unsigned)strlen(path),ESP.getFreeHeap(),ESP.getFreePsram());return;}')
fdrep('   if(!walk(0,0)||!nodes[0].children)return;', '   if(!walk(0,0)||!nodes[0].children){debug042Logf("SC043 FS ERROR walk/empty count=%u children=%u path=%s",count,nodes[0].children,path);return;}')
fdrep('     if(next+blocks>clusters+2)return;', '     if(next+blocks>clusters+2){debug042Logf("SC043 FS ERROR capacity used_clusters=%u requested=%u max=%u path=%s",next-2,blocks,clusters,n.path);return;}\n     if(n.dir)debug042Logf("SC043 FS directory children=%u path=%s",n.children,n.path);')
fdrep('   if(stat(path,&st)!=0)return errno==ENOENT;', '   if(stat(path,&st)!=0){int e=errno;debug042Logf("SC043 PROFILE absent/stat errno=%d path=%s",e,path);return e==ENOENT;}')
fdrep('   if(!S_ISREG(st.st_mode)||st.st_size<1||st.st_size>1024)return false;', '   if(!S_ISREG(st.st_mode)||st.st_size<1||st.st_size>1024){debug042Logf("SC043 PROFILE ERROR type=%u size=%lld path=%s",(unsigned)st.st_mode,(long long)st.st_size,path);return false;}')
fdrep('   FILE* f=fopen(path,"rb");if(!f)return false;', '   FILE* f=fopen(path,"rb");if(!f){debug042Logf("SC043 PROFILE ERROR open errno=%d path=%s",errno,path);return false;}')
fdrep('   if(got!=size_t(st.st_size)||memchr(buf,0,got))return false;', '   if(got!=size_t(st.st_size)||memchr(buf,0,got)){debug042Logf("SC043 PROFILE ERROR read/binary got=%u expected=%lld",unsigned(got),(long long)st.st_size);return false;}')
fdrep('       size_t len=strlen(value);if(!len||len>=sizeof(exec))return false;', '       size_t len=strlen(value);if(!len||len>=sizeof(exec)){debug042Logf("SC043 PROFILE ERROR EXEC length=%u",unsigned(len));return false;}')
fdrep("         if(!((c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-'||c=='~'||c=='.'||c=='\\\\'))return false;", "         if(!((c>='A'&&c<='Z')||(c>='0'&&c<='9')||c=='_'||c=='-'||c=='~'||c=='.'||c=='\\\\')){debug042Logf(\"SC043 PROFILE ERROR EXEC character=%u offset=%u\",(unsigned char)c,i);return false;}")
fdrep('       else return false;\n       hasControl=true;', '       else{debug042Logf("SC043 PROFILE ERROR CONTROLS=%s",value);return false;}\n       hasControl=true;')
fdrep('       else return false;\n       hasEmulator=true;', '       else{debug042Logf("SC043 PROFILE ERROR EMULATOR=%s",value);return false;}\n       hasEmulator=true;')
fdrep('     }else return false;\n   }\n   debug042Serialf("SC038 EMULATOR=', '     }else{debug042Logf("SC043 PROFILE ERROR unknown/duplicate key %.32s",line);return false;}\n   }\n   debug042Logf("SC043 PROFILE EXEC=%s controls=%s emulator=%s",exec[0]?exec:"AUTO",carmen?"CARMEN":pad?"PAD":"MOUSE",classic071?"CLASSIC071":"CURRENT");\n   debug042Serialf("SC038 EMULATOR=')
fdrep('   return false;\n }\n int overlayFind', '   debug042Logf("SC043 PROFILE ERROR executable not found EXEC=%s candidates=%u",exec,choiceCount);return false;\n }\n int overlayFind')
fdrep('     if(nodes[i].bytes>budget-size)return false;', '     if(nodes[i].bytes>budget-size){debug042Logf("SC043 PRELOAD skipped budget=%u accumulated=%u next=%u path=%s",budget,size,nodes[i].bytes,nodes[i].path);return false;}')
fdrep('   if(!data)return false;', '   if(!data){debug042Logf("SC043 PRELOAD ERROR allocation=%u psram=%u",size,ESP.getFreePsram());return false;}')
fdrep('     if(!f){free(data);return false;}', '     if(!f){debug042Logf("SC043 PRELOAD ERROR open errno=%d path=%s",errno,nodes[i].path);free(data);return false;}')
fdrep('       if(fread(data+residentOffsets[i]+done,1,n,f)!=n){fclose(f);free(data);return false;}', '       if(fread(data+residentOffsets[i]+done,1,n,f)!=n){debug042Logf("SC043 PRELOAD ERROR read offset=%u length=%u path=%s",done,n,nodes[i].path);fclose(f);free(data);return false;}')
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
p.write_text(s.replace("SC041-DOS","SC043-DOS"))
p=src/"retro_ui.h";p.write_text(p.read_text().replace("SC041","SC043"))
print("SC042: DOS metrics, console startup and errors, SCUMM metrics, launch and reset records")
