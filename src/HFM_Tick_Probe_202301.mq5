#property strict
#property script_show_inputs
// Non-trading HFM demo archive availability probe. Requests only 2023-01-03.
void OnStart()
{
   const string symbol="XAUUSD";
   const string statusFile="HFM_Tick_Probe_202301.csv";
   int handle=FileOpen(statusFile,FILE_WRITE|FILE_CSV|FILE_ANSI,';');
   if(handle==INVALID_HANDLE)
   {
      Print("TICK_PROBE: status file could not be opened.");
      return;
   }
   FileWrite(handle,"date","ticks","error");
   if(!SymbolSelect(symbol,true))
   {
      FileWrite(handle,"20230103",-1,GetLastError());
      FileClose(handle);
      return;
   }
   ulong startMs=(ulong)StringToTime("2023.01.03 00:00:00")*1000;
   ulong endMs=(ulong)StringToTime("2023.01.03 23:59:59")*1000+999;
   MqlTick ticks[];
   // StartUp scripts can launch before the terminal has connected to HFM.
   for(int wait=0;wait<30 && !TerminalInfoInteger(TERMINAL_CONNECTED) && !IsStopped();wait++)
      Sleep(2000);
   int total=-1;
   int err=0;
   for(int attempt=0;attempt<5 && !IsStopped();attempt++)
   {
      ResetLastError();
      total=CopyTicksRange(symbol,ticks,COPY_TICKS_ALL,startMs,endMs);
      err=GetLastError();
      ArrayFree(ticks);
      if(total>0 && err==0) break;
      if(err!=4403) break; // ERR_HISTORY_TIMEOUT, possible ongoing synchronization
      if(attempt<4) Sleep(5000);
   }
   FileWrite(handle,"20230103",total,err);
   FileClose(handle);
   Print("TICK_PROBE: requested date 20230103; ticks=",total,"; error=",err);
}
