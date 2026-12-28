#property strict
#property script_show_inputs
#define TARGET "XAUUSD_DUKASCOPY_M1"
void Result(string s){int f=FileOpen("dukascopy-month-tick-verify-result.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);if(f>=0){FileWriteString(f,s);FileClose(f);}}
void OnStart()
{
 Result("FAILED,no_readback");
 datetime start=StringToTime("2024.03.01 00:00:00");
 long startms=(long)start*1000;
 long total=0,first=0,last=0,duplicate=0,bad=0,prev=0;
 int activeDays=0;
 MqlTick rows[];
 for(int day=0;day<31;day++)
 {
  long a=startms+(long)day*86400000;
  long b=a+86400000-1;
  ResetLastError();
  int n=CopyTicksRange(TARGET,rows,COPY_TICKS_ALL,a,b);
  if(n<0){PrintFormat("P1_MONTH_COPY_FAIL day=%d error=%d",day+1,GetLastError());Result("FAILED,copyticks");TerminalClose(0);return;}
  if(n>0)activeDays++;
  for(int i=0;i<n;i++)
  {
   MqlTick t=rows[i];
   if(t.time_msc<a || t.time_msc>b || (prev>0&&t.time_msc<prev) ||
      t.bid<=0 || t.ask<t.bid || !MathIsValidNumber(t.bid) || !MathIsValidNumber(t.ask))bad++;
   if(t.time_msc==prev)duplicate++;
   if(first==0)first=t.time_msc;
   prev=last=t.time_msc;
  }
  total+=n;
  PrintFormat("P1_MONTH_DAY_COVERAGE day=%d tick_count=%d",day+1,n);
 }
 Result((bad==0&&total>1000000&&activeDays>=15?"SUCCESS":"FAILED")+","+
         (string)total+","+(string)first+","+(string)last+","+(string)activeDays+","+
         (string)duplicate+","+(string)bad);
 PrintFormat("DUKA_P1_MONTH_READBACK observed_ticks=%I64d active_days=%d invalid=%I64d",total,activeDays,bad);
 TerminalClose(0);
}
