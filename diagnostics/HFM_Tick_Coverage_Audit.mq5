#property strict
// Read-only audit of a single restored native HFM XAUUSD tick month.
// Do not call order APIs; any MT5 online cache mutation is checked by runner.
input string InpSymbol = "XAUUSD";
input string InpMonth = "202611";
input int InpIntervalSeconds = 2;
int g_day=1, g_days=0, g_total=0, g_nonempty=0, g_fail=0;
datetime g_monthStart=0;
int g_file=INVALID_HANDLE;
int OnInit()
{
 if(StringLen(InpMonth)!=6){Print("HFM_AUDIT invalid month");return INIT_FAILED;}
 int y=(int)StringToInteger(StringSubstr(InpMonth,0,4));
 int m=(int)StringToInteger(StringSubstr(InpMonth,4,2));
 if(y!=2026||m<5||m>11){Print("HFM_AUDIT month outside allowed scope");return INIT_FAILED;}
 MqlDateTime d;ZeroMemory(d);d.year=y;d.mon=m;d.day=1;
 g_monthStart=StructToTime(d);
 d.mon++;if(d.mon>12){d.mon=1;d.year++;}
 int days=(int)((StructToTime(d)-g_monthStart)/86400);
 g_days=days;
 g_file=FileOpen("hfm-tick-coverage-"+InpMonth+".csv",FILE_COMMON|FILE_CSV|FILE_WRITE|FILE_ANSI,',');
 if(g_file==INVALID_HANDLE){Print("HFM_AUDIT cannot open output ",GetLastError());return INIT_FAILED;}
 FileWrite(g_file,"date","weekday","count","first_msc","last_msc","error","terminal_connected","terminal_data_path");
 FileFlush(g_file);
 if(!SymbolSelect(InpSymbol,true)){Print("HFM_AUDIT symbol select failed ",GetLastError());return INIT_FAILED;}
 PrintFormat("HFM_AUDIT_BEGIN month=%s days=%d symbol=%s connected=%d",InpMonth,g_days,InpSymbol,(int)TerminalInfoInteger(TERMINAL_CONNECTED));
 if(!EventSetTimer(InpIntervalSeconds)){Print("HFM_AUDIT timer init failed");return INIT_FAILED;}
 return INIT_SUCCEEDED;
}
void OnDeinit(const int reason){EventKillTimer();if(g_file!=INVALID_HANDLE){FileClose(g_file);g_file=INVALID_HANDLE;}}
void OnTick(){}
void OnTimer()
{
 if(g_day>g_days){PrintFormat("HFM_AUDIT_COMPLETE month=%s days=%d nonempty=%d errors=%d",InpMonth,g_days,g_nonempty,g_fail);ExpertRemove();return;}
 datetime start=g_monthStart+(g_day-1)*86400;
 MqlDateTime d;TimeToStruct(start,d);
 string date=TimeToString(start,TIME_DATE);
 MqlTick ticks[];
 ResetLastError();
 int n=CopyTicksRange(InpSymbol,ticks,COPY_TICKS_ALL,(ulong)start*1000,(ulong)(start+86400)*1000-1);
 int err=GetLastError();
 string first="",last="";
 if(n>0){first=StringFormat("%I64u",ticks[0].time_msc);last=StringFormat("%I64u",ticks[n-1].time_msc);g_nonempty++;}
 if(n<0)g_fail++;
 FileWrite(g_file,date,d.day_of_week,n,first,last,err,(int)TerminalInfoInteger(TERMINAL_CONNECTED),TerminalInfoString(TERMINAL_DATA_PATH));
 FileFlush(g_file);
 PrintFormat("HFM_AUDIT_DAY month=%s day=%s ticks=%d error=%d",InpMonth,date,n,err);
 ArrayFree(ticks);
 g_day++;
 if(g_day>g_days){PrintFormat("HFM_AUDIT_COMPLETE month=%s days=%d nonempty=%d errors=%d",InpMonth,g_days,g_nonempty,g_fail);ExpertRemove();}
}
