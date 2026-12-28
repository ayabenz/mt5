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
   datetime start=StringToTime(IntegerToString(year)+".01.01 00:00:00");
   datetime end=StringToTime(IntegerToString(year)+".12.31 23:59:59");
   MqlRates bars[];
   ResetLastError();
   int n=CopyRates(symbol,PERIOD_M1,start,end,bars);
   int error=GetLastError();
   if(n!=expected)
   {
      PrintFormat("DUKASCOPY_VERIFY row count mismatch actual=%d expected=%I64d error=%d",n,expected,error);
      WriteResult("FAILED,bar_count_mismatch");
      TerminalClose(0);
      return;
   }
   if(n<1 || bars[0].time<start || bars[n-1].time>end)
   { WriteResult("FAILED,bar_boundaries");TerminalClose(0);return; }
   WriteResult("SUCCESS,"+IntegerToString(year)+","+IntegerToString(n)+","+
               IntegerToString((long)bars[0].time)+","+IntegerToString((long)bars[n-1].time));
   PrintFormat("DUKASCOPY_M1_VERIFIED year=%d bars=%d",year,n);
   TerminalClose(0);
}
