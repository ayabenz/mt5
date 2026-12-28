#property strict
#property script_show_inputs
// Verify an immutable Dukascopy M1 cache by asking MT5 to read the actual custom history.
void WriteResult(const string value)
{
   int fd=FileOpen("dukascopy-m1-verified.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(fd!=INVALID_HANDLE){FileWriteString(fd,value+"\r\n");FileClose(fd);}
}
void OnStart()
{
   WriteResult("FAILED,not_started");
   int fd=FileOpen("dukascopy-m1-verify-job.txt",FILE_READ|FILE_TXT|FILE_ANSI);
   if(fd==INVALID_HANDLE){WriteResult("FAILED,job_unavailable");return;}
   int year=(int)StringToInteger(FileReadString(fd));
   long expected=(long)StringToInteger(FileReadString(fd));
   FileClose(fd);
   if(year<2021 || year>2026 || expected<1000)
   { WriteResult("FAILED,invalid_input");return; }
   string symbol="XAUUSD_DUKASCOPY_M1";
   bool custom=false;
   bool exists=SymbolExist(symbol,custom);
   if(!exists)
   {
      if(SymbolSelect("XAUUSD",true))
         CustomSymbolCreate(symbol,"Historical\\Dukascopy","XAUUSD");
      else
         CustomSymbolCreate(symbol,"Historical\\Dukascopy",NULL);
      exists=SymbolExist(symbol,custom);
   }
   if(!exists || !custom || !SymbolSelect(symbol,true))
   { WriteResult("FAILED,custom_symbol_registration");return; }
   long total=0;
   datetime firstBar=0,lastBar=0;
   for(int month=1;month<=12;month++)
   {
      datetime start=StringToTime(StringFormat("%04d.%02d.01 00:00:00",year,month));
      datetime end=(month==12)
         ?StringToTime(StringFormat("%04d.01.01 00:00:00",year+1))-1
         :StringToTime(StringFormat("%04d.%02d.01 00:00:00",year,month+1))-1;
      MqlRates bars[];
      int n=-1;
      int lastError=0;
      for(int attempt=0;attempt<12;attempt++)
      {
         ResetLastError();
         n=CopyRates(symbol,PERIOD_M1,start,end,bars);
         lastError=GetLastError();
         if(n>=0) break;
         Sleep(1500);
      }
      if(n<0)
      {
         PrintFormat("DUKASCOPY_VERIFY monthly series not ready month=%d error=%d",month,lastError);
         WriteResult("FAILED,month_"+IntegerToString(month)+"_error_"+IntegerToString(lastError));
         TerminalClose(0);
         return;
      }
      if(n>0)
      {
         if(bars[0].time<start || bars[n-1].time>end ||
            (lastBar>0 && bars[0].time<=lastBar))
         {
            WriteResult("FAILED,month_chronology");
            TerminalClose(0);
            return;
         }
         if(firstBar==0) firstBar=bars[0].time;
         lastBar=bars[n-1].time;
         total+=n;
      }
   }
   if(total!=expected)
   {
      PrintFormat("DUKASCOPY_VERIFY yearly mismatch actual=%I64d expected=%I64d",total,expected);
      WriteResult("FAILED,bar_count_mismatch_"+IntegerToString(total)+"_maxbars_"+IntegerToString(TerminalInfoInteger(TERMINAL_MAXBARS)));
      TerminalClose(0);
      return;
   }
   WriteResult("SUCCESS,"+IntegerToString(year)+","+IntegerToString(total)+","+
               IntegerToString((long)firstBar)+","+IntegerToString((long)lastBar));
   PrintFormat("DUKASCOPY_M1_VERIFIED year=%d bars=%d",year,(int)total);
   TerminalClose(0);
}
