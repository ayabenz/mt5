#property strict
#property script_show_inputs
// Non-trading HFM native tick sampler; a training day with existing archive.
#define SYM "XAUUSD"
#define D "2026.09.15"
void OnStart()
{
 int h=FileOpen("hfm-tick-compare-20260915.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
 if(h==INVALID_HANDLE){Print("HFM_PARITY_EXPORT_OPEN_FAILED");TerminalClose(1);return;}
 FileWrite(h,"minute_server","ticks","bid_open","ask_open","bid_close","ask_close",
           "bid_min","bid_max","ask_min","ask_max","median_spread_sample","p95_spread_sample");
 long start=(long)StringToTime(D+" 00:00:00")*1000;
 long end=start+86400000-1;
 long total=0,invalid=0,nonempty=0,prev=0;
 // Chunk by hour to cap memory; save per-minute rows and a bounded spread sample.
 for(int hour=0;hour<24 && !IsStopped();hour++)
 {
  long from=start+(long)hour*3600000;
  long until=from+3600000-1;
  MqlTick ticks[];
  ResetLastError();
  int n=CopyTicksRange(SYM,ticks,COPY_TICKS_ALL,from,until);
  int err=GetLastError();
  if(n<0){PrintFormat("HFM_PARITY_COPY_FAILED hour=%d err=%d",hour,err);FileClose(h);TerminalClose(2);return;}
  int idx=0;
  while(idx<n && !IsStopped())
  {
   long minute=ticks[idx].time_msc/60000;
   int begin=idx;
   double minBid=DBL_MAX,maxBid=-DBL_MAX,minAsk=DBL_MAX,maxAsk=-DBL_MAX;
   double bidOpen=ticks[idx].bid,askOpen=ticks[idx].ask,bidClose=0,askClose=0;
   double samples[];
   int ns=0;
   while(idx<n && ticks[idx].time_msc/60000==minute)
   {
    MqlTick t=ticks[idx];
    if(t.time_msc<from||t.time_msc>until||(prev>0&&t.time_msc<prev)||
       t.bid<=0||t.ask<t.bid||!MathIsValidNumber(t.bid)||!MathIsValidNumber(t.ask)){invalid++;}
    prev=t.time_msc;
    minBid=MathMin(minBid,t.bid);maxBid=MathMax(maxBid,t.bid);
    minAsk=MathMin(minAsk,t.ask);maxAsk=MathMax(maxAsk,t.ask);
    bidClose=t.bid;askClose=t.ask;
    // Deterministically keep up to one every 10 ticks for quantiles.
    if((idx-begin)%10==0)
    {
     ArrayResize(samples,ns+1);
     samples[ns++]=t.ask-t.bid;
    }
    idx++;
   }
   if(ns<1)continue;
   ArraySort(samples);
   int pi=(int)MathFloor((ns-1)*0.95);
   datetime timeMinute=(datetime)(minute*60);
   FileWrite(h,TimeToString(timeMinute,TIME_DATE|TIME_MINUTES),idx-begin,
      DoubleToString(bidOpen,5),DoubleToString(askOpen,5),
      DoubleToString(bidClose,5),DoubleToString(askClose,5),
      DoubleToString(minBid,5),DoubleToString(maxBid,5),
      DoubleToString(minAsk,5),DoubleToString(maxAsk,5),
      DoubleToString(samples[ns/2],5),DoubleToString(samples[pi],5));
   total+=idx-begin;
   nonempty++;
  }
  PrintFormat("HFM_PARITY_HOUR hour=%d ticks=%d",hour,n);
 }
 FileClose(h);
 int f=FileOpen("hfm-tick-compare-20260915-result.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
 if(f!=INVALID_HANDLE){
  FileWriteString(f,(total>1000 && invalid==0?"SUCCESS":"FAILED")+","+
     (string)total+","+(string)nonempty+","+(string)invalid);
  FileClose(f);
 }
 PrintFormat("HFM_PARITY_DONE total=%I64d minutes=%I64d invalid=%I64d",total,nonempty,invalid);
 TerminalClose(0);
}
