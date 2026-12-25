//+------------------------------------------------------------------+
//| ForceTickSyncEA.mq5 - user-uploaded EA, instrumented for CI      |
//| No order execution code. January-March 2026.                    |
//+------------------------------------------------------------------+
#property strict
input string   InpSymbol    = "";
input datetime InpStartDate = D'2026.01.01 00:00';
input datetime InpEndDate   = D'2026.03.31 23:59';
input int      InpPollSec   = 3;
string g_sym;
datetime g_curMonth;
int g_attempts=0;
int g_result=INVALID_HANDLE;
void Emit(string month,int head,int tail,string first,int error,string status)
{
   if(g_result!=INVALID_HANDLE)
   {
      FileWrite(g_result,month,head,tail,first,error,status);
      FileFlush(g_result);
   }
}
int OnInit()
{
   g_result=FileOpen("force-tick-ea-results.csv",FILE_COMMON|FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(g_result==INVALID_HANDLE)
   {
      PrintFormat("HFM_FORCE_TICK_EA_FATAL cannot_open_status_file error=%d",GetLastError());
      return INIT_FAILED;
   }
   FileWrite(g_result,"month","head","tail","first","error","status");
   g_sym=(InpSymbol=="")?_Symbol:InpSymbol;
   PrintFormat("HFM_FORCE_TICK_EA_BOOT connected=%d terminal_algo_allowed=%d ea_trade_allowed=%d account_trade_allowed=%d",
      (int)TerminalInfoInteger(TERMINAL_CONNECTED),
      (int)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED),
      (int)MQLInfoInteger(MQL_TRADE_ALLOWED),
      (int)AccountInfoInteger(ACCOUNT_TRADE_ALLOWED));
   Emit("BOOT",(int)TerminalInfoInteger(TERMINAL_TRADE_ALLOWED),
        (int)MQLInfoInteger(MQL_TRADE_ALLOWED),"",(int)TerminalInfoInteger(TERMINAL_CONNECTED),"EA_STARTED");
   if(!SymbolSelect(g_sym,true))
   {
      PrintFormat("HFM_FORCE_TICK_ERROR symbol=%s err=%d",g_sym,GetLastError());
      Emit("SYMBOL_ERROR",0,0,"",GetLastError(),"SYMBOL_SELECT_FAILED");
      return INIT_FAILED;
   }
   MqlDateTime dt;
   TimeToStruct(InpStartDate,dt);
   dt.day=1;dt.hour=0;dt.min=0;dt.sec=0;
   g_curMonth=StructToTime(dt);
   PrintFormat("HFM_FORCE_TICK_START symbol=%s range=%s..%s",g_sym,TimeToString(InpStartDate),TimeToString(InpEndDate));
   if(!EventSetTimer(InpPollSec))
   {
      Emit("TIMER_ERROR",0,0,"",GetLastError(),"TIMER_FAILED");
      return INIT_FAILED;
   }
   return INIT_SUCCEEDED;
}
void OnDeinit(const int reason)
{
   EventKillTimer();
   if(g_result!=INVALID_HANDLE){FileClose(g_result);g_result=INVALID_HANDLE;}
}
void OnTimer()
{
   if(g_curMonth >= InpEndDate)
   {
      PrintFormat("HFM_FORCE_TICK_DONE symbol=%s",g_sym);
      ExpertRemove();
      return;
   }
   MqlDateTime curDt,nextDt;
   TimeToStruct(g_curMonth,curDt);
   nextDt=curDt;nextDt.mon++;
   if(nextDt.mon>12){nextDt.mon=1;nextDt.year++;}
   datetime nextMonth=StructToTime(nextDt);
   datetime monthEnd=(nextMonth>InpEndDate)?InpEndDate:nextMonth;
   datetime headEnd=(datetime)MathMin((long)(g_curMonth+5*86400),(long)monthEnd);
   datetime tailStart=(datetime)MathMax((long)(monthEnd-5*86400),(long)g_curMonth);
   MqlTick headTicks[],tailTicks[];
   ResetLastError();
   int headCount=CopyTicksRange(g_sym,headTicks,COPY_TICKS_ALL,(ulong)g_curMonth*1000,(ulong)headEnd*1000);
   int headErr=GetLastError();
   ResetLastError();
   int tailCount=CopyTicksRange(g_sym,tailTicks,COPY_TICKS_ALL,(ulong)tailStart*1000,(ulong)monthEnd*1000);
   int tailErr=GetLastError();
   g_attempts++;
   string firstStr=(headCount>0)?TimeToString((datetime)(headTicks[0].time_msc/1000)):"";
   string month=StringFormat("%04d-%02d",curDt.year,curDt.mon);
   if(headCount>0 && tailCount>0)
   {
      PrintFormat("HFM_FORCE_TICK_RESULT month=%s head=%d tail=%d first=%s status=OK",month,headCount,tailCount,firstStr);
      Emit(month,headCount,tailCount,firstStr,tailErr,"OK");
      g_curMonth=nextMonth;g_attempts=0;
   }
   else if(g_attempts>=10)
   {
      PrintFormat("HFM_FORCE_TICK_RESULT month=%s head=%d tail=%d first=%s head_err=%d tail_err=%d status=NO_TICKS_RETURNED",
                  month,headCount,tailCount,firstStr,headErr,tailErr);
      Emit(month,headCount,tailCount,firstStr,tailErr,"NO_TICKS_RETURNED");
      g_curMonth=nextMonth;g_attempts=0;
   }
   else
   {
      PrintFormat("HFM_FORCE_TICK_WAIT month=%s attempt=%d head=%d tail=%d head_err=%d tail_err=%d",
                  month,g_attempts,headCount,tailCount,headErr,tailErr);
   }
   ArrayFree(headTicks);ArrayFree(tailTicks);
}
