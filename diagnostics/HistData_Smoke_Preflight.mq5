#property strict
#property script_show_inputs
// Isolated CI preflight: derives missing M1 bars from restored real Bid ticks without changing stored tick history.
// Assemble observed M1 OHLC only; minutes without Bid ticks are left absent.
int ImportObservedM1(const string symbol, datetime day, const double point)
{
  MqlTick daily[];
  ulong first=(ulong)day*1000;
  int count=CopyTicksRange(symbol,daily,COPY_TICKS_ALL,first,first+86400000-1);
  if(count<0)
  {
    PrintFormat("HIST_M1_BUILD_ERROR day=%s copy_ticks_err=%d",TimeToString(day,TIME_DATE),GetLastError());
    return -1;
  }
  if(count==0) return 0;
  MqlRates rates[];
  int size=0;
  for(int i=0;i<count;i++)
  {
    double price=daily[i].bid;
    if(price<=0.0) continue;
    datetime minute=(datetime)(((long)daily[i].time/60)*60);
    int spread=0;
    if(daily[i].ask>=price && point>0)
      spread=(int)MathRound((daily[i].ask-price)/point);
    if(size==0 || rates[size-1].time!=minute)
    {
      MqlRates rate;
      ZeroMemory(rate);
      rate.time=minute;
      rate.open=price;
      rate.high=price;
      rate.low=price;
      rate.close=price;
      rate.tick_volume=1;
      rate.spread=spread;
      rate.real_volume=0;
      if(ArrayResize(rates,size+1)!=size+1) return -1;
      rates[size]=rate;
      size++;
    }
    else
    {
      if(price>rates[size-1].high) rates[size-1].high=price;
      if(price<rates[size-1].low) rates[size-1].low=price;
      rates[size-1].close=price;
      rates[size-1].tick_volume++;
      rates[size-1].spread=spread;
    }
  }
  if(size==0) return 0;
  ResetLastError();
  int updated=CustomRatesUpdate(symbol,rates);
  if(updated<0)
  {
    PrintFormat("HIST_M1_BUILD_ERROR day=%s custom_rates_err=%d",TimeToString(day,TIME_DATE),GetLastError());
    return -1;
  }
  PrintFormat("HIST_M1_BUILT day=%s source_ticks=%d observed_bars=%d updated=%d",TimeToString(day,TIME_DATE),count,size,updated);
  return updated;
}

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
  int derivedM1=0;
  if(selected && (barsM1<=0 || barsM5<=0))
  {
    double point=SymbolInfoDouble(symbol,SYMBOL_POINT);
    if(point<=0.0) point=0.01;
    for(datetime day=D'2025.03.03 00:00'; day<=D'2025.03.09 00:00'; day+=86400)
    {
      int updated=ImportObservedM1(symbol,day,point);
      if(updated<0) { Print("HIST_M1_BUILD_FAILED"); break; }
      derivedM1+=updated;
    }
    barsM1=CopyRates(symbol,PERIOD_M1,D'2025.03.05 00:00',D'2025.03.05 23:59',m1);
    barsM5=CopyRates(symbol,PERIOD_M5,D'2025.03.05 00:00',D'2025.03.05 23:59',m5);
    PrintFormat("HIST_SMOKE_RATES_AFTER_BUILD m1=%d m5=%d derived_m1=%d",barsM1,barsM5,derivedM1);
  }
  string path="histdata-smoke-preflight.csv";
  int f=FileOpen(path,FILE_WRITE|FILE_CSV|FILE_ANSI,',');
  if(f==INVALID_HANDLE){Print("HIST_SMOKE_PREFLIGHT file open failed",GetLastError());return;}
  FileWrite(f,"symbol","found","custom","selected","tick_count","first_msc","last_msc","error","spread_points","trade_mode","registration_error","origin_selected","created","bars_m1","bars_m5","derived_m1");
  string first=n>0?StringFormat("%I64u",ticks[0].time_msc):"";
  string last=n>0?StringFormat("%I64u",ticks[n-1].time_msc):"";
  FileWrite(f,symbol,(int)found,(int)isCustom,(int)selected,n,first,last,err,
       (long)SymbolInfoInteger(symbol,SYMBOL_SPREAD),(long)SymbolInfoInteger(symbol,SYMBOL_TRADE_MODE),registrationError,originSelected,created,barsM1,barsM5,derivedM1);
  FileClose(f);
  PrintFormat("HIST_SMOKE_PREFLIGHT: custom=%d selected=%d ticks=%d err=%d",(int)isCustom,(int)selected,n,err);
  // Graceful shutdown persists custom-symbol registration and its metadata.
  // File is already closed. This is an isolated non-trading CI session.
  TerminalClose(0);
  return;
}
