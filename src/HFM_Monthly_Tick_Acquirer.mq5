#property strict
#property script_show_inputs
// Non-trading monthly XAUUSD tick request. MT5 stores successful CopyTicksRange
// synchronization in its own tick database. This script exports metadata ONLY.
void OnStart()
{
   const string symbol="XAUUSD";
   int request=FileOpen("hfm-backfill-month.txt",FILE_READ|FILE_TXT|FILE_ANSI);
   if(request==INVALID_HANDLE) { Print("BACKFILL: month request missing"); return; }
   string month=FileReadString(request);
   FileClose(request);
   if(StringLen(month)!=6 || StringSubstr(month,0,4)<"2023" ||
      StringSubstr(month,0,4)>"2026")
   {
      Print("BACKFILL: month outside approved history");
      return;
   }
   int monthNumber=(int)StringToInteger(StringSubstr(month,4,2));
   if(monthNumber<1 || monthNumber>12) { Print("BACKFILL: invalid month"); return; }
   int output=FileOpen("hfm-backfill-result.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(output==INVALID_HANDLE) { Print("BACKFILL: output file unavailable"); return; }
   string firstDay=StringSubstr(month,0,4)+"."+StringSubstr(month,4,2)+".01";
   datetime start=StringToTime(firstDay);
   datetime limit=start+PeriodSeconds(PERIOD_D1)*32;
   MqlDateTime next;
   TimeToStruct(start,next);
   if(next.mon==12) { next.mon=1; next.year++; }
   else { next.mon++; }
   next.day=1;
   next.hour=0; next.min=0; next.sec=0;
   datetime end=StructToTime(next);
   if(end>TimeGMT()) end=TimeGMT();
   for(int wait=0;wait<45 && !TerminalInfoInteger(TERMINAL_CONNECTED) && !IsStopped();wait++)
      Sleep(2000);
   bool connected=(bool)TerminalInfoInteger(TERMINAL_CONNECTED);
   bool serverOk=(AccountInfoString(ACCOUNT_SERVER)=="HFMarketsGlobal-Demo4");
   bool selected=SymbolSelect(symbol,true);
   int requestedDays=0;
   int positiveDays=0;
   int failedDays=0;
   long tickTotal=0;
   if(connected && serverOk && selected && start<end)
   {
      for(datetime day=start;day<end && !IsStopped();day+=86400)
      {
         datetime dayEnd=day+86400;
         if(dayEnd>end) dayEnd=end;
         ulong fromMs=(ulong)day*1000;
         ulong toMs=(ulong)dayEnd*1000-1;
         int got=-1;
         int err=0;
         MqlTick ticks[];
         for(int retry=0;retry<2 && !IsStopped();retry++)
         {
            ResetLastError();
            got=CopyTicksRange(symbol,ticks,COPY_TICKS_ALL,fromMs,toMs);
            err=GetLastError();
            ArrayFree(ticks);
            if(err!=4403) break;
            Sleep(2500);
         }
         requestedDays++;
         if(got>0) { positiveDays++; tickTotal+=got; }
         if(got<0 || err!=0) failedDays++;
         FileWriteString(output,"DAY,"+TimeToString(day,TIME_DATE)+","+
                         IntegerToString(got)+","+IntegerToString(err)+"\r\n");
         FileFlush(output);
      }
   }
   FileWriteString(output,"FINAL,"+month+","+
                   IntegerToString((int)connected)+","+
                   IntegerToString((int)serverOk)+","+
                   IntegerToString((int)selected)+","+
                   IntegerToString(requestedDays)+","+
                   IntegerToString(positiveDays)+","+
                   IntegerToString(failedDays)+","+
                   IntegerToString(tickTotal)+"\r\n");
   FileClose(output);
   Print("BACKFILL: summary generated, month=",month,
         ", connected=",connected,", server_ok=",serverOk,
         ", days_requested=",requestedDays,", positive_days=",positiveDays,
         ", errors=",failedDays);
}
