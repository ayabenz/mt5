// Outside Strategy Tester only. Read-only Macro news archive exporter.
// Records original server-time values. DO NOT assume UTC or DST-corrected times.
#property strict
#property script_show_inputs
input datetime InpFrom=D'2025.03.01 00:00';
input datetime InpTo=D'2025.04.01 00:00';
void OnStart()
{
 string name="V57_P2_mt5_usd_high_2025_03_server_time.csv";
 string statusFile="V57_P2_mt5_calendar_status.csv";
 int report=FileOpen(statusFile,FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
 if(report==INVALID_HANDLE){Print("Cannot open news status ",GetLastError());return;}
 FileWrite(report,"status","result_count","high_count","api_error","server_time","gmt_time","offset_seconds_now","note");
 MqlCalendarValue values[];
 ResetLastError();
 int count=CalendarValueHistory(values,InpFrom,InpTo,NULL,"USD");
 int error=GetLastError();
 if(count<=0){
  FileWrite(report,"CALENDAR_UNAVAILABLE_NO_VERIFIED_ARCHIVE",count,0,error,
    TimeToString(TimeTradeServer(),TIME_DATE|TIME_SECONDS),TimeToString(TimeGMT(),TIME_DATE|TIME_SECONDS),
    TimeTradeServer()-TimeGMT(),"Tester calendar disabled or live data unavailable");
  FileClose(report);
  Print("P2_CALENDAR_UNAVAILABLE result=",count," error=",error);
  return;
 }
 int file=FileOpen(name,FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
 if(file==INVALID_HANDLE){FileWrite(report,"FILE_FAILED",count,0,GetLastError(),"","","","");FileClose(report);return;}
 FileWrite(file,"value_id","event_id","event_time_server","importance","title","currency","source","offset_now_seconds");
 int high=0;
 for(int i=0;i<ArraySize(values);i++){
  MqlCalendarEvent event;
  if(!CalendarEventById(values[i].event_id,event))continue;
  if(event.importance!=CALENDAR_IMPORTANCE_HIGH)continue;
  FileWrite(file,IntegerToString(values[i].id),IntegerToString(values[i].event_id),
     TimeToString(values[i].time,TIME_DATE|TIME_SECONDS),
     IntegerToString((int)event.importance),event.name,"USD","MetaQuotes Economic Calendar",
     IntegerToString((long)(TimeTradeServer()-TimeGMT())));
  high++;
 }
 FileFlush(file);FileClose(file);
 FileWrite(report,"SERVER_TIME_ARCHIVE_CREATED_NEEDS_HISTORICAL_DST_CONVERSION",count,high,error,
  TimeToString(TimeTradeServer(),TIME_DATE|TIME_SECONDS),TimeToString(TimeGMT(),TIME_DATE|TIME_SECONDS),
  IntegerToString((long)(TimeTradeServer()-TimeGMT())),
  "Do not use as UTC until historical offset verified against official BLS/Fed release timestamps");
 FileClose(report);
 Print("P2_CALENDAR_ARCHIVED values=",count," high=",high);
}
