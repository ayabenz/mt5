#property strict
#property script_show_inputs
// P1: import observed *historical* Dukascopy ticks. Not synthetic.
// Restore the 2024 Dukascopy M1 snapshot before executing this script.
#define TARGET "XAUUSD_DUKASCOPY_M1"
#define BATCH 40000
string RESULT="dukascopy-month-tick-import-result.txt";

void Status(const string value)
{
 int h=FileOpen(RESULT,FILE_WRITE|FILE_TXT|FILE_ANSI);
 if(h>=0){FileWriteString(h,value+"\r\n");FileClose(h);}
}
bool FlushTicks(MqlTick &batch[],int count,long &total)
{
 if(count<=0)return true;
 MqlTick slice[];
 if(ArrayResize(slice,count)!=count)return false;
 ArrayCopy(slice,batch,0,0,count);
 ResetLastError();
 // For historical ticks use CustomTicksReplace, not CustomTicksAdd.
 // Each batch's time interval is disjoint, even for same-ms quotes.
 int replaced=CustomTicksReplace(TARGET,slice[0].time_msc,slice[count-1].time_msc,slice);
 if(replaced<0)
 {
  PrintFormat("P1_TICK_REPLACE_ERROR batch=%d error=%d",count,GetLastError());
  return false;
 }
 total+=count;
 return true;
}
void OnStart()
{
 Status("FAILED,not_started");
 bool isCustom=false;
 if(!SymbolExist(TARGET,isCustom)||!isCustom||!SymbolSelect(TARGET,true))
 {Status("FAILED,target_custom_symbol_absent");return;}
 int h=FileOpen("dukascopy-month-real-ticks.csv",FILE_READ|FILE_CSV|FILE_ANSI,',');
 if(h==INVALID_HANDLE){Status("FAILED,tick_csv_absent");return;}
 string a=FileReadString(h),b=FileReadString(h),c=FileReadString(h);
 if(a!="time_msc"||b!="bid"||c!="ask"){FileClose(h);Status("FAILED,wrong_tick_header");return;}
 MqlTick buffer[];
 if(ArrayResize(buffer,BATCH)!=BATCH){FileClose(h);Status("FAILED,allocation");return;}
 int used=0;
 long total=0,firstMs=0,lastMs=0,prevMs=0,duplicates=0;
 bool valid=true;
 while(!FileIsEnding(h)&&!IsStopped())
 {
  string stamp=FileReadString(h);
  if(stamp=="")break;
  string bidStr=FileReadString(h),askStr=FileReadString(h);
  long ms=(long)StringToInteger(stamp);
  double bid=StringToDouble(bidStr),ask=StringToDouble(askStr);
  // Freeze this month to previously inspected 2024 March training data; no 2026 holdout.
  datetime dt=(datetime)(ms/1000);
  MqlDateTime t;TimeToStruct(dt,t);
  if(ms<=0||(prevMs>0&&ms<prevMs)||bid<=0||ask<bid||
     !MathIsValidNumber(bid)||!MathIsValidNumber(ask)||
     t.year!=2024||t.mon!=3)
  {valid=false;Print("P1_IMPORT_INVALID_TICK");break;}
  // Avoid splitting an identical-millisecond cluster between replace ranges.
  if(used==BATCH && ms!=buffer[used-1].time_msc)
  {
   if(!FlushTicks(buffer,used,total)){valid=false;break;}
   used=0;
  }
  if(used>=ArraySize(buffer))
    if(ArrayResize(buffer,used+1000)!=used+1000){valid=false;break;}
  MqlTick tick;
  ZeroMemory(tick);
  tick.time=dt;
  tick.time_msc=ms;
  tick.bid=bid;
  tick.ask=ask;
  tick.flags=TICK_FLAG_BID|TICK_FLAG_ASK;
  buffer[used++]=tick;
  if(firstMs==0)firstMs=ms;
  if(prevMs==ms)duplicates++;
  prevMs=ms;
  lastMs=ms;
 }
 FileClose(h);
 if(valid&&used>0)valid=FlushTicks(buffer,used,total);
 if(total<1000||IsStopped())valid=false;
 Status((valid?"SUCCESS":"FAILED")+","+(string)total+","+
        (string)firstMs+","+(string)lastMs+","+(string)duplicates);
 PrintFormat("DUKA_P1_TICK_IMPORT status=%s count=%I64d duplicates_msc=%I64d",
             valid?"SUCCESS":"FAILED",total,duplicates);
 TerminalClose(0);
}
