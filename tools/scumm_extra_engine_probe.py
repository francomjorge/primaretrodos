#!/usr/bin/env python3
"""Compile/link compatibility probe only. Never expose a new engine to the launcher.
Baseline: 1.1B and byte-identical R58 renderer/backend.
Upstream engine source: ScummVM 2.2.0 commit 51bb9305a3c614d283bcab0eb735a47b4fae1e7c.
"""
from pathlib import Path
import re, shutil, subprocess, sys
root, upstream=map(lambda x:Path(x).resolve(),sys.argv[1:3])
engine=sys.argv[3]
assert engine in ("agos","sci","gob")
assert subprocess.check_output(["git","-C",str(upstream),"rev-parse","HEAD"],text=True).strip()=="51bb9305a3c614d283bcab0eb735a47b4fae1e7c"
native=root/"src/native/components"
origin=upstream/"engines"/engine
target=native/engine
assert not target.exists()
shutil.copytree(origin,target)
# Adapt only newly imported engine sources to the older, stripped MetaEngine
# ABI. Do not change shared virtual tables or the working SCUMM code.
for p in target.rglob("*.cpp"):
    text=p.read_text()
    changed=text.replace("getEngineId() const override","getEngineId() const")
    # This port deliberately restarts on exit; it does not support return-to-launcher.
    changed=changed.replace("(f == kSupportsReturnToLauncher) ||","").replace("(f == kSupportsReturnToLauncher)","false")
    if engine=="sci":
        changed=changed.replace("SciEngine::saveGameState(int slot, const Common::String &desc, bool isAutosave)","SciEngine::saveGameState(int slot, const Common::String &desc)")
    if changed!=text:p.write_text(changed)
if engine=="sci":
    p=target/"sci.h";s=p.read_text()
    old="saveGameState(int slot, const Common::String &desc, bool isAutosave = false) override;"
    assert s.count(old)==1
    p.write_text(s.replace(old,"saveGameState(int slot, const Common::String &desc) override;"))
# The engine's native save restrictions stay intact, especially SCI16.
# Do not force runtime saving for Dr. Brain when upstream forbids it.
# Exactly the upstream default object set, excluding optional AGOS2/SCI32.
mk=(origin/"module.mk").read_text().replace("\\\n"," ")
lines=mk.splitlines()
base=[l for l in lines if re.match(r"^MODULE_OBJS\s*:=",l)]
assert len(base)==1,base
objects=re.findall(r"[\w./-]+\.o\b",base[0])
assert len(objects)>20 and len(set(objects))==len(objects)
sources=[]
for obj in objects:
    p=Path(obj).with_suffix(".cpp")
    assert (target/p).is_file(),p
    sources.append((target/p).relative_to(root/"src").as_posix())
# Import missing video modules only for SCI/Gob; do not overwrite common code.
if engine in ("sci","gob"):
    video=native/"video"
    assert not video.exists()
    shutil.copytree(upstream/"video",video)
    needed=["video_decoder","coktel_decoder"]
    if engine=="sci":needed+=["avi_decoder","qt_decoder"]
    for name in needed:
        p=video/(name+".cpp");assert p.is_file()
        sources.append(p.relative_to(root/"src").as_posix())
    # A few shared declarations are absent in the cut-down port. Copy only
    # missing files, never replace existing headers, and compile their peers.
    for rel in ["common/unicode-bidi.h","graphics/larryScale.h","gui/saveload.h","image/codecs/indeo3.h"]:
        h=native/rel
        if not h.exists() and (upstream/rel).is_file():
            shutil.copy2(upstream/rel,h)
            cpp=Path(rel).with_suffix(".cpp")
            if (upstream/cpp).is_file() and not (native/cpp).exists():
                shutil.copy2(upstream/cpp,native/cpp)
                sources.append((native/cpp).relative_to(root/"src").as_posix())
    # Older include spelling in Gob is relative to the upstream root.
    for p in target.rglob("*.cpp"):
        t=p.read_text();u=t.replace('"engines/gob/video.h"','"gob/video.h"')
        if t!=u:p.write_text(u)
# Pin plugin registration in the linker so dead stripping cannot make a
# false-positive compile/link result. No callable UI entry or new game saves.
symbol="g_"+engine.upper()+"_getObject"
mangled="_Z"+str(len(symbol))+symbol+"v"
ini=root/"platformio.ini";s=ini.read_text()
anchor="    +<scumm_clean.cpp>\n"
assert s.count(anchor)==1
s=s.replace(anchor,anchor+"".join("    +<"+p+">\n" for p in sources),1)
anchor="-DENABLE_SCUMM_7_8 -fpermissive"
assert s.count(anchor)==1
s=s.replace(anchor,"-DENABLE_SCUMM_7_8 -DENABLE_"+engine.upper()+" -Wl,-u,"+mangled+" -fpermissive",1)
ini.write_text(s)
print("PROBE",engine,"objects",len(sources),"required factory",mangled)
# The stripped ESP32 port lacks some shared dependencies and older APIs may
# diverge. Do not copy replacement shared headers or backend files blindly.
# Report unavailable project-local include paths as a triage aid.
missing=set()
for p in target.rglob("*"):
    if p.suffix not in (".cpp",".h"):continue
    for name in re.findall(r'^\s*#\s*include\s+"([^"]+)"',p.read_text(errors="replace"),re.M):
        if not (native/name).is_file() and not (p.parent/name).is_file():
            missing.add(name)
print("PROBE missing quoted includes (including optional/conditional):",sorted(missing))
print("PROBE: no catalog exposure; no save-path changes; no private games")
