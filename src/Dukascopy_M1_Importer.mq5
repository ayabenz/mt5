#property strict
#property script_show_inputs
// Import observed Dukascopy M1 candles into an isolated MT5 custom symbol.
// Never fabricate intraminute ticks or claim real-tick execution.
#define SYMBOL "XAUUSD_DUKASCOPY_M1"
#define ORIGIN "XAUUSD"
#define LIMIT 12000

void WriteStatus(const string message)
{
   int handle=FileOpen("dukascopy-m1-result.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
   if(handle==INVALID_HANDLE) return;
   FileWriteString(handle,message+"\r\n");
   FileClose(handle);
}

bool FlushRates(MqlRates &rates[],const int n,long &total)
{
   if(n<=0) return true;
   ResetLastError();
   int processed=CustomRatesUpdate(SYMBOL,rates,n);
   if(processed!=n)
   {
      PrintFormat("DUKASCOPY_IMPORT rates mismatch requested=%d processed=%d err=%d",n,processed,GetLastError());
      return false;
   }
   total+=n;
   return true;
}

void OnStart()
{
   WriteStatus("FAILED,not_started");
   if(!SymbolSelect(ORIGIN,true))
   {
      WriteStatus("FAILED,origin_symbol_unavailable");
      return;
   }
   bool custom=false;
   bool exists=SymbolExist(SYMBOL,custom);
   if(exists && !custom)
   {
      WriteStatus("FAILED,target_not_custom");
      return;
   }
   if(!exists && !CustomSymbolCreate(SYMBOL,"Historical\\Dukascopy",ORIGIN))
   {
      WriteStatus("FAILED,create_symbol");
      return;
   }
   if(!SymbolSelect(SYMBOL,true))
   {
      WriteStatus("FAILED,select_symbol");
      return;
   }
   int fd=FileOpen("dukascopy-m1.csv",FILE_READ|FILE_CSV|FILE_ANSI,',');
   if(fd==INVALID_HANDLE)
   {
      WriteStatus("FAILED,input_csv_missing");
      return;
   }
   string h0=FileReadString(fd),h1=FileReadString(fd),h2=FileReadString(fd),
          h3=FileReadString(fd),h4=FileReadString(fd),h5=FileReadString(fd),h6=FileReadString(fd);
   if(h0!="utc" || h1!="bid_open" || h2!="bid_high" ||
      h3!="bid_low" || h4!="bid_close" || h5!="ask_open" || h6!="ask_close")
   {
      FileClose(fd);
      WriteStatus("FAILED,invalid_csv_header");
      return;
   }
   MqlRates buffer[];
   if(ArrayResize(buffer,LIMIT)!=LIMIT)
   {
      FileClose(fd);
      WriteStatus("FAILED,allocation");
      return;
   }
   int used=0;
   long total=0;
   long first=0,last=0,previous=0;
   int year=0;
   bool valid=true;
   double point=SymbolInfoDouble(SYMBOL,SYMBOL_POINT);
   if(point<=0) point=0.01;
   while(!FileIsEnding(fd) && !IsStopped())
   {
      string ts=FileReadString(fd);
      if(ts=="") break;
      double op=StringToDouble(FileReadString(fd));
      double hi=StringToDouble(FileReadString(fd));
      double lo=StringToDouble(FileReadString(fd));
      double cl=StringToDouble(FileReadString(fd));
      double askOpen=StringToDouble(FileReadString(fd));
      double askClose=StringToDouble(FileReadString(fd));
      datetime time=StringToTime(ts);
      MqlDateTime parts;
      TimeToStruct(time,parts);
      if(time<=0 || parts.sec!=0 || parts.hour<0 || (long)time<=previous ||
         (previous>0 && ((long)time-previous)<60) ||
         op<=0 || lo<=0 || hi<op || hi<cl || lo>op || lo>cl ||
         askOpen<op || askClose<cl)
      {
         valid=false;
         Print("DUKASCOPY_IMPORT invalid row at ",ts);
         break;
      }
      if(year==0) year=parts.year;
      if(parts.year!=year)
      {
         valid=false;
         Print("DUKASCOPY_IMPORT mixed years prohibited");
         break;
      }
      MqlRates bar;
      ZeroMemory(bar);
      bar.time=time;
      bar.open=op;
      bar.high=hi;
      bar.low=lo;
      bar.close=cl;
      bar.tick_volume=1;   // Proxy only; no observed tick count in M1 source.
      bar.real_volume=0;   // Source volume is not broker trade volume.
      bar.spread=(int)MathMax(0,MathRound((askClose-cl)/point));
      buffer[used++]=bar;
      if(first==0) first=(long)time;
      last=(long)time;
      previous=last;
      if(used>=LIMIT)
      {
         if(!FlushRates(buffer,used,total)){valid=false;break;}
         used=0;
      }
   }
   FileClose(fd);
   if(valid && !IsStopped() && used>0) valid=FlushRates(buffer,used,total);
   if(IsStopped() || total<=0) valid=false;
   if(valid)
   {
      MqlRates firstCheck[],lastCheck[];
      int f=CopyRates(SYMBOL,PERIOD_M1,(datetime)first,(datetime)first,firstCheck);
      int l=CopyRates(SYMBOL,PERIOD_M1,(datetime)last,(datetime)last,lastCheck);
      if(f!=1 || l!=1 || firstCheck[0].time!=(datetime)first ||
         lastCheck[0].time!=(datetime)last)
         valid=false;
   }
   string result=(valid?"SUCCESS":"FAILED")+","+
                 IntegerToString(year)+","+IntegerToString(total)+","+
                 IntegerToString(first)+","+IntegerToString(last);
   WriteStatus(result);
   PrintFormat("DUKASCOPY_M1_IMPORT status=%s year=%d bars=%I64d",valid?"SUCCESS":"FAILED",year,total);
   // Close normally so the terminal persists imported custom rates.
   TerminalClose(0);
}
