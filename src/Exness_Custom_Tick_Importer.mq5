#property strict
#property script_show_inputs
// Read-only source file -> isolated Custom Symbol ticks (no trading).
// The input CSV must be produced by prepare-exness-mt5-utc.py.
// One UTC day is replaced at a time, preserving source order and duplicates.
#define TARGET_SYMBOL "XAUUSD_EXNESS"
#define ORIGIN_SYMBOL "XAUUSD"
// Expand per UTC day only when necessary. Keep each daily transaction atomic.
#define BUFFER_INITIAL 750000
#define BUFFER_STEP 500000
#define BUFFER_MAX 3000000
bool g_noOverwrite=false;
bool g_replaceFullDays=false;

bool WriteResult(const string content)
{
   int f=FileOpen("exness-import-result.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(f==INVALID_HANDLE) { Print("EXNESS_IMPORT: output file unavailable",GetLastError()); return false; }
   FileWriteString(f,content+"\r\n");
   FileClose(f);
   return true;
}
bool SaveDay(MqlTick &arr[],int &size,long &accepted,long &verified)
{
   if(size<=0) return true;
   long start_ms=(long)arr[0].time_msc;
   long end_ms=(long)arr[size-1].time_msc;
   if(g_noOverwrite)
   {
      MqlTick preexisting[];
      ResetLastError();
      // Fail closed if *any* tick exists anywhere on this UTC day.
      // This prevents replacing a partial day even when incoming rows do not
      // overlap the precise first/last millisecond of the existing quotes.
      long day_start=(start_ms/86400000)*86400000;
      int existed=CopyTicksRange(TARGET_SYMBOL,preexisting,COPY_TICKS_ALL,(ulong)day_start,(ulong)(day_start+86400000-1));
      int readErr=GetLastError();
      if(existed!=0)
      {
         PrintFormat("EXNESS_IMPORT: historical backfill refuses existing tick intersection range=%I64d..%I64d count=%d error=%d",start_ms,end_ms,existed,readErr);
         return false;
      }
   }
   // Full-month refresh must clear the whole UTC day, not just [first,last]
   // millisecond from the new archive; otherwise stale old quotes can survive.
   long rangeStart=start_ms,rangeEnd=end_ms;
   if(g_replaceFullDays)
   {
      rangeStart=(start_ms/86400000)*86400000;
      rangeEnd=rangeStart+86400000-1;
   }
   ResetLastError();
   int added=CustomTicksReplace(TARGET_SYMBOL,rangeStart,rangeEnd,arr,(uint)size);
   int err=GetLastError();
   if(added!=size)
   {
      PrintFormat("EXNESS_IMPORT: CustomTicksReplace mismatch requested=%d added=%d err=%d",size,added,err);
      return false;
   }
   // Query only the inserted range. Never clear the surrounding UTC day.
   MqlTick check[];
   ResetLastError();
   int copied=CopyTicksRange(TARGET_SYMBOL,check,COPY_TICKS_ALL,(ulong)rangeStart,(ulong)rangeEnd);
   err=GetLastError();
   if(copied!=size)
   {
      PrintFormat("EXNESS_IMPORT: readback count mismatch expected=%d actual=%d err=%d",size,copied,err);
      return false;
   }
   if(copied>0)
   {
      for(int i=0;i<copied;i++)
      {
         if(check[i].time_msc!=arr[i].time_msc || MathAbs(check[i].bid-arr[i].bid)>0.0000001 || MathAbs(check[i].ask-arr[i].ask)>0.0000001)
         { PrintFormat("EXNESS_IMPORT: exact quote readback mismatch index=%d",i); return false; }
      }
      if(check[0].time_msc!=arr[0].time_msc ||
         check[copied-1].time_msc!=arr[size-1].time_msc ||
         MathAbs(check[0].bid-arr[0].bid)>0.0000001 ||
         MathAbs(check[copied-1].ask-arr[size-1].ask)>0.0000001)
      {
         Print("EXNESS_IMPORT: readback first/last timestamp or price mismatch");
         return false;
      }
   }
   accepted+=size;
   verified+=copied;
   size=0;
   return true;
}
void OnStart()
{
   WriteResult("FAILED,not_started");
   int job=FileOpen("exness-import-job.txt",FILE_READ|FILE_TXT|FILE_ANSI);
   if(job==INVALID_HANDLE) { WriteResult("FAILED,missing_job_file"); return; }
   string month=FileReadString(job);
   string mode=FileReadString(job);
   FileClose(job);
   g_noOverwrite=(mode=="no_overwrite");
   g_replaceFullDays=(mode=="replace_full_days");
   if(mode!="" && !g_noOverwrite && !g_replaceFullDays) { WriteResult("FAILED,unknown_import_mode"); return; }
   if(g_replaceFullDays && month!="202612") { WriteResult("FAILED,refresh_only_allowed_for_december_2026"); return; }
   // Backfill must never replace previously stored ticks in overlapping ranges.
   if(g_noOverwrite && (StringSubstr(month,0,4)!="2025" || StringToInteger(StringSubstr(month,4,2))<7)) { WriteResult("FAILED,backfill_month_not_allowed"); return; }
   if(StringLen(month)!=6 || StringToInteger(StringSubstr(month,0,4))<2023 ||
      StringToInteger(StringSubstr(month,0,4))>2026)
   { WriteResult("FAILED,invalid_month"); return; }
   int mon=(int)StringToInteger(StringSubstr(month,4,2));
   if(mon<1||mon>12) { WriteResult("FAILED,invalid_month"); return; }
   if(!SymbolSelect(ORIGIN_SYMBOL,true))
   { WriteResult("FAILED,origin_symbol_missing"); return; }
   bool isCustom=false;
   bool exists=SymbolExist(TARGET_SYMBOL,isCustom);
   if(exists && !isCustom) { WriteResult("FAILED,target_is_not_custom"); return; }
   if(!exists)
   {
      ResetLastError();
      if(!CustomSymbolCreate(TARGET_SYMBOL,"Historical\\Exness",ORIGIN_SYMBOL))
      {
         Print("EXNESS_IMPORT: symbol creation error=",GetLastError());
         WriteResult("FAILED,custom_symbol_create");
         return;
      }
   }
   if(!SymbolSelect(TARGET_SYMBOL,true)) { WriteResult("FAILED,symbol_select"); return; }
   int file=FileOpen("exness-import.csv",FILE_READ|FILE_CSV|FILE_ANSI,',');
   if(file==INVALID_HANDLE) { WriteResult("FAILED,csv_unavailable"); return; }
   // Four-field CSV with header: utc_timestamp_msc,bid,ask,source_volume
   string h0=FileReadString(file),h1=FileReadString(file),h2=FileReadString(file),h3=FileReadString(file);
   if(h0!="utc_timestamp_msc" || h1!="bid" || h2!="ask" || h3!="source_volume")
   { FileClose(file); WriteResult("FAILED,unexpected_csv_header"); return; }
   MqlTick buffer[];
   if(ArrayResize(buffer,BUFFER_INITIAL)!=BUFFER_INITIAL)
   { FileClose(file); WriteResult("FAILED,allocation_failure"); return; }
   int count=0;
   long rows=0,added=0,verified=0;
   long prior=-1,currentDay=-1;
   bool ok=true;
   while(!FileIsEnding(file) && !IsStopped())
   {
      string ts=FileReadString(file);
      if(ts=="") break;
      string sb=FileReadString(file),sa=FileReadString(file),sv=FileReadString(file);
      if(StringLen(ts)!=23 || StringSubstr(ts,19,1)!=".")
      { ok=false; Print("EXNESS_IMPORT: malformed timestamp at row ",rows+1); break; }
      datetime sec=StringToTime(StringSubstr(ts,0,19));
      long ms=(long)sec*1000+(long)StringToInteger(StringSubstr(ts,20,3));
      if(ms<=0 || ms<prior)
      { ok=false; Print("EXNESS_IMPORT: timestamp regression row ",rows+1); break; }
      double bid=StringToDouble(sb),ask=StringToDouble(sa);
      if(bid<=0 || ask<bid) { ok=false; Print("EXNESS_IMPORT: crossed spread or invalid quote"); break; }
      long day=(long)sec/86400;
      if(currentDay!=-1 && day!=currentDay)
      {
         if(!SaveDay(buffer,count,added,verified)) { ok=false; break; }
      }
      if(count>=ArraySize(buffer))
      {
         int oldCapacity=ArraySize(buffer);
         int newCapacity=oldCapacity+BUFFER_STEP;
         if(newCapacity>BUFFER_MAX)
         {
            ok=false;
            PrintFormat("EXNESS_IMPORT: UTC day exceeds hard memory guard day=%I64d count=%d limit=%d",day,count,BUFFER_MAX);
            break;
         }
         if(ArrayResize(buffer,newCapacity)!=newCapacity)
         {
            ok=false;
            PrintFormat("EXNESS_IMPORT: UTC daily buffer allocation failed requested=%d",newCapacity);
            break;
         }
         PrintFormat("EXNESS_IMPORT: expanded daily buffer from %d to %d ticks, day=%I64d",oldCapacity,newCapacity,day);
      }
      MqlTick t={};
      t.time=sec;
      t.time_msc=ms;
      t.bid=bid; t.ask=ask; t.last=0.0; t.volume=0; t.volume_real=0.0;
      t.flags=TICK_FLAG_BID|TICK_FLAG_ASK;
      buffer[count++]=t;
      currentDay=day;
      prior=ms;
      rows++;
   }
   FileClose(file);
   if(ok && !IsStopped() && count>0)
      ok=SaveDay(buffer,count,added,verified);
   if(IsStopped()) ok=false;
   if(rows<=0 || rows!=added || rows!=verified) ok=false;
   string outcome=ok?"SUCCESS":"FAILED";
   WriteResult(outcome+","+month+","+IntegerToString(rows)+","+
               IntegerToString(added)+","+IntegerToString(verified));
   PrintFormat("EXNESS_IMPORT: status=%s month=%s rows=%I64d added=%I64d readback=%I64d",outcome,month,rows,added,verified);
}
