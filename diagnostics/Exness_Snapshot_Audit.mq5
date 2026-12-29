#property strict
#property script_show_inputs
// Read-only audit of restored Exness native custom symbol, daily UTC ticks.
// No trading, no history mutation, no fallback to broker quotes.
#define TARGET "XAUUSD_EXNESS"
void OnStart()
{
   bool custom=false;
   bool found=SymbolExist(TARGET,custom);
   if(!found)
   {
      bool base=SymbolSelect("XAUUSD",true);
      bool created=CustomSymbolCreate(TARGET,"Historical\\Exness",base?"XAUUSD":NULL);
      PrintFormat("EXNESS_AUDIT_REGISTER base=%d created=%d error=%d",(int)base,(int)created,GetLastError());
      found=SymbolExist(TARGET,custom);
   }
   bool selected=found && custom && SymbolSelect(TARGET,true);
   int f=FileOpen("exness-snapshot-audit.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
   if(f==INVALID_HANDLE) { Print("EXNESS_AUDIT_FAIL output",GetLastError()); TerminalClose(1); return; }
   FileWrite(f,"date","weekday","ticks","first_msc","last_msc","err","invalid_quote","symbol_custom");
   if(!selected) {
      FileWrite(f,"NOT_REGISTERED",0,0,0,0,GetLastError(),0,0);
      FileClose(f); TerminalClose(2); return;
   }
   datetime start=D'2025.01.01 00:00';
   datetime stop=D'2026.12.29 00:00'; // last 2026 snapshot from Dec-28 partial archive
   MqlTick ticks[];
   long total=0;
   int days=0, weekdayEmpty=0, bad=0, errors=0;
   for(datetime day=start; day<stop && !IsStopped(); day+=86400)
   {
      ulong from=(ulong)((long)day)*1000;
      ulong to=from+86400000-1;
      ResetLastError();
      int n=CopyTicksRange(TARGET,ticks,COPY_TICKS_ALL,from,to);
      int err=GetLastError();
      if(n<0) {errors++; n=0;}
      int invalid=0;
      for(int i=0;i<n;i++)
         if(ticks[i].time_msc<(long)from || ticks[i].time_msc>(long)to || ticks[i].bid<=0 || ticks[i].ask<ticks[i].bid) invalid++;
      MqlDateTime parts={};
      TimeToStruct(day,parts);
      int weekday=parts.day_of_week; // 0 Sun, 6 Sat
      if(weekday>0 && weekday<6 && n==0) weekdayEmpty++;
      string first=n>0?StringFormat("%I64d",ticks[0].time_msc):"";
      string last=n>0?StringFormat("%I64d",ticks[n-1].time_msc):"";
      FileWrite(f,TimeToString(day,TIME_DATE),weekday,n,first,last,err,invalid,1);
      total+=n;bad+=invalid;days++;
   }
   FileClose(f);
   PrintFormat("EXNESS_AUDIT_RESULT days=%d ticks=%I64d weekday_empty=%d invalid=%d errors=%d custom=1",days,total,weekdayEmpty,bad,errors);
   TerminalClose((errors==0 && bad==0 && total>0)?0:3);
}
