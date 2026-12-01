#!/usr/bin/env python3
"""CLEAN004: four DOS titles, vertical catalog/detail; retain original 071 VM."""
from pathlib import Path
import sys
p=Path(sys.argv[1])/"src/dos_runtime.cpp"
s=p.read_text()
def rep(a,b):
    global s
    assert s.count(a)==1,(a[:120],s.count(a))
    s=s.replace(a,b,1)
def cut(a,b,new):
    global s
    i=s.index(a);j=s.index(b,i);s=s[:i]+new+s[j:]
rep('static const char *gameNames[]={"Carmen Sandiego","Monkey Island VGA"};','static const char *gameNames[]={"Carmen Sandiego","Prince of Persia","Street Rod 2","Wolfenstein 3D"};\nstatic constexpr int gameCount=4;\nstatic bool dosDetail=false;')
rep('static const char *gameCmds[]={"carmen","monkey"};','static const char *gameCmds[]={"carmen","prince","street","wolf"};')
rep(' int art=game<0?3:game;\n if(DosArt::large[art])',' int art=game<0?3:game==0?0:-1;\n if(art>=0&&DosArt::large[art])')
cut('static void drawDosCarousel(){','static void openLauncher(){',r'''static void dosButton(int x,int y,int w,int h,const char* name){
 dosLcd->fillRoundRect(x,y,w,h,6,0x2124);dosLcd->drawRoundRect(x,y,w,h,6,0x5e9e);
 dosLcd->setTextColor(0xffff);dosLcd->setTextSize(2);
 dosLcd->setCursor(x+max(4,(w-int(strlen(name))*12)/2),y+(h-16)/2);dosLcd->print(name);
}
static void drawDosCarousel(){
 int i=menuGame;dosLcd->fillScreen(0x0842);
 dosButton(12,10,90,44,dosDetail?"LISTA":"HOME");
 dosLcd->setTextColor(0xffff);dosLcd->setTextSize(3);dosLcd->setCursor(114,10);dosLcd->print("XT / 286");
 dosLcd->setTextSize(1);dosLcd->setCursor(114,39);dosLcd->print("4 JUEGOS / FLASH");
 if(!dosDetail){
  for(int n=0;n<gameCount;n++){
   int y=76+n*78;dosLcd->fillRoundRect(16,y,448,68,7,0x2124);dosLcd->drawRoundRect(16,y,448,68,7,0x5e9e);
   dosLcd->setTextSize(2);dosLcd->setTextColor(0xffff);dosLcd->setCursor(30,y+14);dosLcd->print(gameNames[n]);
   dosLcd->setTextSize(1);dosLcd->setCursor(30,y+40);dosLcd->print("MS-DOS / FLASH");
   dosLcd->setTextSize(3);dosLcd->setCursor(430,y+20);dosLcd->print(">");
  }
  dosButton(12,436,150,32,"USB");
 }else{
  dosLcd->fillRoundRect(56,70,368,344,8,0x2124);dosLcd->drawRoundRect(56,70,368,344,8,0x5e9e);
  if(i==0&&DosArt::large[0]){
    static uint16_t line[344];for(int y=0;y<215;y++){for(int x=0;x<344;x++)line[x]=DosArt::large[0][(y*180/215)*288+x*288/344];dosLcd->draw16bitRGBBitmap(68,100+y,line,344,1);if((y&31)==31)vTaskDelay(1);}
  }else centered("MS-DOS",200,3,0x9cfa);
  centered(gameNames[i],352,2);centered("FLASH / FAUX86",382,1,0x9cfa);
  dosButton(318,436,150,32,"JUGAR");
 }
 dosLcd->flush(true);
}
''')
rep('menuGame=0;drawDosCarousel();Serial.println("DOS TOUCH LAUNCHER");','menuGame=0;dosDetail=false;drawDosCarousel();Serial.println("DOS TOUCH LAUNCHER");')
cut('bool dos_launcher_touch(unsigned n,int x,int y){','void dos_show_launcher(){',r'''bool dos_launcher_touch(unsigned n,int x,int y){
 static bool down=false,blocked=false;static int sx=0,sy=0,ex=0,ey=0;
 if(!launcher){down=blocked=false;return false;}
 if(n>1){blocked=true;down=false;return true;}
 if(blocked){if(!n)blocked=false;return true;}
 if(n==1){if(!down){down=true;sx=x;sy=y;}ex=x;ey=y;}
 if(!n&&down){
  down=false;
  if(abs(ex-sx)>35||abs(ey-sy)>35)return true;
  if(sx>=12&&sx<102&&sy>=10&&sy<54){
   if(dosDetail){dosDetail=false;drawDosCarousel();}
   else{diag_logf(false,"DOS EXIT cause=home\n");dos_restart_home();}
   return true;
  }
  if(!dosDetail){
   if(sx>=16&&sx<464&&sy>=76&&sy<76+78*gameCount&&(sy-76)%78<68){
    menuGame=(sy-76)/78;dosDetail=true;drawDosCarousel();
   }else if(sx>=12&&sx<162&&sy>=436&&sy<468){
    consoleMode=true;activeGame=-1;clearText();__atomic_store_n(&hideGuest,false,__ATOMIC_RELAXED);host.timer.resume();vm->video.updatedscreen=true;launcher=false;host.video.invalidate();setPanel(1);Serial.println("DOS USB CONSOLE");
   }
   return true;
  }
  if(sx>=318&&sx<468&&sy>=436&&sy<468){
   const int choice=menuGame;
   if(choice<0||choice>=gameCount)return true;
   const char *cmd=gameCmds[choice];diag_logf(false,"DOS LAUNCH %s\n",cmd);
   if(!injectCommand(cmd)){Serial.println("DOS command rejected: not at empty prompt");return true;}
   // Preserve original Carmen ID 0; historical ID 1 reserved for removed Monkey.
   activeGame=choice==0?0:choice+1;clearText();vm->cpu.prismaMouseEnabled=true;vm->cpu.prismaMousePending=false;
   startupReset(false);monkeyRamTouch=false;
   showLoading(choice);loadingGame=true;loadingIndex=choice;loadProgress(35,"Comando enviado");
   mouseMode=true;__atomic_store_n(&panelMode,(uint8_t)0,__ATOMIC_RELAXED);host.timer.resume();vm->video.updatedscreen=true;launcher=false;launchPending=true;promptGone=false;launchTime=millis();host.video.invalidate();
  }
 }
 return true;
}
''')
assert 'gameCount=4' in s and 'activeGame=choice==0?0:choice+1' in s
p.write_text(s)
print("CLEAN004 DOS four titles; original VM and VGA retained")
