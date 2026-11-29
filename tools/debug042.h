#pragma once
#include <Arduino.h>
void debug042Init();
bool debug042Enabled();
bool debug042Set(bool on);
void debug042Log(const char* text);
void debug042Logf(const char* fmt,...);
void debug042Flush(bool force=false);
bool debug042Clear();
unsigned debug042Dropped();
unsigned debug042Pending();
bool debug042Full();
bool debug042WriteError();
constexpr const char* debug042Path="/sd/PRISMA-DEBUG.LOG";
template<class... A> inline void debug042Serialf(const char* f,A... a){
    Serial.printf(f,a...);
    if(debug042Enabled())debug042Logf(f,a...);
}
inline void debug042SerialLine(const char* s){Serial.println(s);if(debug042Enabled())debug042Log(s);}
