#property strict
#property script_show_inputs
#define TARGET "XAUUSD_DUKASCOPY_M1"
#define LIMIT 25000
void WriteResult(string x){int f=FileOpen("dukascopy-pilot-tick-verify-result.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);if(f>=0){FileWriteString(f,x);FileClose(f);}}
void OnStart()
{
 WriteResult("FAILED,no_tester_ticks");
 MqlTick ticks[];
 long base=(long)StringToTime("2024.03.05 00:00:00")*1000;
 long end=base+86400000-1;
 long total=0,prev=0,first=0,last=0,bad=0;
 int iteration=0;
 for(long from=base;from<=end && iteration<250;iteration++)
 {
  ResetLastError();
  int n=CopyTicksRange(TARGET,ticks,COPY_TICKS_ALL,from,end,LIMIT);
  if(n<0){PrintFormat("P1_COPY_TICKS_FAIL err=%d",GetLastError());WriteResult("FAILED,readback_error");return;}
  if(n==0)break;
  for(int i=0;i<n;i++)
  {
   if(ticks[i].time_msc<from||ticks[i].time_msc>end||
      (prev>0&&ticks[i].time_msc<prev)||
      ticks[i].bid<=0||ticks[i].ask<ticks[i].bid)bad++;
   if(first==0)first=ticks[i].time_msc;
   prev=ticks[i].time_msc;
   last=ticks[i].time_msc;
  }
  total+=n;
  // A chunk boundary can share millisecond ticks. To count exact duplicates,
  // advance by ms only when the full timestamp has been received.
  // Default to whole-day CopyTicksRange in one batch via LIMIT if needed.
  if(n==LIMIT)
  {
   // Cannot safely paginate same-ms clusters with CopyTicksRange's timestamp API.
   // Report an explicit partial reading rather than omit duplicate quotes.
   WriteResult("PARTIAL,"+(string)total+","+(string)first+","+(string)last+","+(string)bad);
   Print("P1_COPY_TICKS_PAGINATION_NOT_PROVEN");
   TerminalClose(0);return;
  }
  break;
 }
 WriteResult((total>1000&&bad==0?"SUCCESS":"FAILED")+","+
             (string)total+","+(string)first+","+(string)last+","+(string)bad);
 PrintFormat("DUKA_P1_TICKS_READBACK tick_count=%I64d invalid=%I64d",total,bad);
 TerminalClose(0);
}
