#property strict
// Single-day HFM tick availability probe. No trade/order APIs.
input string InpSymbol="XAUUSD";
input datetime InpDay=D'2026.08.18 00:00';
input int InpMaxProbes=4;
input int InpIntervalSeconds=15;
int attempts=0;
int logFile=INVALID_HANDLE;
void OnDeinit(const int reason){EventKillTimer();if(logFile!=INVALID_HANDLE)FileClose(logFile);}
int OnInit(){
 logFile=FileOpen("hfm-one-day-aug-test.csv",FILE_COMMON|FILE_CSV|FILE_WRITE|FILE_ANSI,',');
 if(logFile==INVALID_HANDLE)return INIT_FAILED;
 FileWrite(logFile,"attempt","date","tick_count","first_msc","last_msc","error","connected","algo_allowed");
 FileFlush(logFile);
 if(!SymbolSelect(InpSymbol,true)){Print("HFM_DAY_PROBE symbol unavailable ",GetLastError());return INIT_FAILED;}
 PrintFormat("HFM_DAY_PROBE start date=%s symbol=%s connected=%d algo=%d",TimeToString(InpDay,TIME_DATE),InpSymbol,(int)TerminalInfoInteger(TERMINAL_CONNECTED),(int)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED));
 if(!EventSetTimer(InpIntervalSeconds))return INIT_FAILED;
 return INIT_SUCCEEDED;
}
void OnTimer(){
 MqlTick ticks[];
 ulong from=(ulong)InpDay*1000;
 ulong to=(ulong)(InpDay+86400)*1000-1;
 ResetLastError();
 int n=CopyTicksRange(InpSymbol,ticks,COPY_TICKS_ALL,from,to);
 int err=GetLastError();
 attempts++;
 string first=n>0?StringFormat("%I64u",ticks[0].time_msc):"";
 string last=n>0?StringFormat("%I64u",ticks[n-1].time_msc):"";
 FileWrite(logFile,attempts,TimeToString(InpDay,TIME_DATE),n,first,last,err,(int)TerminalInfoInteger(TERMINAL_CONNECTED),(int)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED));
 FileFlush(logFile);
 PrintFormat("HFM_DAY_PROBE attempt=%d count=%d err=%d first=%s last=%s",attempts,n,err,first,last);
 if(attempts>=InpMaxProbes){Print("HFM_DAY_PROBE complete");ExpertRemove();}
 ArrayFree(ticks);
}
