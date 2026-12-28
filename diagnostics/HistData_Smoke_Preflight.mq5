#property strict
#property script_show_inputs
// Read-only preflight for restored HistData custom symbol.
void OnStart()
{
  string symbol="XAUUSD_HISTDATA";
  bool isCustom=false;
  bool found=SymbolExist(symbol,isCustom);
  int registrationError=0;
  int originSelected=0;
  int created=0;
  if(!found)
  {
    // A restored portable Custom history folder does not necessarily register
    // its instrument in a freshly installed terminal's symbol database.
    for(int attempt=0;attempt<12 && !originSelected;attempt++)
    {
      originSelected=(int)SymbolSelect("XAUUSD",true);
      if(!originSelected)Sleep(3000);
    }
    ResetLastError();
    if(originSelected)
      created=(int)CustomSymbolCreate(symbol,"Historical\\HistData","XAUUSD");
    else
      created=(int)CustomSymbolCreate(symbol,"Historical\\HistData",NULL);
    registrationError=GetLastError();
    found=SymbolExist(symbol,isCustom);
    PrintFormat("HIST_SMOKE_REGISTER base_selected=%d created=%d err=%d now_found=%d custom=%d",originSelected,created,registrationError,(int)found,(int)isCustom);
  }
  bool selected=found && isCustom && SymbolSelect(symbol,true);
  MqlTick ticks[];
  ResetLastError();
  int n=selected?CopyTicksRange(symbol,ticks,COPY_TICKS_ALL,
                    (ulong)D'2025.03.05 00:00'*1000,
                    (ulong)D'2025.03.06 00:00'*1000-1):0;
  int err=GetLastError();
  MqlRates m1[];
  MqlRates m5[];
  int barsM1=selected?CopyRates(symbol,PERIOD_M1,D'2025.03.05 00:00',D'2025.03.05 23:59',m1):0;
  int barsM5=selected?CopyRates(symbol,PERIOD_M5,D'2025.03.05 00:00',D'2025.03.05 23:59',m5):0;
  PrintFormat("HIST_SMOKE_RATES m1=%d m5=%d",barsM1,barsM5);
  string path="histdata-smoke-preflight.csv";
  int f=FileOpen(path,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
  if(f==INVALID_HANDLE){Print("HIST_SMOKE_PREFLIGHT file open failed",GetLastError());return;}
  FileWrite(f,"symbol","found","custom","selected","tick_count","first_msc","last_msc","error","spread_points","trade_mode","registration_error","origin_selected","created","bars_m1","bars_m5");
  string first=n>0?StringFormat("%I64u",ticks[0].time_msc):"";
  string last=n>0?StringFormat("%I64u",ticks[n-1].time_msc):"";
  FileWrite(f,symbol,(int)found,(int)isCustom,(int)selected,n,first,last,err,
       (long)SymbolInfoInteger(symbol,SYMBOL_SPREAD),(long)SymbolInfoInteger(symbol,SYMBOL_TRADE_MODE),registrationError,originSelected,created,barsM1,barsM5);
  FileClose(f);
  PrintFormat("HIST_SMOKE_PREFLIGHT: custom=%d selected=%d ticks=%d err=%d",(int)isCustom,(int)selected,n,err);
  // Graceful shutdown persists custom-symbol registration and its metadata.
  // File is already closed. This is an isolated non-trading CI session.
  TerminalClose(0);
  return;
}
