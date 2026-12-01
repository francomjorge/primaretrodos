#!/usr/bin/env python3
"""ScummVM touch tools available even when a game does not accept F5.
Apply AFTER 1.1B R58 parity check. No indexed renderer, game data or save changes.
"""
from pathlib import Path
import sys
root=Path(sys.argv[1]);src=root/"src"
p=src/"scumm_clean.cpp";s=p.read_text()
anchor='static volatile bool runtimeActive=false;'
assert s.count(anchor)==1
s=s.replace(anchor,r'''
// Modal input uses the same framebuffer/engine task as the existing F5 panel.
extern "C" const char* prisma_selected_id();
extern "C" int prisma_input_menu(int* out,unsigned cap){
    constexpr int top=280,rows=480-top;
    if(!out||cap<2)return 0;
    uint16_t* fb=lcd.getFramebuffer();
    if(!fb)return 0;
    uint16_t* backup=(uint16_t*)heap_caps_malloc(480*rows*2,MALLOC_CAP_SPIRAM|MALLOC_CAP_8BIT);
    if(!backup)return 0;
    memcpy(backup,fb+top*480,480*rows*2);
    struct Key {int x,y,w,h,id;};
    Key keys[32];unsigned nk=0,n=0;
    char buf[25]={};bool done=false;int result=0;
    const bool monkey2=!strcmp(prisma_selected_id(),"monkey2");
    const bool monkey1=!strcmp(prisma_selected_id(),"monkey");
    auto key=[&](int x,int y,int w,int h,int id,const char* label){
        keys[nk++]={x,y,w,h,id};
        lcd.fillRoundRect(x+2,y+2,w-4,h-4,4,0x2124);
        lcd.drawRoundRect(x+2,y+2,w-4,h-4,4,0x7bef);
        int sz=(int(strlen(label))*12<w-6)?2:1;
        lcd.setTextSize(sz);lcd.setTextColor(0xffff);
        lcd.setCursor(x+(w-int(strlen(label))*6*sz)/2,y+(h-8*sz)/2);lcd.print(label);
    };
    auto draw=[&](){
        nk=0;lcd.fillRect(0,top,480,rows,0x0842);
        RetroUI::text(lcd,8,top+6,monkey2?"MIX N MOJO":monkey1?"DIAL A PIRATE":"TECLADO / MENU",2,0xffff);
        key(360,top,120,30,100,"OCULTAR");
        lcd.fillRect(4,top+32,472,28,0);
        RetroUI::text(lcd,8,top+38,buf,2,0xffff);
        static const char digits[]="1234567890";
        static char labels[10][2];
        for(int i=0;i<10;i++){
            labels[i][0]=digits[i];labels[i][1]=0;
            key((i%5)*96,top+62+(i/5)*37,96,37,digits[i],labels[i]);
        }
        key(0,top+136,80,32,'/',"/");
        key(80,top+136,100,32,101,"BORRAR");
        key(180,top+136,100,32,102,"ESPACIO");
        key(280,top+136,100,32,103,"ENVIAR");
        key(380,top+136,100,32,104,"ENTER");
        key(0,top+168,160,32,105,"F5 PARTIDAS");
        key(160,top+168,160,32,106,"ESC");
        key(320,top+168,160,32,107,"LIMPIAR");
        lcd.flush(true);
    };
    auto emit=[&](bool enter){
        unsigned lim=cap-(enter?1:0);
        result=0;for(unsigned i=0;i<n&&unsigned(result)<lim;i++)out[result++]=(unsigned char)buf[i];
        if(enter&&unsigned(result)<cap)out[result++]=13;
        done=true;
    };
    draw();bool finger=false,blocked=false;int chosen=-1;
    while(!done){
        pollTouch();
        if(npoints>1){blocked=true;finger=false;chosen=-1;}
        else if(blocked){if(!npoints)blocked=false;}
        else if(npoints==1&&!finger){
            finger=true;chosen=-1;int x=points[0].x,y=points[0].y;
            for(unsigned i=0;i<nk;i++)if(x>=keys[i].x&&y>=keys[i].y&&x<keys[i].x+keys[i].w&&y<keys[i].y+keys[i].h){chosen=keys[i].id;break;}
        }else if(!npoints&&finger){
            finger=false;int k=chosen;chosen=-1;
            if(k==100)done=true;
            else if(k==103||k==104)emit(k==104);
            else if(k==105||k==106){out[0]=k==105?319:27;result=1;done=true;}
            else if(k==101){if(n)buf[--n]=0;else{out[0]=8;result=1;done=true;}}
            else if(k==107){n=0;buf[0]=0;}
            else if((k>='0'&&k<='9')||k=='/'||k==102){
                if(n<sizeof(buf)-1&&n<cap-1){buf[n++]=k==102?' ':char(k);buf[n]=0;}
            }
            if(!done)draw();
        }
        delay(12);
    }
    memcpy(fb+top*480,backup,480*rows*2);free(backup);
    lcd.flush(true);indexedValid=false;
    return result;
}
'''+anchor,1)
p.write_text(s)
p=src/"native/components/backends/platform/esp32/osystem-events.cpp";s=p.read_text()
a='extern "C" void prisma_visual_menu();'
assert s.count(a)==1
s=s.replace(a,a+'\nextern "C" int prisma_input_menu(int*,unsigned);',1)
a='}else if(peak==2||peak==3){'
assert s.count(a)==1
s=s.replace(a,r'''}else if(peak==3){
                int codes[25];int count=prisma_input_menu(codes,25);
                for(int i=0;i<count;i++){
                    int c=codes[i];
                    Common::KeyCode code=c==319?Common::KEYCODE_F5:
                        c==13?Common::KEYCODE_RETURN:
                        c==27?Common::KEYCODE_ESCAPE:
                        c==8?Common::KEYCODE_BACKSPACE:static_cast<Common::KeyCode>(c);
                    Common::Event k;
                    k.kbd=Common::KeyState(code,c);
                    k.type=Common::EVENT_KEYDOWN;_eventQueue.push(k);
                    k.type=Common::EVENT_KEYUP;_eventQueue.push(k);
                }
            }else if(peak==2){''',1)
p.write_text(s)
print("ScummVM tools: three-finger modal numeric input, F5, ESC; four-finger graphics unchanged")
