//+------------------------------------------------------------------+
//| XAUUSD MTF V5.7 - V5.5 + Early Entry                |
//| Advisory only. No automatic trading. Attach to XAUUSDc M15. Alternative entry waits for pullback confirmation.      |
//| Main: M5/M15/M30 trend alignment. Counter: reversal at M30/H1/H4/D1 S/R.
//+------------------------------------------------------------------+
#property strict
#property version   "5.70"
#property indicator_chart_window
#property indicator_buffers 2
#property indicator_plots 2
#property indicator_label1 "BUY"
#property indicator_type1 DRAW_ARROW
#property indicator_color1 clrDodgerBlue
#property indicator_width1 2
#property indicator_label2 "SELL"
#property indicator_type2 DRAW_ARROW
#property indicator_color2 clrTomato
#property indicator_width2 2

input int InpFastEMA=20;
input int InpSlowEMA=50;
input int InpRSIPeriod=14;
input int InpADXPeriod=14;
input int InpATRPeriod=14;
input double InpADXMin=20.0;
input double InpZoneATR=0.25;
input double InpSL_ATR=1.50;
input double InpTP1_R=1.00;
input double InpTP2_R=1.80;
input int InpSRLookback=40;
input double InpSRBufferATR=0.50;
input double InpMissedMoveATR=0.80;       // minimum move beyond original zone before marking MISSED ENTRY
input double InpPullbackToleranceATR=0.20; // tolerance around M5 EMA20 for alternative-entry pullback
input int InpMaxSetupAgeMinutes=0; // 0 = keep zone until SL/TP2; optional time expiry
input bool InpExpireAtTP1=false;     // default: retain zone until TP2 or SL
input bool InpShowDashboard=true;
input bool InpEnableAlert=true;
input bool InpEnableSound=false;
input bool InpEnableEarlyEntry=true;       // Show separate early trend-alignment warning
input double InpEarlyADXMin=15.0;          // Early warning minimum ADX (below HIGH CONFIDENCE threshold)
input bool InpEarlyRequireDI=true;         // Require DI direction to agree
input bool InpEarlyRequireRSI=true;        // Require RSI above/below 50 in signal direction
input string InpSoundFile="alert.wav";

double BuyBuffer[],SellBuffer[];
struct Handles { int fast,slow,rsi,adx,atr; };
Handles h5,h15,h30,h1,h4,hd1;
string P="XAU55_";
datetime lastM5Closed=0;
datetime lastEarlyM5Closed=0;
int earlyDirection=0; // 1=BUY, -1=SELL, 0=WAIT
datetime earlySignalTime=0;

struct Setup { bool active; int dir; bool counter; bool touched; bool missed; bool altCreated; bool initiallyFar; long activatedMsc; long sequence; string id; string originId; datetime born; double lo,hi,sl,tp1,tp2; string source; };
Setup mainSetup,counterSetup,altSetup;

// V5.7 observational logger: no trading operations.
input bool InpResearchLog=true;
int gResearchFile=INVALID_HANDLE;
long gEventSeq=0;
long gSetupSeq=0;

input bool InpEnableStateResume=false; // Explicit opt-in; OFF in tester to avoid cross-run contamination.
input string InpStateNamespace="research-instance"; // Use unique namespace per controlled deployment.
input int InpResumeMaxAgeHours=48;
bool gStateRecovered=false;
int gResumeCount=0;
string P1StatePath(){return "V57_P1_state_"+_Symbol+"_"+InpStateNamespace+".csv";}
void P1WriteSetup(int h,Setup &s){
 FileWrite(h,IntegerToString((int)s.active),IntegerToString(s.dir),IntegerToString((int)s.counter),
  IntegerToString((int)s.touched),IntegerToString((int)s.missed),
  IntegerToString((int)s.altCreated),IntegerToString((int)s.initiallyFar),
  IntegerToString(s.activatedMsc),IntegerToString(s.sequence),s.id,s.originId,
  IntegerToString((long)s.born),DoubleToString(s.lo,8),DoubleToString(s.hi,8),
  DoubleToString(s.sl,8),DoubleToString(s.tp1,8),DoubleToString(s.tp2,8),s.source);
}
bool P1ReadSetup(int h,Setup &s){
 if(FileIsEnding(h))return false;
 s.active=StringToInteger(FileReadString(h))!=0;
 s.dir=(int)StringToInteger(FileReadString(h));
 s.counter=StringToInteger(FileReadString(h))!=0;
 s.touched=StringToInteger(FileReadString(h))!=0;
 s.missed=StringToInteger(FileReadString(h))!=0;
 s.altCreated=StringToInteger(FileReadString(h))!=0;
 s.initiallyFar=StringToInteger(FileReadString(h))!=0;
 s.activatedMsc=(long)StringToInteger(FileReadString(h));
 s.sequence=(long)StringToInteger(FileReadString(h));
 s.id=FileReadString(h);
 s.originId=FileReadString(h);
 s.born=(datetime)StringToInteger(FileReadString(h));
 s.lo=StringToDouble(FileReadString(h));s.hi=StringToDouble(FileReadString(h));
 s.sl=StringToDouble(FileReadString(h));s.tp1=StringToDouble(FileReadString(h));
 s.tp2=StringToDouble(FileReadString(h));s.source=FileReadString(h);
 return !s.active || (s.id!="" && s.hi>s.lo && s.sl>0 && s.tp2>0);
}
void P1SaveState(){
 if(!InpEnableStateResume)return;
 int h=FileOpen(P1StatePath(),FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
 if(h==INVALID_HANDLE){Print("P1 state save failed: ",GetLastError());return;}
 FileWrite(h,"V57P1_STATE_1",_Symbol,IntegerToString(_Period),IntegerToString((long)TimeCurrent()),
  IntegerToString((long)lastM5Closed),IntegerToString(earlyDirection),
  IntegerToString((long)earlySignalTime),IntegerToString(gEventSeq),IntegerToString(gSetupSeq),IntegerToString(gResumeCount));
 P1WriteSetup(h,mainSetup);P1WriteSetup(h,counterSetup);P1WriteSetup(h,altSetup);
 FileFlush(h);FileClose(h);
}
bool P1LoadState(){
 if(!InpEnableStateResume)return false;
 int h=FileOpen(P1StatePath(),FILE_READ|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
 if(h==INVALID_HANDLE)return false;
 string version=FileReadString(h),sym=FileReadString(h);
 int tf=(int)StringToInteger(FileReadString(h));
 datetime saved=(datetime)StringToInteger(FileReadString(h));
 datetime m5=(datetime)StringToInteger(FileReadString(h));
 int early=(int)StringToInteger(FileReadString(h));
 datetime earlyTime=(datetime)StringToInteger(FileReadString(h));
 long eventSeq=(long)StringToInteger(FileReadString(h));
 long setupSeq=(long)StringToInteger(FileReadString(h));
 int resumeCount=(int)StringToInteger(FileReadString(h));
 Setup a,b,c;
 bool valid=version=="V57P1_STATE_1" && sym==_Symbol && tf==(int)_Period &&
            saved>0 && TimeCurrent()>=saved && TimeCurrent()-saved<=InpResumeMaxAgeHours*3600;
 if(valid)valid=P1ReadSetup(h,a)&&P1ReadSetup(h,b)&&P1ReadSetup(h,c);
 FileClose(h);
 if(!valid){Print("P1 stale/malformed checkpoint; not restoring");return false;}
 mainSetup=a;counterSetup=b;altSetup=c;lastM5Closed=m5;
 earlyDirection=early;earlySignalTime=earlyTime;gEventSeq=eventSeq;gSetupSeq=setupSeq;
 gStateRecovered=true;gResumeCount=resumeCount+1;
 Print("P1 state resumed at ",TimeToString(saved,TIME_DATE|TIME_SECONDS)," sequence ",gSetupSeq);
 return true;
}

// Audit-only event stream. Sequence establishes order even for same-millisecond ticks.
void ResearchWrite(string kind,int dir,datetime barTime,string phase,string origin,double lo,double hi,double sl,double tp1,double tp2,string setupId="",string originId="")
{
 if(gResearchFile==INVALID_HANDLE)return;
 MqlTick tick; ZeroMemory(tick);
 long msc=0; double bid=0,ask=0;
 if(SymbolInfoTick(_Symbol,tick)){msc=(long)tick.time_msc;bid=tick.bid;ask=tick.ask;}
 gEventSeq++;
 FileWrite(gResearchFile,IntegerToString(gEventSeq),IntegerToString(msc),
  TimeToString(TimeCurrent(),TIME_DATE|TIME_SECONDS),
  TimeToString(barTime,TIME_DATE|TIME_SECONDS),_Symbol,kind,dir,phase,origin,
  setupId,originId,DoubleToString(lo,_Digits),DoubleToString(hi,_Digits),
  DoubleToString(sl,_Digits),DoubleToString(tp1,_Digits),DoubleToString(tp2,_Digits),
  DoubleToString(bid,_Digits),DoubleToString(ask,_Digits),DoubleToString(ask-bid,_Digits));
 FileFlush(gResearchFile);
 P1SaveState();
}
void ResearchSetup(Setup &s)
{
 string kind=(StringFind(s.source,"ALTERNATIVE ")==0?"ALT":(s.counter?"COUNTER":"MAIN"));
 ResearchWrite(kind,s.dir,s.born,"ACTIVATED",s.source,s.lo,s.hi,s.sl,s.tp1,s.tp2,s.id,s.originId);
}


bool InitH(Handles &h,ENUM_TIMEFRAMES tf){h.fast=iMA(_Symbol,tf,InpFastEMA,0,MODE_EMA,PRICE_CLOSE);h.slow=iMA(_Symbol,tf,InpSlowEMA,0,MODE_EMA,PRICE_CLOSE);h.rsi=iRSI(_Symbol,tf,InpRSIPeriod,PRICE_CLOSE);h.adx=iADX(_Symbol,tf,InpADXPeriod);h.atr=iATR(_Symbol,tf,InpATRPeriod);return h.fast!=INVALID_HANDLE&&h.slow!=INVALID_HANDLE&&h.rsi!=INVALID_HANDLE&&h.adx!=INVALID_HANDLE&&h.atr!=INVALID_HANDLE;}
void FreeH(Handles &h){if(h.fast!=INVALID_HANDLE)IndicatorRelease(h.fast);if(h.slow!=INVALID_HANDLE)IndicatorRelease(h.slow);if(h.rsi!=INVALID_HANDLE)IndicatorRelease(h.rsi);if(h.adx!=INVALID_HANDLE)IndicatorRelease(h.adx);if(h.atr!=INVALID_HANDLE)IndicatorRelease(h.atr);}
bool Buf(int handle,int b,int shift,double &v){double a[];ArraySetAsSeries(a,true);if(handle==INVALID_HANDLE||CopyBuffer(handle,b,shift,1,a)!=1)return false;v=a[0];return MathIsValidNumber(v)&&v!=EMPTY_VALUE;}
bool Price(ENUM_TIMEFRAMES tf,int mode,int shift,double &v){double a[];ArraySetAsSeries(a,true);int n=(mode==0?CopyOpen(_Symbol,tf,shift,1,a):mode==1?CopyHigh(_Symbol,tf,shift,1,a):mode==2?CopyLow(_Symbol,tf,shift,1,a):CopyClose(_Symbol,tf,shift,1,a));if(n!=1)return false;v=a[0];return true;}
int GetTrend(Handles &h,ENUM_TIMEFRAMES tf,int shift,double &atr,double &rsi,double &adx,double &pdi,double &mdi,double &ef,double &es){double c;if(!Buf(h.fast,0,shift,ef)||!Buf(h.slow,0,shift,es)||!Buf(h.rsi,0,shift,rsi)||!Buf(h.adx,0,shift,adx)||!Buf(h.adx,1,shift,pdi)||!Buf(h.adx,2,shift,mdi)||!Buf(h.atr,0,shift,atr)||!Price(tf,3,shift,c))return 0;if(ef>es&&c>es)return 1;if(ef<es&&c<es)return -1;return 0;}
void MakeLabel(string id,string txt,int y,color c,int sz=9){string n=P+id;if(ObjectFind(0,n)<0)ObjectCreate(0,n,OBJ_LABEL,0,0,0);ObjectSetInteger(0,n,OBJPROP_CORNER,CORNER_RIGHT_UPPER);ObjectSetInteger(0,n,OBJPROP_ANCHOR,ANCHOR_RIGHT_UPPER);ObjectSetInteger(0,n,OBJPROP_XDISTANCE,18);ObjectSetInteger(0,n,OBJPROP_YDISTANCE,y);ObjectSetInteger(0,n,OBJPROP_COLOR,c);ObjectSetInteger(0,n,OBJPROP_FONTSIZE,sz);ObjectSetString(0,n,OBJPROP_FONT,"Arial");ObjectSetString(0,n,OBJPROP_TEXT,txt);ObjectSetInteger(0,n,OBJPROP_SELECTABLE,false);ObjectSetInteger(0,n,OBJPROP_HIDDEN,true);}
void DrawSetup(Setup &s,string tag){if(!s.active)return;string z=P+tag+"_ZONE";datetime t2=TimeCurrent()+86400;if(ObjectFind(0,z)<0)ObjectCreate(0,z,OBJ_RECTANGLE,0,s.born,s.hi,t2,s.lo);else{ObjectMove(0,z,0,s.born,s.hi);ObjectMove(0,z,1,t2,s.lo);}color c=s.dir==1?clrDodgerBlue:clrTomato;ObjectSetInteger(0,z,OBJPROP_COLOR,c);ObjectSetInteger(0,z,OBJPROP_FILL,true);ObjectSetInteger(0,z,OBJPROP_BACK,true);ObjectSetInteger(0,z,OBJPROP_WIDTH,1);ObjectSetInteger(0,z,OBJPROP_SELECTABLE,false);ObjectSetString(0,z,OBJPROP_TEXT,(tag=="ALT"?"ALT ":(s.counter?"COUNTER ":"MAIN "))+(s.dir==1?"BUY ":"SELL ")+DoubleToString(s.lo,_Digits)+" - "+DoubleToString(s.hi,_Digits));string ids[3]={"SL","TP1","TP2"};double vals[3]={s.sl,s.tp1,s.tp2};color cols[3]={clrRed,clrLimeGreen,clrGreen};for(int i=0;i<3;i++){string n=P+tag+"_"+ids[i];if(ObjectFind(0,n)<0)ObjectCreate(0,n,OBJ_HLINE,0,0,vals[i]);ObjectSetDouble(0,n,OBJPROP_PRICE,vals[i]);ObjectSetInteger(0,n,OBJPROP_COLOR,cols[i]);ObjectSetInteger(0,n,OBJPROP_STYLE,STYLE_SOLID);ObjectSetInteger(0,n,OBJPROP_WIDTH,2);ObjectSetString(0,n,OBJPROP_TEXT,ids[i]+" "+DoubleToString(vals[i],_Digits));ObjectSetInteger(0,n,OBJPROP_SELECTABLE,false);}}
void ClearSetup(Setup &s,string tag){s.active=false;P1SaveState();ObjectDelete(0,P+tag+"_ZONE");ObjectDelete(0,P+tag+"_SL");ObjectDelete(0,P+tag+"_TP1");ObjectDelete(0,P+tag+"_TP2");}
void Activate(Setup &s,int dir,bool counter,double mid,double atr,datetime born,string source,string originId=""){double half=atr*InpZoneATR;s.active=true;s.dir=dir;s.counter=counter;s.touched=false;s.missed=false;s.altCreated=false;s.initiallyFar=false;MqlTick atick; s.activatedMsc=0;if(SymbolInfoTick(_Symbol,atick))s.activatedMsc=(long)atick.time_msc;s.sequence=++gSetupSeq;s.id=_Symbol+"-"+IntegerToString(s.activatedMsc)+"-"+IntegerToString(s.sequence);s.originId=originId;s.born=born;s.lo=mid-half;s.hi=mid+half;s.source=source;if(dir==1){s.sl=s.lo-atr*InpSL_ATR;s.tp1=s.hi+(s.hi-s.sl)*InpTP1_R;s.tp2=s.hi+(s.hi-s.sl)*InpTP2_R;}else{s.sl=s.hi+atr*InpSL_ATR;s.tp1=s.lo-(s.sl-s.lo)*InpTP1_R;s.tp2=s.lo-(s.sl-s.lo)*InpTP2_R;} if(s.activatedMsc>0){double ba=0,aa=0,ar=0;if(SymbolInfoTick(_Symbol,atick) && Buf(h5.atr,0,1,ar) && ar>0){ba=atick.bid;aa=atick.ask;double entryPx=(dir==1?ba:aa); s.initiallyFar=(dir==1?entryPx>s.hi+ar*InpMissedMoveATR:entryPx<s.lo-ar*InpMissedMoveATR);}} ResearchSetup(s); double entryPx=(dir==1?atick.bid:atick.ask);string state=s.initiallyFar?"CREATED_BEYOND_THRESHOLD":(entryPx>=s.lo && entryPx<=s.hi?"CREATED_IN_ZONE":"CREATED_AWAY");ResearchWrite(StringFind(source,"ALTERNATIVE ")==0?"ALT":(counter?"COUNTER":"MAIN"),dir,born,state,source,s.lo,s.hi,s.sl,s.tp1,s.tp2,s.id,s.originId); }
bool GetSR(ENUM_TIMEFRAMES tf,double &sup,double &res){int n=MathMax(10,InpSRLookback);int il=iLowest(_Symbol,tf,MODE_LOW,n,2),ih=iHighest(_Symbol,tf,MODE_HIGH,n,2);if(il<0||ih<0)return false;return Price(tf,2,il,sup)&&Price(tf,1,ih,res);}
bool BullReversal(){double o,h,l,c,po,pc;if(!Price(PERIOD_M5,0,1,o)||!Price(PERIOD_M5,1,1,h)||!Price(PERIOD_M5,2,1,l)||!Price(PERIOD_M5,3,1,c)||!Price(PERIOD_M5,0,2,po)||!Price(PERIOD_M5,3,2,pc))return false;double body=MathMax(MathAbs(c-o),_Point),lower=MathMin(o,c)-l;return(c>o&&(lower>=body*1.3||(pc<po&&o<=pc&&c>=po)));}
bool BearReversal(){double o,h,l,c,po,pc;if(!Price(PERIOD_M5,0,1,o)||!Price(PERIOD_M5,1,1,h)||!Price(PERIOD_M5,2,1,l)||!Price(PERIOD_M5,3,1,c)||!Price(PERIOD_M5,0,2,po)||!Price(PERIOD_M5,3,2,pc))return false;double body=MathMax(MathAbs(c-o),_Point),upper=h-MathMax(o,c);return(c<o&&(upper>=body*1.3||(pc>po&&o>=pc&&c<=po)));}
void ManageSetup(Setup &s,string tag){if(!s.active)return;double bid=SymbolInfoDouble(_Symbol,SYMBOL_BID),ask=SymbolInfoDouble(_Symbol,SYMBOL_ASK);double px=s.dir==1?bid:ask;bool slHit=s.dir==1?px<=s.sl:px>=s.sl;bool tp2Hit=s.dir==1?px>=s.tp2:px<=s.tp2;bool tp1Hit=s.dir==1?px>=s.tp1:px<=s.tp1;bool expired=(InpMaxSetupAgeMinutes>0 && TimeCurrent()-s.born>InpMaxSetupAgeMinutes*60);if(slHit||tp2Hit||(InpExpireAtTP1&&tp1Hit)||expired){Print(tag," setup closed: ",(slHit?"SL":tp2Hit?"TP2":tp1Hit?"TP1":"TIME EXPIRY"));ResearchWrite(tag,s.dir,s.born,(slHit?"SL_NO_FILL":tp2Hit?"TP2_NO_FILL":tp1Hit?"TP1_NO_FILL":"TIME_EXPIRY"),s.source,s.lo,s.hi,s.sl,s.tp1,s.tp2,s.id,s.originId);ClearSetup(s,tag);}else DrawSetup(s,tag);}

void MonitorMissedEntry(Setup &s)
{
 if(!s.active || s.touched || s.missed || s.altCreated || s.initiallyFar) return;
 MqlTick tick;
 if(!SymbolInfoTick(_Symbol,tick))return;
 // Do not inspect prices predating this setup's activation.
 if((long)tick.time_msc<=s.activatedMsc)return;
 double bid=tick.bid;
 double ask=tick.ask;
 double atr=0;
 // Use the currently forming M5 candle to detect a genuine zone touch.
 // No whole-candle touch inference: prices before activation are ineligible.
 // Current-bar OHLC includes pre-activation ticks. Use only post-activation bid/ask.
 double touchPrice=(s.dir==1?bid:ask);
 if(touchPrice>=s.lo && touchPrice<=s.hi) { s.touched=true; ResearchWrite(s.counter?"COUNTER":"MAIN",s.dir,s.born,"TOUCHED_POST_ACTIVATION",s.source,s.lo,s.hi,s.sl,s.tp1,s.tp2,s.id,s.originId); return; }
 if(!Buf(h5.atr,0,1,atr) || atr<=0) return;
 double px=(s.dir==1?bid:ask);
 bool movedAway=(s.dir==1 ? px>s.hi+atr*InpMissedMoveATR : px<s.lo-atr*InpMissedMoveATR);
 if(movedAway)
 {
   s.missed=true;
   ResearchWrite(s.counter?"COUNTER":"MAIN",s.dir,s.born,"MISSED_POST_ACTIVATION",s.source,s.lo,s.hi,s.sl,s.tp1,s.tp2,s.id,s.originId);
   Print(s.counter?"COUNTER":"MAIN"," setup marked MISSED ENTRY; price moved away without zone retest.");
 }
}

bool TryAlternativeEntry(Setup &origin, datetime signalTime, double atr5, double rsi5, double adx5, double pdi5, double mdi5, double ema5)
{
 if(!origin.active || !origin.missed || origin.altCreated || altSetup.active) return false;
 double o,h,l,c;
 if(!Price(PERIOD_M5,0,1,o)||!Price(PERIOD_M5,1,1,h)||!Price(PERIOD_M5,2,1,l)||!Price(PERIOD_M5,3,1,c)) return false;
 double tol=atr5*InpPullbackToleranceATR;
 bool pullbackToEMA=(h>=ema5-tol && l<=ema5+tol);
 if(origin.dir==-1)
 {
   // SELL continuation: pullback reaches EMA20, then the closed candle rejects it bearishly.
   if(pullbackToEMA && c<ema5 && BearReversal() && rsi5<55.0 && mdi5>pdi5 && adx5>=15.0)
   {
     Activate(altSetup,-1,false,ema5,atr5,signalTime,"ALTERNATIVE SELL after missed "+origin.source,origin.id);altSetup.originId=origin.id;ResearchWrite("ALT",-1,signalTime,"ORIGIN_LINK",altSetup.source,altSetup.lo,altSetup.hi,altSetup.sl,altSetup.tp1,altSetup.tp2,altSetup.id,origin.id);
     origin.altCreated=true;P1SaveState();
     if(InpEnableAlert){Alert(_Symbol," ALTERNATIVE SELL after pullback confirmation");if(InpEnableSound)PlaySound(InpSoundFile);}
     return true;
   }
 }
 else
 {
   // BUY continuation: pullback reaches EMA20, then the closed candle rejects it bullishly.
   if(pullbackToEMA && c>ema5 && BullReversal() && rsi5>45.0 && pdi5>mdi5 && adx5>=15.0)
   {
     Activate(altSetup,1,false,ema5,atr5,signalTime,"ALTERNATIVE BUY after missed "+origin.source,origin.id);altSetup.originId=origin.id;ResearchWrite("ALT",1,signalTime,"ORIGIN_LINK",altSetup.source,altSetup.lo,altSetup.hi,altSetup.sl,altSetup.tp1,altSetup.tp2,altSetup.id,origin.id);
     origin.altCreated=true;P1SaveState();
     if(InpEnableAlert){Alert(_Symbol," ALTERNATIVE BUY after pullback confirmation");if(InpEnableSound)PlaySound(InpSoundFile);}
     return true;
   }
 }
 return false;
}


void DrawEarlyEntry(int dir,datetime signalTime,double signalPrice)
{
   string name=P+"EARLY_"+(dir==1?"BUY_":"SELL_")+IntegerToString((long)signalTime);
   if(ObjectFind(0,name)<0)
      ObjectCreate(0,name,OBJ_ARROW,0,signalTime,signalPrice);
   ObjectSetInteger(0,name,OBJPROP_ARROWCODE,(dir==1?233:234));
   ObjectSetInteger(0,name,OBJPROP_COLOR,(dir==1?clrAqua:clrOrange));
   ObjectSetInteger(0,name,OBJPROP_WIDTH,2);
   ObjectSetInteger(0,name,OBJPROP_SELECTABLE,false);
   ObjectSetInteger(0,name,OBJPROP_HIDDEN,true);
   ObjectSetString(0,name,OBJPROP_TOOLTIP,(dir==1?"EARLY BUY":"EARLY SELL")+" - trend aligned; waiting HIGH CONFIDENCE confirmation");
}

bool EarlyEntryCondition(int dir,int t5,int t15,int t30,
                         double rsi5,double adx5,double pdi5,double mdi5)
{
   if(!InpEnableEarlyEntry) return false;
   if(t5!=dir || t15!=dir || t30!=dir) return false;
   if(adx5<InpEarlyADXMin) return false;
   if(InpEarlyRequireDI && (dir==1 ? pdi5<=mdi5 : mdi5<=pdi5)) return false;
   if(InpEarlyRequireRSI && (dir==1 ? rsi5<=50.0 : rsi5>=50.0)) return false;
   return true;
}

int OnInit(){if(_Period!=PERIOD_M15){Print("Attach V5.5 to XAUUSDc M15 chart");return INIT_FAILED;}if(!InitH(h5,PERIOD_M5)||!InitH(h15,PERIOD_M15)||!InitH(h30,PERIOD_M30)||!InitH(h1,PERIOD_H1)||!InitH(h4,PERIOD_H4)||!InitH(hd1,PERIOD_D1)){Print("Failed creating indicator handles: ",GetLastError());return INIT_FAILED;}SetIndexBuffer(0,BuyBuffer,INDICATOR_DATA);SetIndexBuffer(1,SellBuffer,INDICATOR_DATA);ArraySetAsSeries(BuyBuffer,true);ArraySetAsSeries(SellBuffer,true);PlotIndexSetInteger(0,PLOT_ARROW,233);PlotIndexSetInteger(1,PLOT_ARROW,234);PlotIndexSetDouble(0,PLOT_EMPTY_VALUE,EMPTY_VALUE);PlotIndexSetDouble(1,PLOT_EMPTY_VALUE,EMPTY_VALUE);IndicatorSetString(INDICATOR_SHORTNAME,"XAUUSD MTF V5.7 V5.5 + Early Entry");mainSetup.active=false;counterSetup.active=false;altSetup.active=false;P1LoadState();
 if(InpResearchLog){string name="V57_P1_persist_events_"+_Symbol+"_"+InpStateNamespace+".csv";int mode=(gStateRecovered?FILE_READ|FILE_WRITE:FILE_WRITE);
 gResearchFile=FileOpen(name,mode|FILE_CSV|FILE_ANSI|FILE_SHARE_READ|FILE_COMMON,',');
 if(gStateRecovered && gResearchFile!=INVALID_HANDLE)FileSeek(gResearchFile,0,SEEK_END);if(gResearchFile==INVALID_HANDLE){Print("RESEARCH ERROR FileOpen ",GetLastError());return INIT_FAILED;}if(!gStateRecovered)FileWrite(gResearchFile,"event_seq","tick_time_msc","tick_time","bar_time","symbol","kind","direction","phase","origin","setup_id","origin_id","zone_low","zone_high","sl","tp1","tp2","bid","ask","spread");FileFlush(gResearchFile);}return INIT_SUCCEEDED;}
void OnDeinit(const int reason){P1SaveState();if(gResearchFile!=INVALID_HANDLE){FileClose(gResearchFile);gResearchFile=INVALID_HANDLE;}FreeH(h5);FreeH(h15);FreeH(h30);FreeH(h1);FreeH(h4);FreeH(hd1);ObjectsDeleteAll(0,P);}
int OnCalculate(const int rates_total,const int prev_calculated,const datetime &time[],const double &open[],const double &high[],const double &low[],const double &close[],const long &tick_volume[],const long &volume[],const int &spread[]){if(rates_total<60)return 0;ArraySetAsSeries(time,true);ArraySetAsSeries(low,true);ArraySetAsSeries(high,true);BuyBuffer[0]=EMPTY_VALUE;SellBuffer[0]=EMPTY_VALUE;
 double a5,r5,d5,p5,m5,ef5,es5,a15,r15,d15,p15,m15,ef15,es15,a30,r30,d30,p30,m30,ef30,es30,a1,r1,d1,p1,m1,ef1,es1,a4,r4,d4,p4,m4,ef4,es4,ad,rd,dd,pd,md,efd,esd;
 int t5=GetTrend(h5,PERIOD_M5,1,a5,r5,d5,p5,m5,ef5,es5),t15=GetTrend(h15,PERIOD_M15,1,a15,r15,d15,p15,m15,ef15,es15),t30=GetTrend(h30,PERIOD_M30,1,a30,r30,d30,p30,m30,ef30,es30),t1=GetTrend(h1,PERIOD_H1,1,a1,r1,d1,p1,m1,ef1,es1),t4=GetTrend(h4,PERIOD_H4,1,a4,r4,d4,p4,m4,ef4,es4),td=GetTrend(hd1,PERIOD_D1,1,ad,rd,dd,pd,md,efd,esd);
 datetime m5time=iTime(_Symbol,PERIOD_M5,1);if(m5time>0&&m5time!=lastM5Closed){lastM5Closed=m5time;
  // Alternative entry: only after original zone was missed, then pullback + closed-candle confirmation.
  TryAlternativeEntry(mainSetup,m5time,a5,r5,d5,p5,m5,ef5);
  TryAlternativeEntry(counterSetup,m5time,a5,r5,d5,p5,m5,ef5);

  // EARLY ENTRY is a separate heads-up only. It does not create/alter a MAIN,
  // COUNTER or ALT setup, and does not change any V5.5 HIGH CONFIDENCE rule.
  int earlyDir=(t5==t15 && t15==t30 ? t5 : 0);
  bool earlyBuy=(earlyDir==1 && EarlyEntryCondition(1,t5,t15,t30,r5,d5,p5,m5));
  bool earlySell=(earlyDir==-1 && EarlyEntryCondition(-1,t5,t15,t30,r5,d5,p5,m5));
  if(earlyBuy || earlySell)
  {
     int newEarlyDir=(earlyBuy?1:-1);
     if(earlyDirection!=newEarlyDir)
     {
        double earlyPrice=0;
        Price(PERIOD_M5,3,1,earlyPrice);
        DrawEarlyEntry(newEarlyDir,m5time,earlyPrice);ResearchWrite("EARLY",newEarlyDir,m5time,"WARNING","aligned",0,0,0,0,0);
        earlyDirection=newEarlyDir;
        earlySignalTime=m5time;
        if(InpEnableAlert)
        {
           Alert(_Symbol,(newEarlyDir==1?" EARLY BUY":" EARLY SELL"),
                 " - M5/M15/M30 aligned; waiting HIGH CONFIDENCE confirmation");
           if(InpEnableSound) PlaySound(InpSoundFile);
        }
        Print(_Symbol,(newEarlyDir==1?" EARLY BUY":" EARLY SELL"),
              " warning only; no trade setup created.");
     }
  }
  else
  {
     earlyDirection=0;
  }

  // MAIN trend-following setup: all three execution timeframes aligned, momentum and candle confirmation.
  int mainDir=(t5==t15&&t15==t30?t5:0);double c5=0;Price(PERIOD_M5,3,1,c5);bool momSell=(r5<50&&m5>p5&&d5>=InpADXMin),momBuy=(r5>50&&p5>m5&&d5>=InpADXMin);
  if(mainDir==-1&&momSell&&BearReversal()&&!mainSetup.active){Activate(mainSetup,-1,false,ef5,a5,m5time,"M5/M15/M30 aligned");if(InpEnableAlert){Alert(_Symbol," MAIN SELL zone active");if(InpEnableSound)PlaySound(InpSoundFile);}}
  if(mainDir==1&&momBuy&&BullReversal()&&!mainSetup.active){Activate(mainSetup,1,false,ef5,a5,m5time,"M5/M15/M30 aligned");if(InpEnableAlert){Alert(_Symbol," MAIN BUY zone active");if(InpEnableSound)PlaySound(InpSoundFile);}}
  // COUNTER setup: only after M5 reversal candle at a higher-timeframe S/R zone.
  double s30=0,r30x=0,s1=0,r1x=0,s4=0,r4x=0,sd=0,rdx=0;bool q30=GetSR(PERIOD_M30,s30,r30x),q1=GetSR(PERIOD_H1,s1,r1x),q4=GetSR(PERIOD_H4,s4,r4x),qd=GetSR(PERIOD_D1,sd,rdx);double px=c5;double near=a5*InpSRBufferATR;string src="";bool atSupport=false,atResistance=false;
  if(q30&&MathAbs(px-s30)<=near){atSupport=true;src="SUPPORT M30";}if(q1&&MathAbs(px-s1)<=near){atSupport=true;src="SUPPORT H1";}if(q4&&MathAbs(px-s4)<=near){atSupport=true;src="SUPPORT H4";}if(qd&&MathAbs(px-sd)<=near){atSupport=true;src="SUPPORT DAILY";}
  if(q30&&MathAbs(px-r30x)<=near){atResistance=true;src="RESISTANCE M30";}if(q1&&MathAbs(px-r1x)<=near){atResistance=true;src="RESISTANCE H1";}if(q4&&MathAbs(px-r4x)<=near){atResistance=true;src="RESISTANCE H4";}if(qd&&MathAbs(px-rdx)<=near){atResistance=true;src="RESISTANCE DAILY";}
  double r5prev=0;Buf(h5.rsi,0,2,r5prev);
  bool counterMomBuy=(r5>r5prev && p5>m5 && d5>=15.0);
  bool counterMomSell=(r5<r5prev && m5>p5 && d5>=15.0);
  bool counterBuy=(t30==-1||t15==-1)&&atSupport&&BullReversal()&&counterMomBuy;
  bool counterSell=(t30==1||t15==1)&&atResistance&&BearReversal()&&counterMomSell;
  if(counterBuy&&!counterSetup.active){Activate(counterSetup,1,true,ef5,a5,m5time,src);if(InpEnableAlert){Alert(_Symbol," COUNTER BUY reversal zone at ",src);if(InpEnableSound)PlaySound(InpSoundFile);}}
  if(counterSell&&!counterSetup.active){Activate(counterSetup,-1,true,ef5,a5,m5time,src);if(InpEnableAlert){Alert(_Symbol," COUNTER SELL reversal zone at ",src);if(InpEnableSound)PlaySound(InpSoundFile);}}
  if(mainDir==0 && !counterBuy && !counterSell){} }
 MonitorMissedEntry(mainSetup);MonitorMissedEntry(counterSetup);ManageSetup(mainSetup,"MAIN");ManageSetup(counterSetup,"COUNTER");ManageSetup(altSetup,"ALT");
 if(InpShowDashboard){MakeLabel("TITLE","XAUUSD MTF V5.7 PERSISTENT + COUNTER + ALT + EARLY",25,clrWhite,10);MakeLabel("TFS","M5 "+(t5==1?"BULL":t5==-1?"BEAR":"SIDE")+" | M15 "+(t15==1?"BULL":t15==-1?"BEAR":"SIDE")+" | M30 "+(t30==1?"BULL":t30==-1?"BEAR":"SIDE"),47,clrWhite,8);MakeLabel("HTF","H1 "+(t1==1?"BULL":t1==-1?"BEAR":"SIDE")+" | H4 "+(t4==1?"BULL":t4==-1?"BEAR":"SIDE")+" | D1 "+(td==1?"BULL":td==-1?"BEAR":"SIDE"),66,clrWhite,8);MakeLabel("MAIN","MAIN: "+(mainSetup.active?(mainSetup.dir==1?"BUY":"SELL")+" ACTIVE":"NO ACTIVE SETUP"),88,mainSetup.active?clrLimeGreen:clrSilver,9);MakeLabel("COUNTER","COUNTER: "+(counterSetup.active?(counterSetup.dir==1?"BUY":"SELL")+" ACTIVE - "+counterSetup.source:"WAIT REVERSAL AT HTF S/R"),109,counterSetup.active?clrGold:clrSilver,9);MakeLabel("ALT","ALT ENTRY: "+(altSetup.active?(altSetup.dir==1?"BUY ACTIVE":"SELL ACTIVE"):(mainSetup.missed||counterSetup.missed?"WAIT PULLBACK + M5 CONFIRM":"WAIT MISSED ENTRY")),132,altSetup.active?clrAqua:clrSilver,8);MakeLabel("EARLY","EARLY ENTRY: "+(earlyDirection==1?"BUY WARNING":earlyDirection==-1?"SELL WARNING":"WAIT ALIGNMENT / MOMENTUM"),194,earlyDirection==1?clrAqua:earlyDirection==-1?clrOrange:clrSilver,8);MakeLabel("RULE","ZONE RETAINED UNTIL SL / TP2 / OPTIONAL AGE LIMIT",153,clrAqua,8);MakeLabel("AGE","MAX AGE: "+IntegerToString(InpMaxSetupAgeMinutes)+" MIN (0=NO TIME EXPIRY)",172,clrSilver,8);}
 return rates_total;}