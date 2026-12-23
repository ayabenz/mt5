#property strict
#property script_show_inputs
// Read-only HFM Demo4 diagnostic. No trading calls and no raw ticks exported.
void OnStart()
{
   const string symbol="XAUUSD";
   int h=FileOpen("hfm-history-boundary.csv",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(h==INVALID_HANDLE) { Print("HISTORY_DIAG: output unavailable error=",GetLastError()); return; }
   FileWriteString(h,"kind,date,ticks,tick_error,first_tick_ms,last_tick_ms,m1_bars,m1_error,first_bar,last_bar\r\n");
   for(int w=0;w<45 && !TerminalInfoInteger(TERMINAL_CONNECTED) && !IsStopped();w++) Sleep(2000);
   bool connected=(bool)TerminalInfoInteger(TERMINAL_CONNECTED);
   bool server=(AccountInfoString(ACCOUNT_SERVER)=="HFMarketsGlobal-Demo4");
   bool selected=SymbolSelect(symbol,true);
   if(!connected || !server || !selected)
   {
      FileWriteString(h,"ERROR,connection_or_broker_or_symbol_invalid\r\n");
      FileClose(h);
      return;
   }
   datetime from=StringToTime("2026.05.18 00:00:00");
   datetime until=StringToTime("2026.07.04 00:00:00");
   datetime oldDay=StringToTime("2025.03.03 00:00:00");
   for(int i=-1;i<47 && !IsStopped();i++)
   {
      datetime day=(i==-1 ? oldDay : from+i*86400);
      if(day>=until) break;
      MqlTick ticks[];
      int count=-1,te=0;
      ulong first=0,last=0;
      for(int attempt=0;attempt<5 && !IsStopped();attempt++)
      {
         ResetLastError();
         count=CopyTicksRange(symbol,ticks,COPY_TICKS_ALL,(ulong)day*1000,(ulong)(day+86400)*1000-1);
         te=GetLastError();
         if(count>0) { first=ticks[0].time_msc; last=ticks[count-1].time_msc; }
         ArrayFree(ticks);
         if(te!=4403) break;
         if(attempt<4) Sleep(6000);
      }
      MqlRates rates[];
      int bars=-1,be=0;
      datetime firstBar=0,lastBar=0;
      for(int attempt=0;attempt<4 && !IsStopped();attempt++)
      {
         ResetLastError();
         bars=CopyRates(symbol,PERIOD_M1,day,day+86400-1,rates);
         be=GetLastError();
         if(bars>0) { firstBar=rates[0].time; lastBar=rates[bars-1].time; }
         ArrayFree(rates);
         if(bars>=0 && be!=4403) break;
         if(attempt<3) Sleep(3000);
      }
      FileWriteString(h,"DAY,"+TimeToString(day,TIME_DATE)+","+IntegerToString(count)+","+
         IntegerToString(te)+","+(string)first+","+(string)last+","+
         IntegerToString(bars)+","+IntegerToString(be)+","+
         TimeToString(firstBar,TIME_DATE|TIME_MINUTES)+","+
         TimeToString(lastBar,TIME_DATE|TIME_MINUTES)+"\r\n");
      FileFlush(h);
   }
   long serverFirst=0,terminalFirst=0,localM1First=0;
   bool sv=SeriesInfoInteger(symbol,PERIOD_M1,SERIES_SERVER_FIRSTDATE,serverFirst);
   bool tv=SeriesInfoInteger(symbol,PERIOD_M1,SERIES_TERMINAL_FIRSTDATE,terminalFirst);
   bool lv=SeriesInfoInteger(symbol,PERIOD_M1,SERIES_FIRSTDATE,localM1First);
   FileWriteString(h,"SUMMARY,server_firstdate,"+(string)serverFirst+","+(string)((int)sv)+
                     ",terminal_firstdate,"+(string)terminalFirst+","+(string)((int)tv)+
                     ",m1_firstdate,"+(string)localM1First+","+(string)((int)lv)+"\r\n");
   FileClose(h);
   Print("HISTORY_DIAG: completed boundary scan; metadata only");
}
