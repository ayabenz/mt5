#property strict
#property script_show_inputs
// Histogram/probe only; no trading and no CustomTicksAdd/Replace.
// Reports the first available tick per completed M5 bucket, where EA checks spread.
input double InpSpreadLimit=0.30;
input datetime InpStart=D'2025.03.03 00:00';
input datetime InpEndExclusive=D'2025.03.10 00:00';
string g_symbol="XAUUSD_HISTDATA";
int g_file=INVALID_HANDLE;
double Quantile(double &a[],int size,double fraction)
{
 if(size<=0)return -1;
 double pos=(size-1)*fraction;
 int lower=(int)MathFloor(pos),upper=(int)MathCeil(pos);
 return a[lower]+(a[upper]-a[lower])*(pos-lower);
}
void OnStart()
{
 bool custom=false;
 bool exists=SymbolExist(g_symbol,custom);
 if(!exists)
 {
   bool origin=false;
   for(int k=0;k<12 && !origin;k++){origin=SymbolSelect("XAUUSD",true);if(!origin)Sleep(3000);}
   ResetLastError();
   bool created=CustomSymbolCreate(g_symbol,"Historical\\HistData",origin?"XAUUSD":NULL);
   PrintFormat("HIST_SPREAD_REGISTER created=%d err=%d",(int)created,GetLastError());
   exists=SymbolExist(g_symbol,custom);
 }
 if(!exists||!custom||!SymbolSelect(g_symbol,true))
 {
   PrintFormat("HIST_SPREAD_FATAL custom_symbol_missing found=%d custom=%d",(int)exists,(int)custom);
   TerminalClose(0);return;
 }
 g_file=FileOpen("histdata-spread-audit.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
 if(g_file==INVALID_HANDLE){PrintFormat("HIST_SPREAD_FATAL csv_open_error=%d",GetLastError());TerminalClose(0);return;}
 FileWrite(g_file,"date","ticks","valid_quotes","tick_spread_above","tick_spread_equal","m5_first_ticks","session_first_ticks","session_above","session_equal","session_p50","session_p90","session_p95","session_min","session_max","error","first_msc","last_msc");
 long totalTicks=0,totalValid=0,totalAbove=0,totalEqual=0,totalBars=0,totalSession=0,totalSessionAbove=0,totalSessionEqual=0;
 double allSessionSpreads[];int allN=0;
 int tradingDays=0,days=0,errors=0;
 for(datetime day=InpStart;day<InpEndExclusive && !IsStopped();day+=86400)
 {
   MqlDateTime dayInfo;TimeToStruct(day,dayInfo);
   MqlTick ticks[];
   ResetLastError();
   int n=CopyTicksRange(g_symbol,ticks,COPY_TICKS_ALL,(ulong)day*1000,(ulong)(day+86400)*1000-1);
   int err=GetLastError();
   if(n<0){PrintFormat("HIST_SPREAD_FATAL read_failure day=%s count=%d error=%d",TimeToString(day,TIME_DATE),n,err);errors++;n=0;}
   long valid=0,above=0,equal=0,barCount=0,sessionCount=0,sessionAbove=0,sessionEqual=0;
   double spreadSamples[];int sampleN=0;
   long lastBar=-1;
   string first="",last="";
   if(n>0){first=StringFormat("%I64u",ticks[0].time_msc);last=StringFormat("%I64u",ticks[n-1].time_msc);}
   for(int i=0;i<n;i++)
   {
     if(ticks[i].bid<=0||ticks[i].ask<ticks[i].bid)continue;
     valid++;
     double spread=ticks[i].ask-ticks[i].bid;
     if(spread>InpSpreadLimit+1e-7)above++;
     else if(MathAbs(spread-InpSpreadLimit)<1e-7)equal++;
     long bar=(long)ticks[i].time/300;
     if(bar==lastBar)continue;
     lastBar=bar;barCount++;
     MqlDateTime info;TimeToStruct(ticks[i].time,info);
     if(info.day_of_week==0||info.day_of_week==6||info.hour<8||info.hour>=21)continue;
     sessionCount++;
     if(spread>InpSpreadLimit+1e-7)sessionAbove++;
     else if(MathAbs(spread-InpSpreadLimit)<1e-7)sessionEqual++;
     int updated=ArrayResize(spreadSamples,sampleN+1,256);
     if(updated!=sampleN+1){Print("HIST_SPREAD_FATAL sample allocation failed");errors++;break;}
     spreadSamples[sampleN++]=spread;
     int totalUpdated=ArrayResize(allSessionSpreads,allN+1,512);
     if(totalUpdated!=allN+1){Print("HIST_SPREAD_FATAL total allocation failed");errors++;break;}
     allSessionSpreads[allN++]=spread;
   }
   if(sampleN>0)ArraySort(spreadSamples);
   double p50=Quantile(spreadSamples,sampleN,0.5),p90=Quantile(spreadSamples,sampleN,0.9),p95=Quantile(spreadSamples,sampleN,0.95);
   double minimum=sampleN>0?spreadSamples[0]:-1,maximum=sampleN>0?spreadSamples[sampleN-1]:-1;
   FileWrite(g_file,TimeToString(day,TIME_DATE),n,valid,above,equal,barCount,sessionCount,sessionAbove,sessionEqual,
      DoubleToString(p50,5),DoubleToString(p90,5),DoubleToString(p95,5),
      DoubleToString(minimum,5),DoubleToString(maximum,5),err,first,last);
   FileFlush(g_file);
   PrintFormat("HIST_SPREAD_DAY date=%s ticks=%d session_m5=%d over_limit=%d p50=%.4f p90=%.4f error=%d",
      TimeToString(day,TIME_DATE),n,sessionCount,sessionAbove,p50,p90,err);
   if(n>0&&dayInfo.day_of_week>=1&&dayInfo.day_of_week<=5)tradingDays++;
   totalTicks+=n;totalValid+=valid;totalAbove+=above;totalEqual+=equal;totalBars+=barCount;
   totalSession+=sessionCount;totalSessionAbove+=sessionAbove;totalSessionEqual+=sessionEqual;days++;
   ArrayFree(ticks);
 }
 if(allN>0)ArraySort(allSessionSpreads);
 FileWrite(g_file,"TOTAL",totalTicks,totalValid,totalAbove,totalEqual,totalBars,totalSession,totalSessionAbove,totalSessionEqual,
   DoubleToString(Quantile(allSessionSpreads,allN,0.5),5),
   DoubleToString(Quantile(allSessionSpreads,allN,0.9),5),
   DoubleToString(Quantile(allSessionSpreads,allN,0.95),5),
   DoubleToString(allN>0?allSessionSpreads[0]:-1,5),
   DoubleToString(allN>0?allSessionSpreads[allN-1]:-1,5),errors,"","");
 FileClose(g_file);
 PrintFormat("HIST_SPREAD_COMPLETE days=%d trading_days=%d ticks=%I64d session_m5=%I64d above_limit=%I64d errors=%d",days,tradingDays,totalTicks,totalSession,totalSessionAbove,errors);
 TerminalClose(0);
}
