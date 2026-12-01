#!/usr/bin/env python3
"""MOJO008: non-modal English 120px challenge-only PAD. Apply directly to 1.1B."""
from pathlib import Path
import sys
src=Path(sys.argv[1])/"src"
def rep(s,a,b):
    assert s.count(a)==1,(a[:120],s.count(a))
    return s.replace(a,b,1)
p=src/"scumm_clean.cpp";s=p.read_text()
anchor='extern "C" void prisma_present_indexed('
assert s.count(anchor)==1
# Leave the historical renderer body intact, dispatch separately in room 108.
s=rep(s,anchor,'static void prisma_present_r58(')
a='extern "C" void prisma_lcd_flush(){'
ui=r'''
// English labels from the original Mix n Mojo reference, 120px physical PAD.
// The game's live CLUT8 image stays entirely inside rows 0..359.
static constexpr int mojoTop=360;
static bool mojoRoom=false,mojoDirty=false,mojoCaptured=false,mojoPad=false;
static int mojoPressed=-1;
static unsigned mojoAidx=0,mojoBidx=0,mojoWidx=0,mojoN=0;
static char mojoDigits[5]={};
static int mojoQueue[5]={},mojoQn=0,mojoQi=0;
static uint32_t mojoNext=0,mojoSubmitted=0;
static constexpr uint8_t mojoValues[15][7][2]={
 {{27,12},{56,47},{12,45},{50,38},{32,29},{52,20},{58,55}},
 {{28,43},{56,16},{32,44},{19,12},{60,16},{29,51},{23,25}},
 {{16,16},{51,15},{58,35},{44,34},{22,38},{24,47},{22,17}},
 {{24,29},{46,22},{57,12},{16,19},{54,54},{37,47},{42,26}},
 {{27,48},{15,40},{12,13},{11,56},{33,50},{34,51},{49,34}},
 {{34,25},{26,18},{32,54},{26,20},{48,22},{21,44},{20,59}},
 {{37,22},{15,60},{53,50},{36,19},{60,36},{17,36},{42,57}},
 {{11,52},{45,51},{38,17},{44,30},{27,11},{60,41},{48,20}},
 {{11,41},{24,38},{60,24},{34,45},{28,22},{27,21},{14,22}},
 {{39,58},{32,48},{30,46},{15,52},{26,57},{47,34},{15,15}},
 {{16,22},{47,34},{26,17},{48,23},{30,16},{55,23},{19,21}},
 {{56,16},{38,44},{23,48},{50,39},{48,11},{57,13},{32,37}},
 {{30,47},{25,46},{17,23},{39,20},{42,50},{21,13},{42,21}},
 {{33,54},{14,12},{24,37},{25,31},{15,54},{50,47},{31,17}},
 {{18,36},{34,39},{28,31},{31,48},{26,12},{50,57},{11,48}}
};

static const char* const mojoA[]={
 "Dead Cats","Breath Mints","Sprinkles of MSG","Crab Scalps",
 "Globs of Bat Wax","Hair Balls","Coffee Cup w/Sugar Cubes","Deadly Toadstool",
 "Bushels of Okra","Sprigs of Poison Oak","Grave Digger's Socks",
 "Bloated Ticks","Man with Smelly Armpits","Duck Feet","Rhinoceros Toenails"};
static const char* const mojoB[]={
 "CC of Snake Sweat","Mugs of Grog","Used Hankies","Box of Voodoo Helper",
 "Spider Lungs","Pig Feet","Drops of Skunk Extract","Owl Pellets",
 "Wads of Pre-Chewed Gum","Gobs of Spit","Sharklips","Fishtails",
 "Squirts of Peg Leg Polish","Cheese Squigglies","Servings of Fruit Cocktail"};
static const char* const mojoW[]={"Worms","Gout","Scurvy","Warts","Trench Mouth","Tattoo Rash","Peg Leg Rot"};
extern "C" void prisma_mojo_room(bool active){
    if(active==mojoRoom)return;
    mojoRoom=active;mojoDirty=active;indexedValid=false;
    mojoCaptured=false;mojoPressed=-1;mojoPad=false;
    mojoN=mojoQn=mojoQi=0;mojoDigits[0]=0;mojoNext=mojoSubmitted=0;
    if(active)mojoAidx=mojoBidx=mojoWidx=0;
    prisma_diag_line(2,"SCUMM MOJO room108=%d PAD=120",int(active));
}
extern "C" bool prisma_mojo_active(){return mojoRoom;}
static void mojoButton(int x,int y,int w,int h,const char* label){
    lcd.fillRoundRect(x+1,y+1,w-2,h-2,3,0x2124);
    lcd.drawRoundRect(x+1,y+1,w-2,h-2,3,0x7bef);
    int size=int(strlen(label))*12<=w-6?2:1;
    lcd.setTextSize(size);lcd.setTextColor(0xffff);
    lcd.setCursor(x+(w-int(strlen(label))*6*size)/2,y+(h-8*size)/2);lcd.print(label);
}
static void drawMojo(){
    if(!mojoRoom)return;
    lcd.fillRect(0,mojoTop,480,120,0x0842);
    if(!mojoPad){
        char label[72];
        snprintf(label,sizeof(label),"1: %s >",mojoA[mojoAidx]);mojoButton(0,360,480,30,label);
        snprintf(label,sizeof(label),"2: %s >",mojoB[mojoBidx]);mojoButton(0,390,480,30,label);
        snprintf(label,sizeof(label),"WINDOW: %s >",mojoW[mojoWidx]);mojoButton(0,420,480,30,label);
        mojoButton(0,450,480,30,"ACCEPT");
    }else{
        const auto& v=mojoValues[(mojoBidx+15-mojoAidx)%15][mojoWidx];
        char label[40];snprintf(label,sizeof(label),"CODE %02u/%02u  %s",unsigned(v[0]),unsigned(v[1]),mojoDigits);
        RetroUI::text(lcd,6,364,label,2,0xffe0);
        static const char* const digit[]={"1","2","3","4","5","6","7","8","9","0"};
        for(int i=0;i<10;i++)mojoButton(i%5*96,384+i/5*32,96,32,digit[i]);
        mojoButton(0,448,120,32,"BACK");
        mojoButton(120,448,120,32,"DELETE");
        mojoButton(240,448,240,32,mojoSubmitted?"SENT - WAIT":mojoN==4?"DONE":"4 DIGITS");
    }
    mojoDirty=false;
}
static int mojoHit(){
    if(npoints!=1||points[0].y<mojoTop)return -1;
    const int x=points[0].x,y=points[0].y;
    if(x<0||x>=480||y>=480)return -1;
    if(!mojoPad)return 100+(y-mojoTop)/30;
    if(y<384)return -1;
    if(y<448){int i=(y-384)/32*5+x/96;return i==9?'0':'1'+i;}
    return x<120?104:x<240?105:106;
}
extern "C" bool prisma_mojo_touch(int count,bool mayStart){
    if(!mojoRoom)return false;
    if(mojoSubmitted&&uint32_t(millis()-mojoSubmitted)>=1800&&mojoQi==mojoQn){
        // A rejected recipe must never strand the player.
        mojoSubmitted=0;mojoPad=false;mojoN=0;mojoDigits[0]=0;mojoDirty=true;
    }
    if(count>=2){mojoCaptured=false;mojoPressed=-1;return false;}
    if(mojoCaptured){
        if(count==1){if(mojoHit()!=mojoPressed)mojoPressed=-1;return true;}
        if(count==0){
            const int k=mojoPressed;mojoCaptured=false;mojoPressed=-1;
            if(!mojoSubmitted){
                if(!mojoPad){
                    if(k==100)mojoAidx=(mojoAidx+1)%15;
                    if(k==101)mojoBidx=(mojoBidx+1)%15;
                    if(k==102)mojoWidx=(mojoWidx+1)%7;
                    if(k==103){mojoPad=true;mojoN=0;mojoDigits[0]=0;}
                }else{
                    if(k==104)mojoPad=false;
                    if(k==105&&mojoN)mojoDigits[--mojoN]=0;
                    if(k>='0'&&k<='9'&&mojoN<4){mojoDigits[mojoN++]=char(k);mojoDigits[mojoN]=0;}
                    if(k==106&&mojoN==4){
                        for(int i=0;i<4;i++)mojoQueue[i]=mojoDigits[i];
                        mojoQueue[4]=13;mojoQn=5;mojoQi=0;mojoNext=0;mojoSubmitted=millis();
                        prisma_diag_line(2,"SCUMM MOJO submit");
                    }
                }
                mojoDirty=true;
            }
            if(mojoDirty){drawMojo();lcd.flush(true);}
            return true;
        }
    }
    if(mayStart&&count==1&&npoints&&points[0].y>=mojoTop){
        mojoCaptured=true;mojoPressed=mojoHit();return true;
    }
    return false;
}
extern "C" int prisma_mojo_key(uint32_t now){
    if(!mojoRoom||mojoQi>=mojoQn||(mojoNext&&int32_t(now-mojoNext)<0))return 0;
    mojoNext=now+180;return mojoQueue[mojoQi++];
}
extern "C" void prisma_present_indexed(const uint8_t* pixels,int w,int h,
    const uint16_t* palette,const uint8_t* mouse,int cx,int cy,int cw,int ch,
    uint32_t key,const uint16_t* cursorPalette){
    if(!mojoRoom){prisma_present_r58(pixels,w,h,palette,mouse,cx,cy,cw,ch,key,cursorPalette);return;}
    if(!pixels||!palette||!cursorPalette||w<1||w>320||h<1||h>240)return;
    uint16_t* fb=lcd.getFramebuffer();if(!fb)return;
    frameW=w;frameH=h;
    uint16_t row[480],pal[256],cp[256];
    for(int i=0;i<256;i++){pal[i]=__builtin_bswap16(palette[i]);cp[i]=__builtin_bswap16(cursorPalette[i]);}
    bool changed=false;int prior=-1;
    for(int y=0;y<mojoTop;y++){
        int sy=y*h/mojoTop;
        if(sy!=prior){
            prior=sy;
            for(int x=0;x<480;x++){
                int sx=x*w/480;uint16_t color=pal[pixels[sy*w+sx]];
                if(mouse&&cw>0&&ch>0&&cw<=320&&ch<=240&&sx>=cx&&sx<cx+cw&&sy>=cy&&sy<cy+ch){
                    uint8_t v=mouse[(sy-cy)*cw+sx-cx];if(v!=key)color=cp[v];
                }
                row[x]=color;
            }
        }
        uint16_t* dest=fb+y*480;
        if(memcmp(dest,row,sizeof(row))){memcpy(dest,row,sizeof(row));changed=true;}
    }
    if(mojoDirty){drawMojo();changed=true;}
    if(changed)lcd.flush(true);
    indexedValid=false;
}
'''
s=rep(s,a,ui+"\n"+a)
# Touch mapping uses the same 480x360 viewport only during the challenge.
a='const int px=points[0].x,py=points[0].y;'
s=rep(s,a,a+r'''
        if(mojoRoom){x0=0;y0=0;w=480;h=mojoTop;}
''')
p.write_text(s)
p=src/"native/components/scumm/room.cpp";s=p.read_text()
a='// Hint the backend about the virtual keyboard during copy protection screens\n\tif (_game.id == GID_MONKEY2) {'
s='extern "C" void prisma_mojo_room(bool);\n'+rep(s,a,a+'\n\t\tprisma_mojo_room(room == 108);')
p.write_text(s)
p=src/"native/components/backends/platform/esp32/osystem-events.cpp";s=p.read_text()
a='extern "C" void prisma_visual_menu();'
s=rep(s,a,a+r'''
extern "C" bool prisma_mojo_active();
extern "C" bool prisma_mojo_touch(int,bool);
extern "C" int prisma_mojo_key(uint32_t);
''')
a='    const uint32_t now=getMillis();'
s=rep(s,a,a+r'''
    if(const int c=prisma_mojo_key(now)){
        Common::Event k;
        k.kbd=Common::KeyState(c==13?Common::KEYCODE_RETURN:static_cast<Common::KeyCode>(c),c);
        k.type=Common::EVENT_KEYDOWN;_eventQueue.push(k);
        k.type=Common::EVENT_KEYUP;_eventQueue.push(k);
        event=_eventQueue.pop();return true;
    }
''')
a='    const int count=prismaTouch(x,y,down);'
s=rep(s,a,a+'\n    if(prisma_mojo_touch(count,!contact&&!multiPeak))return false;')
# Avoid opening another overlay over protection. All normal gestures outside room unchanged.
a='            if(peak==4){'
s=rep(s,a,'            if(prisma_mojo_active()){return false;}\n'+a)
p.write_text(s)
assert 360+120==480
print("MOJO008: room108 live game 480x360 + persistent English PAD 480x120; no blocking modal")
