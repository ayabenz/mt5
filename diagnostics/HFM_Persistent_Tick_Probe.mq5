#property strict
// HFM Demo4 tick synchronization probe. NO TRADE REQUESTS.
input string   InpSymbol="XAUUSD";
input datetime InpOldest=D'2026.03.01 00:00';
input int      InpIntervalSeconds=5;
input int      InpProbeDays=1;
input int      InpResetAfter=3;
datetime g_cursor=0;
datetime g_oldest=0;
int g_attempt=0;
int g_out=INVALID_HANDLE;
string g_symbol;
datetime g_lastWrite=0;
int OnInit()
{
 g_out=FileOpen("hfm-persistent-tick-probe.csv",FILE_COMMON|FILE_CSV|FILE_WRITE|FILE_ANSI,',');
 if(g_out==INVALID_HANDLE){Print("HFM_CACHE_PROBE: cannot open telemetry ",GetLastError());return INIT_FAILED;}
 FileWrite(g_out,"event","target_date","attempt","tick_count","first_time_msc","last_time_msc","error","connected","algo_allowed","data_path");
 FileFlush(g_out);
 g_symbol=InpSymbol;
 bool selected=SymbolSelect(g_symbol,true);
 g_oldest=InpOldest;
 MqlDateTime t; TimeToStruct(TimeCurrent(),t);
 t.hour=0;t.min=0;t.sec=0;
 g_cursor=StructToTime(t)-86400;
 if(g_cursor<=g_oldest)g_cursor=g_oldest+86400;
 int connected=(int)TerminalInfoInteger(TERMINAL_CONNECTED);
 int algo=(int)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED);
 FileWrite(g_out,"BOOT",TimeToString(g_cursor,TIME_DATE),0,0,"","",selected?0:GetLastError(),connected,algo,TerminalInfoString(TERMINAL_DATA_PATH));
 FileFlush(g_out);
 PrintFormat("HFM_CACHE_PROBE: BOOT symbol=%s selected=%d connected=%d algo=%d date=%s",g_symbol,(int)selected,connected,algo,TimeToString(g_cursor,TIME_DATE));
 if(!selected)return INIT_FAILED;
 if(!EventSetTimer(InpIntervalSeconds))return INIT_FAILED;
 return INIT_SUCCEEDED;
}
void OnDeinit(const int reason){EventKillTimer();if(g_out!=INVALID_HANDLE){FileClose(g_out);g_out=INVALID_HANDLE;}}
void OnTick(){}
void OnTimer()
{
 if(IsStopped())return;
 if(g_cursor<g_oldest)g_cursor=g_oldest;
 MqlTick ticks[];
 ulong from=(ulong)g_cursor*1000;
 ulong to=(ulong)(g_cursor+InpProbeDays*86400)*1000-1;
 ResetLastError();
 int count=CopyTicksRange(g_symbol,ticks,COPY_TICKS_ALL,from,to);
 int err=GetLastError();
 string first="",last="";
 if(count>0){
   first=StringFormat("%I64u",ticks[0].time_msc);
   last=StringFormat("%I64u",ticks[count-1].time_msc);
 }
 int connected=(int)TerminalInfoInteger(TERMINAL_CONNECTED);
 int algo=(int)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED);
 FileWrite(g_out,"PROBE",TimeToString(g_cursor,TIME_DATE),g_attempt+1,count,first,last,err,connected,algo,"");
 FileFlush(g_out);
 PrintFormat("HFM_CACHE_PROBE: date=%s attempt=%d count=%d error=%d first=%s last=%s connected=%d",
   TimeToString(g_cursor,TIME_DATE),g_attempt+1,count,err,first,last,connected);
 if(count>0){
   g_cursor-=InpProbeDays*86400;
   g_attempt=0;
 }else{
   g_attempt++;
   if(g_attempt>=InpResetAfter){
     g_cursor-=InpProbeDays*86400;
     g_attempt=0;
   }
 }
 ArrayFree(ticks);
}
