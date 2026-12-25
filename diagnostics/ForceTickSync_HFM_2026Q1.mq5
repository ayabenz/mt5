//+------------------------------------------------------------------+
//| ForceTickSync HFM Demo XAUUSD - Jan through Mar 2026             |
//| Based on user-provided ForceTickSync.mq5. No trading operations. |
//+------------------------------------------------------------------+
#property script_show_inputs
#property strict

input string   InpSymbol      = "XAUUSD";
input datetime InpStartDate   = D'2026.01.01 00:00';
input datetime InpEndDate     = D'2026.04.01 00:00';  // Exclusive endpoint
input int      InpMaxRetries  = 8;
input int      InpRetryWaitMs = 2500;

void OnStart()
{
   int result=FileOpen("force-tick-sync-result.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(result==INVALID_HANDLE){PrintFormat("HFM_TICK_TEST: Cannot create status file err=%d",GetLastError());return;}
   FileWrite(result,"month","head_ticks","tail_ticks","head_first","tail_last","head_error","tail_error","status");
   string sym=(InpSymbol=="") ? _Symbol : InpSymbol;
   if(!SymbolSelect(sym,true))
   {
      PrintFormat("HFM_TICK_TEST: SymbolSelect failed symbol=%s err=%d",sym,GetLastError());
      FileWrite(result,"NO_SYMBOL",0,0,"","",GetLastError(),0,"SYMBOL_NOT_AVAILABLE");
      FileClose(result);
      return;
   }
   if(InpStartDate>=InpEndDate)
   {
      FileWrite(result,"INVALID_RANGE",0,0,"","",0,0,"INVALID_RANGE");
      FileClose(result);
      return;
   }
   PrintFormat("HFM_TICK_TEST: broker=XAUUSD symbol=%s connected=%s start=%s end_exclusive=%s",
               sym,(TerminalInfoInteger(TERMINAL_CONNECTED)>0 ? "true":"false"),
               TimeToString(InpStartDate,TIME_DATE|TIME_MINUTES),
               TimeToString(InpEndDate,TIME_DATE|TIME_MINUTES));
   MqlDateTime d;
   TimeToStruct(InpStartDate,d);
   d.day=1;d.hour=0;d.min=0;d.sec=0;
   datetime current=StructToTime(d);
   int passed=0,failed=0;
   while(current<InpEndDate && !IsStopped())
   {
      MqlDateTime cd;
      TimeToStruct(current,cd);
      MqlDateTime nd=cd;
      nd.mon++;
      if(nd.mon>12){nd.mon=1;nd.year++;}
      datetime next=StructToTime(nd);
      datetime monthEnd=(next<InpEndDate ? next : InpEndDate);
      datetime headTo=current+5*86400;
      if(headTo>monthEnd)headTo=monthEnd;
      datetime tailFrom=monthEnd-5*86400;
      if(tailFrom<current)tailFrom=current;
      ulong headFromMs=(ulong)current*1000;
      ulong headToMs=(ulong)headTo*1000-1;
      ulong tailFromMs=(ulong)tailFrom*1000;
      ulong tailToMs=(ulong)monthEnd*1000-1;
      MqlTick ticks[];
      int headCount=0,tailCount=0,headErr=0,tailErr=0;
      string headFirst="",tailLast="";
      for(int attempt=1;attempt<=InpMaxRetries && !IsStopped();attempt++)
      {
         ResetLastError();
         int n=CopyTicksRange(sym,ticks,COPY_TICKS_ALL,headFromMs,headToMs);
         headErr=GetLastError();
         if(n>0)
         {
            headCount=n;
            headFirst=TimeToString((datetime)(ticks[0].time_msc/1000),TIME_DATE|TIME_SECONDS);
            break;
         }
         PrintFormat("HFM_TICK_TEST: %04d-%02d HEAD attempt=%d count=%d err=%d",cd.year,cd.mon,attempt,n,headErr);
         Sleep(InpRetryWaitMs);
      }
      ArrayFree(ticks);
      for(int attempt=1;attempt<=InpMaxRetries && !IsStopped();attempt++)
      {
         ResetLastError();
         int n=CopyTicksRange(sym,ticks,COPY_TICKS_ALL,tailFromMs,tailToMs);
         tailErr=GetLastError();
         if(n>0)
         {
            tailCount=n;
            tailLast=TimeToString((datetime)(ticks[n-1].time_msc/1000),TIME_DATE|TIME_SECONDS);
            break;
         }
         PrintFormat("HFM_TICK_TEST: %04d-%02d TAIL attempt=%d count=%d err=%d",cd.year,cd.mon,attempt,n,tailErr);
         Sleep(InpRetryWaitMs);
      }
      string month=StringFormat("%04d-%02d",cd.year,cd.mon);
      string status=(headCount>0 && tailCount>0 ? "BOTH_PROBES_HAVE_TICKS" :
                        (headCount>0 || tailCount>0 ? "PARTIAL_MONTH_PROBE" : "NO_TICKS_RETURNED"));
      if(status=="BOTH_PROBES_HAVE_TICKS")passed++;else failed++;
      FileWrite(result,month,headCount,tailCount,headFirst,tailLast,headErr,tailErr,status);
      FileFlush(result);
      PrintFormat("HFM_TICK_TEST: month=%s head_count=%d tail_count=%d first=%s last=%s head_err=%d tail_err=%d status=%s",
                 month,headCount,tailCount,headFirst,tailLast,headErr,tailErr,status);
      ArrayFree(ticks);
      current=next;
   }
   PrintFormat("HFM_TICK_TEST: COMPLETE months_with_both_probes=%d months_partial_or_missing=%d",
               passed,failed);
   FileClose(result);
}
