#!/usr/bin/env python3
"""PRISMA 3.1B: selected SCUMM game loading card; no runtime changes."""
from pathlib import Path
import hashlib,re,sys
src=Path(sys.argv[1])/"src"
p=src/"scumm_clean.cpp";s=p.read_text()
a=s.index('static bool scumm_start(Arduino_RGB_Display& display)')
b=s.index('\n}',a)+2
old=s[a:b]
assert old.count('display.fillScreen(BG);')==1
start=old.index('display.fillScreen(BG);')
end=old.index('display.flush(true);',start)+len('display.flush(true);')
assert 'CARGANDO' in old[start:end] and 'MONKEY ISLAND' in old[start:end],old[start:end]
card=r'''display.fillScreen(BG);
    const GameMeta* m=findGameMeta(prisma_selected_id());
    RetroUI::center(display,240,44,"PRISMA RETRO / 486",2,0x9cfa);
    display.drawRoundRect(18,92,444,286,8,0x5e9e);
    RetroUI::center(display,240,115,"CARGANDO...",3,0x5e9e);
    if(m){
        RetroUI::center(display,240,166,m->title1,strlen(m->title1)<=23?3:2,0xffff);
        if(m->title2[0])RetroUI::center(display,240,199,m->title2,strlen(m->title2)<=23?3:2,0xffff);
        char meta[64];snprintf(meta,sizeof(meta),"%s / %s",m->year,m->maker);
        RetroUI::center(display,240,243,meta,2,0x9cfa);
        display.drawFastHLine(42,275,396,0x5e9e);
        RetroUI::center(display,240,297,m->desc1,2,0xffff);
        RetroUI::center(display,240,323,m->desc2,2,0xffff);
    }else{
        RetroUI::center(display,240,185,prisma_selected_id(),2,0xffff);
    }
    RetroUI::center(display,240,412,"SCUMMVM / MICROSD",2,0x9cfa);
    display.flush(true);'''
new=old[:start]+card+old[end:]
assert s.count(old)==1
s=s.replace(old,new,1)
# Improve the two v7 descriptions; reuse the same catalog text on detail cards.
s=s.replace('{"ft","Full Throttle","","1995","LucasArts","Aventura SCUMM v7","Compatibilidad por validar."}', '{"ft","Full Throttle","","1995","LucasArts","Ben y su banda de moteros","en una aventura de carretera."}')
s=s.replace('{"dig","The Dig","","1995","LucasArts","Aventura SCUMM v7","Compatibilidad por validar."}', '{"dig","The Dig","","1995","LucasArts","Tres exploradores descubren","un mundo alienigena perdido."}')
assert 'Ben y su banda de moteros' in s and 'Tres exploradores descubren' in s
# Verify every catalog text fits the loading card at the selected font sizes.
for row in re.findall(r'\{"[^"]+","([^"]*)","([^"]*)","([^"]*)","([^"]*)","([^"]*)","([^"]*)"\}',s[s.index('static constexpr GameMeta gameMeta[]'):s.index('static const GameMeta* findGameMeta')]):
    t1,t2,year,maker,d1,d2=row
    for t in (t1,t2):assert len(t)*6*(3 if len(t)<=23 else 2)<=408,t
    assert len(year+" / "+maker)*12<=408
    for t in (d1,d2):assert len(t)*12<=408,t
p.write_text(s)
print("3.1B: selected title, year, developer and description during actual loading; no delay, progress simulation, or engine changes")
