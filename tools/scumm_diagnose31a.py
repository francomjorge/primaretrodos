#!/usr/bin/env python3
"""PRISMA 3.1A diagnostic-only probe for indy3 and ft, based on stable 3.0."""
from pathlib import Path
import hashlib,sys,re
root=Path(sys.argv[1]);src=root/"src";native=src/"native/components"
def rep(s,a,b):
    assert s.count(a)==1,(a[:100],s.count(a))
    return s.replace(a,b,1)
protected=[src/n for n in ("nes_core.c","nes_core.h","dos_runtime.cpp","game_video.h","async_video.h")]
protected += [native/"backends/platform/esp32"/n for n in ("osystem-display.cpp","osystem-input.cpp","osystem-events.cpp","osystem-audio.cpp")]
hashes={p:hashlib.sha256(p.read_bytes()).hexdigest() for p in protected}
p=src/"scumm_clean.cpp";original=p.read_bytes()
p.write_bytes(original+r'''
#include <esp_attr.h>
#include <esp_system.h>
#include <esp_heap_caps.h>
#include <stdarg.h>
struct Prisma31Record {uint32_t magic,seq;char id[12],last[168];};
RTC_NOINIT_ATTR static Prisma31Record p31Record;
static bool p31Enabled=false;
static unsigned p31Resources=0;
extern "C" bool prisma31_enabled(){return p31Enabled;}
extern "C" void prisma31_boot(){
    esp_reset_reason_t why=esp_reset_reason();
    if(why!=ESP_RST_POWERON&&why!=ESP_RST_BROWNOUT&&p31Record.magic==0x50333141u)
        Serial.printf("P31 PREVIOUS reset=%d id=%.11s seq=%u last=%.167s\n",(int)why,p31Record.id,(unsigned)p31Record.seq,p31Record.last);
    memset(&p31Record,0,sizeof(p31Record));
}
extern "C" void prisma31_begin(const char* id){
    p31Enabled=id&&(!strcmp(id,"indy3")||!strcmp(id,"ft"));
    if(!p31Enabled)return;
    memset(&p31Record,0,sizeof(p31Record));
    p31Record.magic=0x50333141u;snprintf(p31Record.id,sizeof(p31Record.id),"%s",id);
    p31Resources=0;
}
extern "C" void prisma31_trace(bool resource,const char* fmt,...){
    if(!p31Enabled)return;
    // Limit verbose resource tracing: never log on every frame indefinitely.
    if(resource&&p31Resources++>=120)return;
    va_list ap;va_start(ap,fmt);vsnprintf(p31Record.last,sizeof(p31Record.last),fmt,ap);va_end(ap);
    p31Record.seq++;
    Serial.printf("P31 %s #%u %s | heap=%u largest=%u psram=%u stack=%u\n",
        p31Record.id,(unsigned)p31Record.seq,p31Record.last,
        (unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT),
        (unsigned)heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL|MALLOC_CAP_8BIT),
        (unsigned)ESP.getFreePsram(),(unsigned)uxTaskGetStackHighWaterMark(nullptr));
}
'''.encode())
assert p.read_bytes().startswith(original)
p=src/"main.cpp";s=p.read_text()
s=rep(s,"void setup(){",'extern "C" void prisma31_boot();\nvoid setup(){')
# Retained checkpoint is reported after the serial port is initialized.
s,n=re.subn(r'(Serial\.begin\(115200\);)',r'\1prisma31_boot();',s,count=1)
assert n==1
p.write_text(s)
decl='extern "C" void prisma31_trace(bool,const char*,...);\n'
def edit(path,pairs,extra=""):
    p=path;s=p.read_text()
    for a,b in pairs:s=rep(s,a,b)
    p.write_text(extra+decl+s)
edit(src/"native/main/main.cpp",[
('extern "C" int prisma_scumm_run() {','extern "C" int prisma_scumm_run() {\n  prisma31_begin(prisma_selected_id());\n  prisma31_trace(false,"launch begin");'),
('  g_system->initBackend();','  prisma31_trace(false,"backend init begin");\n  g_system->initBackend();\n  prisma31_trace(false,"backend init done");'),
('  Common::Error created=mEngine->createInstance(g_system, &engine);','  prisma31_trace(false,"createInstance begin");\n  Common::Error created=mEngine->createInstance(g_system, &engine);\n  prisma31_trace(false,"createInstance rc=%d detail=%.100s",(int)created.getCode(),created.getDesc().c_str());'),
('  Common::Error result = engine->run();','  prisma31_trace(false,"engine run begin");\n  Common::Error result = engine->run();\n  prisma31_trace(false,"engine run end rc=%d detail=%.100s",(int)result.getCode(),result.getDesc().c_str());')
], 'extern "C" void prisma31_begin(const char*);\n')
edit(native/"scumm/detection.cpp",[
('DetectorResult res(*(results.begin()));','DetectorResult res(*(results.begin()));\n\tprisma31_trace(false,"variant=%s extra=%s v=%d he=%d platform=%d features=%lx md5=%s candidates=%u",res.game.variant?res.game.variant:"",res.extra?res.extra:"",(int)res.game.version,(int)res.game.heversion,(int)res.game.platform,(unsigned long)res.game.features,res.md5.c_str(),(unsigned)results.size());')
])
edit(native/"scumm/scumm.cpp",[
('Common::Error ScummEngine::init() {','Common::Error ScummEngine::init() {\n\tprisma31_trace(false,"engine init v=%d size=%dx%d render=%d",(int)_game.version,(int)_screenWidth,(int)_screenHeight,(int)_renderMode);'),
('\t_outputPixelFormat = _system->getScreenFormat();\n\tsetupScumm();\n\treadIndexFile();','\t_outputPixelFormat = _system->getScreenFormat();\n\tprisma31_trace(false,"graphics ready; setupScumm begin");\n\tsetupScumm();\n\tprisma31_trace(false,"setupScumm done; readIndexFile begin");\n\treadIndexFile();\n\tprisma31_trace(false,"readIndexFile done");'),
('\tsetupMusic(_game.midi);','\tprisma31_trace(false,"setupMusic midi=%d",(int)_game.midi);\n\tsetupMusic(_game.midi);\n\tprisma31_trace(false,"setupMusic done");'),
('Common::Error ScummEngine::go() {','Common::Error ScummEngine::go() {\n\tprisma31_trace(false,"go begin");')
])
edit(native/"scumm/resource.cpp",[
('int ScummEngine::loadResource(ResType type, ResId idx) {','int ScummEngine::loadResource(ResType type, ResId idx) {\n\tprisma31_trace(true,"resource type=%d id=%d",(int)type,(int)idx);'),
('bool ScummEngine::openResourceFile(const Common::String &filename, byte encByte) {','bool ScummEngine::openResourceFile(const Common::String &filename, byte encByte) {\n\tprisma31_trace(true,"open resource %.100s enc=%u",filename.c_str(),(unsigned)encByte);'),
('void ScummEngine::askForDisk(const char *filename, int disknum) {','void ScummEngine::askForDisk(const char *filename, int disknum) {\n\tprisma31_trace(true,"missing file %.100s disk=%d",filename,disknum);')
])
edit(native/"scumm/insane/insane.cpp",[
('void Insane::readFileToMem(const char *name, byte **buf) {','void Insane::readFileToMem(const char *name, byte **buf) {\n\tprisma31_trace(true,"INSANE open %.100s",name);'),
('\tlen = in.size();\n\t*buf = (byte *)malloc(len);','\tlen = in.size();\n\tprisma31_trace(true,"INSANE allocate %.80s bytes=%u",name,(unsigned)len);\n\t*buf = (byte *)malloc(len);')
])
edit(native/"scumm/smush/smush_player.cpp",[
('void SmushPlayer::play(const char *filename, int32 speed, int32 offset, int32 startFrame) {','void SmushPlayer::play(const char *filename, int32 speed, int32 offset, int32 startFrame) {\n\tprisma31_trace(true,"SMUSH %.100s speed=%d frame=%d",filename,(int)speed,(int)startFrame);')
])
p=native/"backends/platform/esp32/osystem_gfx.cpp";s=p.read_text()
s=rep(s,'void OSystem_Esp32::initSize(uint width, uint height, const Graphics::PixelFormat *format) {','void OSystem_Esp32::initSize(uint width, uint height, const Graphics::PixelFormat *format) {\n    prisma31_trace(false,"initSize %ux%u bpp=%u",width,height,format?format->bytesPerPixel:1);')
p.write_text(decl+s)
# Preserve existing error output; mirror warning/error only for the two targets.
p=native/"backends/platform/esp32/osystem.cpp";s=p.read_text()
a=re.search(r'void OSystem_Esp32::logMessage\([^\n]*\)\s*\{',s)
assert a,a
assert "type" in a.group() and "msg" in a.group()
s=s[:a.end()]+'\n    if(msg&&(type==LogMessageType::kWarning||type==LogMessageType::kError))prisma31_trace(type==LogMessageType::kWarning,"native log %.130s",msg);'+s[a.end():]
p.write_text(decl+s)
for p,digest in hashes.items():assert hashlib.sha256(p.read_bytes()).hexdigest()==digest,p
print("3.1A: targeted startup/resource diagnostics only, protected NES/DOS/renderer source verified")
