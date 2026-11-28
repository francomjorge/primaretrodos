#!/usr/bin/env python3
"""SC032: never silently fall into DOS console because an executable is ambiguous.
Recursive launch candidate resolution and touch selection, working directory verified.
"""
from pathlib import Path
import sys
src=Path(sys.argv[1])/"src"
def rep(s,a,b):
    assert s.count(a)==1,(a,s.count(a))
    return s.replace(a,b,1)
p=src/"dos_runtime.cpp";s=p.read_text()
s=rep(s,'static char folderCommand[13]={};','''static char folderCommand[13]={},folderDirectory[96]="\\\\";
static FolderDisk* selectedFolder=nullptr;
static bool folderChoosing=false,folderCdPending=false;
static unsigned folderChoicePage=0;
static uint32_t folderCdAt=0;''')
s=rep(s,'    snprintf(folderCommand,sizeof(folderCommand),"%s",folder->launchCommand());','    selectedFolder=folder;\n    snprintf(folderCommand,sizeof(folderCommand),"%s",folder->launchCommand());')
# The prompt parser is deliberately restricted to normal C: prompts and
# exact expected DOS working directory, rather than assuming CD succeeded.
s=rep(s,'static bool injectCommand(const char *cmd){',r'''static bool folderAtDirectory(const char* dir){
 if(!vm)return false;
 auto& m=vm->memory;
 unsigned mode=m.readByte(0x449)&0x7f;
 if(mode>3&&mode!=7)return false;
 unsigned page=m.readByte(0x462),cols=m.readWord(0x44a);
 if(page>7||cols<40||cols>80)return false;
 unsigned pos=m.readWord(0x450+page*2),x=pos&255,y=pos>>8;
 char expected[100];int len=snprintf(expected,sizeof(expected),"C:%s>",dir);
 if(len<4||len>=int(sizeof(expected))||x!=unsigned(len)||y>=50||x>=cols)return false;
 uint32_t base=(mode==7?0xb0000:0xb8000)+m.readWord(0x44e)+y*cols*2;
 if(base+2*len>0xc0000)return false;
 for(int i=0;i<len;i++)if(toupper(m.readByte(base+2*i))!=expected[i])return false;
 return true;
}
static bool injectCommand(const char *cmd){''')
# All helpers below existing centered(), loadProgress(), textChar(), and
# the standard restart functions. The VM stays hidden during selection.
s=rep(s,'void dos_touch_game(unsigned n,int x,int y){',r'''static void folderExposeConsole(const char* reason){
 folderChoosing=folderCdPending=folderGamePending=false;
 host.timer.resume();
 clearText();activeGame=-1;consoleMode=true;
 vm->cpu.prismaMouseEnabled=false;
 Serial.printf("SC032 DOS console reason=%s\n",reason);
 __atomic_store_n(&hideGuest,false,__ATOMIC_RELAXED);
 host.video.invalidate();vm->video.updatedscreen=true;vm->video.prismaDrawDue=true;setPanel(1);
}
static bool folderQueue(const char* cmd){
 if(textCount)return false;
 for(const char* c=cmd;*c;c++)if(!textChar(*c)){clearText();return false;}
 if(!textChar(13)){clearText();return false;}
 return true;
}
static void folderBeginExec(){
 if(!folderQueue(folderCommand)){folderExposeConsole("command queue failed");return;}
 activeGame=folderCarmen?0:-1;
 consoleMode=true;mouseMode=true;
 vm->cpu.prismaMouseEnabled=folderCarmen;
 vm->cpu.prismaMousePending=false;
 folderGamePending=true;folderPromptGone=false;folderGameAt=millis();
 loadProgress(95,"Ejecutando programa");
 Serial.printf("SC032 DOS AUTO EXEC %s %s profile=%d\n",folderDirectory,folderCommand,activeGame);
}
static void folderDrawChoices(){
 dosLcd->fillScreen(0x0842);
 centered("DOS LISTO",18,3,0x9cfa);
 centered(selectedFolder&&selectedFolder->launchCount()?"ELEGIR EJECUTABLE":"NO HAY EJECUTABLES",56,2);
 unsigned total=selectedFolder?selectedFolder->launchCount():0;
 for(unsigned i=0;i<6&&folderChoicePage+i<total;i++){
   char dir[96],cmd[13],shortDir[48];
   if(!selectedFolder->launchParts(folderChoicePage+i,dir,sizeof(dir),cmd))continue;
   snprintf(shortDir,sizeof(shortDir),"%.47s",dir);
   int y=86+i*50;
   dosLcd->fillRoundRect(12,y,456,46,5,0x2124);
   dosLcd->drawRoundRect(12,y,456,46,5,0x5e9e);
   dosLcd->setTextColor(0xffff);dosLcd->setTextSize(2);dosLcd->setCursor(24,y+4);dosLcd->print(cmd);
   dosLcd->setTextColor(0x9cfa);dosLcd->setTextSize(1);dosLcd->setCursor(24,y+29);dosLcd->print(shortDir);
 }
 const char* buttons[]={"<",">","HOME","CONSOLA"};
 for(int i=0;i<4;i++){
   int x=8+i*118;
   dosLcd->fillRoundRect(x,420,110,44,5,0x366e);
   dosLcd->setTextColor(0xffff);dosLcd->setTextSize(2);dosLcd->setCursor(x+9,434);dosLcd->print(buttons[i]);
 }
 dosLcd->flush(true);
}
static void folderChoose(unsigned idx){
 if(!selectedFolder||!selectedFolder->launchParts(idx,folderDirectory,sizeof(folderDirectory),folderCommand))return;
 folderChoosing=false;host.timer.resume();
 dosLcd->fillScreen(0);centered("PRISMA DOS",28,3,0x9cfa);
 centered(folderCommand,260,2);
 loadStage=0;loadProgress(90,"DOS listo");
 if(folderAtDirectory(folderDirectory)){folderBeginExec();return;}
 char cmd[100];snprintf(cmd,sizeof(cmd),"CD %s",folderDirectory);
 if(!folderQueue(cmd)){folderExposeConsole("CD queue failed");return;}
 folderCdPending=true;folderCdAt=millis();
 loadProgress(92,"Abriendo directorio");
 Serial.printf("SC032 DOS CD %s\n",folderDirectory);
}
static void folderChoiceTouch(unsigned n,int x,int y){
 static bool down=false;
 static int px=0,py=0;
 if(n>1){down=false;return;}
 if(n==1){if(!down){px=x;py=y;down=true;}return;}
 if(!down)return;
 down=false;
 if(py>=86&&py<386&&px>=12&&px<468){
   unsigned i=folderChoicePage+(py-86)/50;
   if(selectedFolder&&i<selectedFolder->launchCount())folderChoose(i);
 }else if(py>=420&&py<464){
   if(px<118&&folderChoicePage>=6){folderChoicePage-=6;folderDrawChoices();}
   else if(px>=126&&px<236&&selectedFolder&&folderChoicePage+6<selectedFolder->launchCount()){folderChoicePage+=6;folderDrawChoices();}
   else if(px>=244&&px<354)dos_restart_home();
   else if(px>=362&&px<472)folderExposeConsole("user selected console");
 }
}
void dos_touch_game(unsigned n,int x,int y){
 if(folderChoosing){folderChoiceTouch(n,x,y);return;}
 if(folderCdPending)return;''')
s=rep(s,'void dos_tick(){\n  if(!vm)return;','void dos_tick(){\n  if(!vm)return;\n  if(folderChoosing){delay(2);return;}')
a=s.index('       bool ok=folderCommand[0]!=0&&!textCount;')
b=s.index('     }else if(millis()-folderBootAt>45000)',a)
s=s[:a]+r'''       int choice=selectedFolder?selectedFolder->automaticChoice():-1;
       if(choice>=0)folderChoose(unsigned(choice));
       else{
         folderChoosing=true;folderChoicePage=0;host.timer.pause();
         Serial.printf("SC032 DOS READY: select executable (%u)\n",selectedFolder?selectedFolder->launchCount():0);
         folderDrawChoices();
       }
'''+s[b:]
s=rep(s,'   if(folderGamePending){',r'''   if(folderCdPending){
     if(folderAtDirectory(folderDirectory)&&!textCount){
       folderCdPending=false;folderBeginExec();
     }else if(millis()-folderCdAt>8000){
       folderCdPending=false;logGuestText();folderExposeConsole("working directory not confirmed");
     }
   }
   if(folderGamePending){
     prompt=folderAtDirectory(folderDirectory);''')
s=rep(s,'     bool backAtPrompt=folderPromptGone&&prompt&&millis()-folderGameAt>1500;',
      '     bool backAtPrompt=prompt&&!textCount&&millis()-folderGameAt>2000;')
s=rep(s,'   if(bootPhase||loadingGame||folderBootPending||folderGamePending)logGuestText();',
      '   if(bootPhase||loadingGame||folderBootPending||folderGamePending||folderCdPending)logGuestText();')
p.write_text(s.replace("SC031","SC032"))
p=src/"main.cpp";s=p.read_text();p.write_text(s.replace("SC031","SC032"))
p=src/"retro_ui.h";p.write_text(p.read_text().replace("SC031","SC032"))
print("SC032: recursive candidate resolver, DOS-ready touch chooser, verified CD before execution")
