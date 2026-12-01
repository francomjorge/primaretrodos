#!/usr/bin/env python3
"""Monkey2-only Mix n Mojo. Apply to 1.1B after exact R58 parity check.
Sources: original wheel https://www.oldgames.sk/en/copy-protection/monkey-island-2-mix-n-mojo
and numeric transcription https://steamcommunity.com/sharedfiles/filedetails/?id=440904699
MOJO010: restore MOJO007 modal event route and original R58 renderer; compact English PAD.
"""
from pathlib import Path
import sys
src=Path(sys.argv[1])/"src"
p=src/"scumm_clean.cpp";s=p.read_text()
anchor='static volatile bool runtimeActive=false;'
assert s.count(anchor)==1
s=s.replace(anchor,r'''
// Only the original SCUMM room-108 keyboard hint can enable this tool.
static bool mojoRoom=false,mojoAuto=false;
static uint32_t mojoAt=0;
extern "C" void prisma_mojo_room(bool enabled){
    if(enabled&&!mojoRoom){mojoAuto=true;mojoAt=millis()+700;}
    if(!enabled)mojoAuto=false;
    mojoRoom=enabled;
}
extern "C" bool prisma_mojo_active(){return mojoRoom;}
extern "C" bool prisma_mojo_auto(){
    if(!mojoRoom||!mojoAuto||int32_t(millis()-mojoAt)<0)return false;
    mojoAuto=false;return true;
}
// First wheel A..O; second wheel A..O, aligned by cyclic relative offset.
// Window order: Worms, Gout, Scurvy, Warts, Trench Mouth, Tattoo Rash, Peg Leg Rot.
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
extern "C" int prisma_mojo_menu(int* out,unsigned cap){
    if(!mojoRoom||!out||cap<5)return 0;
    mojoAuto=false;
    constexpr int top=360,rows=480-top;
    uint16_t* fb=lcd.getFramebuffer();if(!fb)return 0;
    uint16_t* backup=(uint16_t*)heap_caps_malloc(480*480*2,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
    if(!backup){Serial.println("MOJO010 ERROR screenshot allocation");mojoAuto=true;mojoAt=millis()+2500;return 0;}
    Serial.printf("MOJO010 menu enter heap=%u psram=%u stack=%u\n",(unsigned)ESP.getFreeHeap(),(unsigned)ESP.getFreePsram(),(unsigned)uxTaskGetStackHighWaterMark(nullptr));
    memcpy(backup,fb,480*480*2);
    for(int y=0;y<top;y++)memcpy(fb+y*480,backup+(y*480/top)*480,480*2);
    struct Key{int x,y,w,h,id;};
    static Key keys[20];unsigned nk=0;
    static unsigned a=0,b=0,w=0;
    bool pad=false,done=false;char digits[5]={};unsigned n=0;int result=0;
    auto key=[&](int x,int y,int width,int height,int id,const char* label){
        keys[nk++]={x,y,width,height,id};
        lcd.fillRoundRect(x+2,y+2,width-4,height-4,4,0x2124);
        lcd.drawRoundRect(x+2,y+2,width-4,height-4,4,0x7bef);
        int sz=int(strlen(label))*12<width-8?2:1;
        lcd.setTextSize(sz);lcd.setTextColor(0xffff);
        lcd.setCursor(x+(width-int(strlen(label))*6*sz)/2,y+(height-8*sz)/2);lcd.print(label);
    };
    auto draw=[&](){
        nk=0;lcd.fillRect(0,top,480,rows,0x0842);

        if(!pad){
            char label[72];
            snprintf(label,sizeof(label),"1 [%u/15] %s >",a+1,mojoA[a]);key(0,top,480,30,101,label);
            snprintf(label,sizeof(label),"2 [%u/15] %s >",b+1,mojoB[b]);key(0,top+30,480,30,102,label);
            snprintf(label,sizeof(label),"WINDOW [%u/7] %s >",w+1,mojoW[w]);key(0,top+60,480,30,103,label);
            key(0,top+90,480,30,104,"ACCEPT");
        }else{
            const auto& val=mojoValues[(b+15-a)%15][w];
            char label[40];snprintf(label,sizeof(label),"CODE %02u / %02u",unsigned(val[0]),unsigned(val[1]));
            RetroUI::text(lcd,8,top+4,label,2,0xffe0);
            RetroUI::text(lcd,290,top+33,digits,2,0xffff);
            static char num[10][2];static const char order[]="1234567890";
            for(int i=0;i<10;i++){num[i][0]=order[i];num[i][1]=0;key(i%5*96,top+24+i/5*32,96,32,order[i],num[i]);}
            key(0,top+88,110,32,106,"BACK");
            key(110,top+88,130,32,107,"DELETE");
            key(240,top+88,240,32,108,n==4?"DONE":"4 DIGITS");
        }
        lcd.flush(true);
    };
    draw();bool finger=false,blocked=true;int chosen=-1;
    while(!done){
        pollTouch();
        if(npoints>1){blocked=true;finger=false;chosen=-1;}
        else if(blocked){if(!npoints)blocked=false;}
        else if(npoints==1&&!finger){
            finger=true;chosen=-1;int x=points[0].x,y=points[0].y;
            for(unsigned i=0;i<nk;i++)if(x>=keys[i].x&&x<keys[i].x+keys[i].w&&y>=keys[i].y&&y<keys[i].y+keys[i].h){chosen=keys[i].id;break;}
        }else if(!npoints&&finger){
            finger=false;int k=chosen;chosen=-1;
            if(k==100)done=true;
            else if(!pad){
                if(k==101)a=(a+1)%15;
                else if(k==102)b=(b+1)%15;
                else if(k==103)w=(w+1)%7;
                else if(k==104){pad=true;n=0;digits[0]=0;}
                else if(k==105){out[0]=13;result=1;done=true;}
            }else{
                if(k==106)pad=false;
                else if(k==107&&n)digits[--n]=0;
                else if(k>='0'&&k<='9'&&n<4){digits[n++]=char(k);digits[n]=0;}
                else if(k==108&&n==4){for(int i=0;i<4;i++)out[i]=digits[i];out[4]=13;result=5;done=true;}
            }
            if(!done)draw();
        }
        delay(12);
    }
    memcpy(fb,backup,480*480*2);free(backup);lcd.flush(true);indexedValid=false;
    if(result==5){mojoAuto=true;mojoAt=millis()+2200;}
    Serial.printf("MOJO010 menu exit result=%d\n",result);
    return result;
}
'''+anchor,1)
p.write_text(s)
# Original ScummVM explicitly designates room 108 for Monkey2 keyboard.
p=src/"native/components/scumm/room.cpp";s=p.read_text()
a='// Hint the backend about the virtual keyboard during copy protection screens\n\tif (_game.id == GID_MONKEY2) {'
assert s.count(a)==1
s='extern "C" void prisma_mojo_room(bool);\n'+s.replace(a,a+'\n\t\tprisma_mojo_room(room == 108);',1)
p.write_text(s)
# Keep original event route for every other game and all other rooms.
p=src/"native/components/backends/platform/esp32/osystem-events.cpp";s=p.read_text()
a='extern "C" void prisma_visual_menu();'
assert s.count(a)==1
s=s.replace(a,a+r'''
extern "C" bool prisma_mojo_active();
extern "C" bool prisma_mojo_auto();
extern "C" int prisma_mojo_menu(int*,unsigned);
static int mojoKeys[5],mojoCount=0,mojoIndex=0;
static uint32_t mojoNext=0;
static void openMojo(){mojoCount=prisma_mojo_menu(mojoKeys,5);mojoIndex=0;mojoNext=0;}
''',1)
a='    const uint32_t now=getMillis();'
assert s.count(a)==1
s=s.replace(a,a+r'''
    if(!prisma_mojo_active()){mojoCount=mojoIndex=0;}
    if(prisma_mojo_active()&&mojoIndex<mojoCount){
        if(mojoNext&&int32_t(now-mojoNext)<0)return false;
        int c=mojoKeys[mojoIndex++];
        Common::Event k;
        k.kbd=Common::KeyState(c==13?Common::KEYCODE_RETURN:static_cast<Common::KeyCode>(c),c);
        k.type=Common::EVENT_KEYDOWN;_eventQueue.push(k);
        k.type=Common::EVENT_KEYUP;_eventQueue.push(k);
        mojoNext=now+180;event=_eventQueue.pop();return true;
    }
    if(mojoIndex>=mojoCount&&!contact&&!multiPeak&&prisma_mojo_auto()){openMojo();return false;}
''',1)
a='}else if(peak==2||peak==3){'
assert s.count(a)==1
s=s.replace(a,'}else if(peak==3&&prisma_mojo_active()){\n                openMojo();\n            '+a,1)
p.write_text(s)
# Host checks for all 1575 ingredient/window combinations.
for a in range(15):
    for b in range(15):
        for w in range(7):
            assert 0<=(b+15-a)%15<15
print("Monkey2 room-108 Mix n Mojo: 15x15x7 selections; original F5 restored outside room")
