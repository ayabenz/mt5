#property strict
#property version "2.00"
#property tester_indicator "XAUUSD_MTF_V5_7_P0_EventReplay.ex5"
int gInd=INVALID_HANDLE,gFile=INVALID_HANDLE,gTicks=INVALID_HANDLE,gMeta=INVALID_HANDLE,gRisk=INVALID_HANDLE;
int gCaptured=0,gBackfilled=0,gErrors=0;
datetime gLastM5=0;
struct Handles {int f,s,r,a,v;};
Handles h[6];
ENUM_TIMEFRAMES frames[6]={PERIOD_M5,PERIOD_M15,PERIOD_M30,PERIOD_H1,PERIOD_H4,PERIOD_D1};
string names[6]={"m5","m15","m30","h1","h4","d1"};
string Num(double x){return DoubleToString(x,8);}
void Col(string &line,string v){line+=","+v;}
bool IndicatorAt(int handle,int buffer,int shift,double &v){
 double a[1];if(handle==INVALID_HANDLE||CopyBuffer(handle,buffer,shift,1,a)!=1)return false;
 v=a[0];return MathIsValidNumber(v)&&v!=EMPTY_VALUE;
}
int ClosedShift(ENUM_TIMEFRAMES tf,datetime instant){
 int sh=iBarShift(_Symbol,tf,instant,false);
 if(sh<0)return -1;
 for(int i=0;i<10;i++){
  datetime opened=iTime(_Symbol,tf,sh);
  if(opened<=0)return -1;
  if(opened+PeriodSeconds(tf)<=instant)return sh;
  sh++;
 }
 return -1;
}
bool WriteFrame(int i,datetime decision,string &line){
 ENUM_TIMEFRAMES tf=frames[i];int sh=ClosedShift(tf,decision);
 if(sh<1)return false;
 MqlRates rates[1];if(CopyRates(_Symbol,tf,sh,1,rates)!=1)return false;
 if(rates[0].time+PeriodSeconds(tf)>decision)return false;
 double fast,slow,rsi,adx,pdi,mdi,atr;
 if(!IndicatorAt(h[i].f,0,sh,fast)||!IndicatorAt(h[i].s,0,sh,slow)||
    !IndicatorAt(h[i].r,0,sh,rsi)||!IndicatorAt(h[i].a,0,sh,adx)||
    !IndicatorAt(h[i].a,1,sh,pdi)||!IndicatorAt(h[i].a,2,sh,mdi)||
    !IndicatorAt(h[i].v,0,sh,atr))return false;
 Col(line,IntegerToString((long)rates[0].time));Col(line,IntegerToString(sh));
 Col(line,Num(rates[0].close));Col(line,Num(fast));Col(line,Num(slow));
 Col(line,Num(rsi));Col(line,Num(adx));Col(line,Num(pdi));
 Col(line,Num(mdi));Col(line,Num(atr));return true;
}
bool WriteSR(int i,datetime instant,string &line){
 int sh=ClosedShift(frames[i],instant);
 if(sh<1)return false;
 // 40 closed older bars, excluding most recently closed bar, as original GetSR().
 double lows[],highs[];
 if(CopyLow(_Symbol,frames[i],sh+1,40,lows)!=40||CopyHigh(_Symbol,frames[i],sh+1,40,highs)!=40)return false;
 double support=lows[0],resistance=highs[0];
 for(int j=1;j<40;j++){support=MathMin(support,lows[j]);resistance=MathMax(resistance,highs[j]);}
 Col(line,Num(support));Col(line,Num(resistance));return true;
}
void Snapshot(datetime opened,long observed,bool backfilled){
 datetime decision=opened+300;int sh=iBarShift(_Symbol,PERIOD_M5,opened,true);
 if(sh<1){gErrors++;return;}
 MqlRates now[1],prior[1];
 if(CopyRates(_Symbol,PERIOD_M5,sh,1,now)!=1||CopyRates(_Symbol,PERIOD_M5,sh+1,1,prior)!=1){gErrors++;return;}
 double prevRsi;
 if(!IndicatorAt(h[0].r,0,sh+1,prevRsi)){gErrors++;return;}
 string line=IntegerToString((long)decision);
 Col(line,IntegerToString(observed));Col(line,backfilled?"1":"0");
 Col(line,IntegerToString((long)opened));
 Col(line,Num(now[0].open));Col(line,Num(now[0].high));Col(line,Num(now[0].low));Col(line,Num(now[0].close));
 Col(line,Num(prior[0].open));Col(line,Num(prior[0].close));Col(line,Num(prevRsi));
 for(int i=0;i<6;i++)if(!WriteFrame(i,decision,line)){gErrors++;return;}
 for(int i=2;i<6;i++)if(!WriteSR(i,decision,line)){gErrors++;return;}
 FileWriteString(gFile,line+"\r\n");gCaptured++;if(backfilled)gBackfilled++;
}
void Capture(const MqlTick &tick){
 datetime latest=iTime(_Symbol,PERIOD_M5,1);
 if(latest<=0||latest==gLastM5)return;
 if(gLastM5==0){Snapshot(latest,(long)tick.time_msc,false);gLastM5=latest;return;}
 int prev=iBarShift(_Symbol,PERIOD_M5,gLastM5,true);
 if(prev<1){gErrors++;gLastM5=latest;return;}
 for(int sh=prev-1;sh>=1;sh--){
  datetime t=iTime(_Symbol,PERIOD_M5,sh);
  if(t>gLastM5)Snapshot(t,(long)tick.time_msc,sh>1);
 }
 gLastM5=latest;
}
void SampleRisk(const MqlTick &t){
 double pb=0,ps=0,mb=0,ms=0;
 bool bp=OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,1.0,t.ask,t.ask+1.0,pb);
 bool sp=OrderCalcProfit(ORDER_TYPE_SELL,_Symbol,1.0,t.bid,t.bid-1.0,ps);
 bool bm=OrderCalcMargin(ORDER_TYPE_BUY,_Symbol,1.0,t.ask,mb);
 bool sm=OrderCalcMargin(ORDER_TYPE_SELL,_Symbol,1.0,t.bid,ms);
 FileWrite(gRisk,IntegerToString((long)t.time_msc),
  bp?Num(pb):"",sp?Num(ps):"",bm?Num(mb):"",sm?Num(ms):"");
}
int OnInit(){
 if(_Period!=PERIOD_M15)return INIT_PARAMETERS_INCORRECT;
 for(int i=0;i<6;i++){
  ENUM_TIMEFRAMES tf=frames[i];
  h[i].f=iMA(_Symbol,tf,20,0,MODE_EMA,PRICE_CLOSE);
  h[i].s=iMA(_Symbol,tf,50,0,MODE_EMA,PRICE_CLOSE);
  h[i].r=iRSI(_Symbol,tf,14,PRICE_CLOSE);
  h[i].a=iADX(_Symbol,tf,14);h[i].v=iATR(_Symbol,tf,14);
  if(h[i].f==INVALID_HANDLE||h[i].s==INVALID_HANDLE||h[i].r==INVALID_HANDLE||
     h[i].a==INVALID_HANDLE||h[i].v==INVALID_HANDLE)return INIT_FAILED;
 }
 gInd=iCustom(_Symbol,PERIOD_M15,"XAUUSD_MTF_V5_7_P0_EventReplay");
 if(gInd==INVALID_HANDLE)return INIT_FAILED;
 gFile=FileOpen("V57_P2_asof_"+_Symbol+".csv",FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON);
 gTicks=FileOpen("V57_P2_ticks_"+_Symbol+".csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
 gMeta=FileOpen("V57_P2_meta_"+_Symbol+".csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
 gRisk=FileOpen("V57_P2_risk_"+_Symbol+".csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
 if(gFile==INVALID_HANDLE||gTicks==INVALID_HANDLE||gMeta==INVALID_HANDLE||gRisk==INVALID_HANDLE)return INIT_FAILED;
 string head="bar_close_s,observed_tick_msc,backfilled,m5_open_s,m5_o,m5_h,m5_l,m5_c,m5_prev_o,m5_prev_c,rsi5_prev";
 string fields[10]={"closed_open","shift","close","ema_fast","ema_slow","rsi","adx","pdi","mdi","atr"};
 for(int i=0;i<6;i++)for(int j=0;j<10;j++)head+=","+names[i]+"_"+fields[j];
 for(int i=2;i<6;i++)head+=","+names[i]+"_support,"+names[i]+"_resistance";
 FileWriteString(gFile,head+"\r\n");
 FileWrite(gTicks,"time_msc","bid","ask");
 FileWrite(gRisk,"time_msc","profit_buy_1lot_per_1","profit_sell_1lot_per_1","margin_buy_1lot","margin_sell_1lot");
 FileWrite(gMeta,"symbol","contract_size","volume_min","volume_max","volume_step","tick_size","tick_value","margin_initial","currency_profit","currency_account","profit_1lot_for_price_1","profit_currency_matches_account","stops_level","freeze_level","point","trade_mode","filling_mode","order_mode");
 double px=SymbolInfoDouble(_Symbol,SYMBOL_BID),p=0;bool ok=OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,1,px,px+1,p);
 string cp=SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT),ca=AccountInfoString(ACCOUNT_CURRENCY);
 FileWrite(gMeta,_Symbol,Num(SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE)),
   Num(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN)),Num(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX)),
   Num(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP)),Num(SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE)),
   Num(SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE)),Num(SymbolInfoDouble(_Symbol,SYMBOL_MARGIN_INITIAL)),
   cp,ca,ok?Num(p):"",ok&&cp==ca?"true":"false",
   IntegerToString((long)SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL)),
   IntegerToString((long)SymbolInfoInteger(_Symbol,SYMBOL_TRADE_FREEZE_LEVEL)),
 Num(SymbolInfoDouble(_Symbol,SYMBOL_POINT)),
 IntegerToString((long)SymbolInfoInteger(_Symbol,SYMBOL_TRADE_MODE)),
 IntegerToString((long)SymbolInfoInteger(_Symbol,SYMBOL_FILLING_MODE)),
 IntegerToString((long)SymbolInfoInteger(_Symbol,SYMBOL_ORDER_MODE)));
 return INIT_SUCCEEDED;
}
void OnTick(){
 MqlTick tick;if(!SymbolInfoTick(_Symbol,tick))return;
 // Keep raw terminal bid/ask numeric precision: _Digits silently rounded away the stop-level crossing in June 2025.
 FileWrite(gTicks,IntegerToString((long)tick.time_msc),DoubleToString(tick.bid,8),DoubleToString(tick.ask,8));
 double buf[1];ResetLastError();
 if(CopyBuffer(gInd,0,0,1,buf)!=1&&GetLastError()!=0)Print("P2 P0 oracle calculation error ",GetLastError());
 datetime old=gLastM5;Capture(tick);
 if(gLastM5!=old)SampleRisk(tick);
}
void OnDeinit(const int reason){
 Print("P2_ASOF_CAPTURE rows=",gCaptured," backfilled=",gBackfilled," errors=",gErrors);
 if(gFile!=INVALID_HANDLE){FileFlush(gFile);FileClose(gFile);}
 if(gTicks!=INVALID_HANDLE)FileClose(gTicks);
 if(gMeta!=INVALID_HANDLE)FileClose(gMeta);
 if(gRisk!=INVALID_HANDLE)FileClose(gRisk);
 if(gInd!=INVALID_HANDLE)IndicatorRelease(gInd);
 for(int i=0;i<6;i++){
  if(h[i].f!=INVALID_HANDLE)IndicatorRelease(h[i].f);
  if(h[i].s!=INVALID_HANDLE)IndicatorRelease(h[i].s);
  if(h[i].r!=INVALID_HANDLE)IndicatorRelease(h[i].r);
  if(h[i].a!=INVALID_HANDLE)IndicatorRelease(h[i].a);
  if(h[i].v!=INVALID_HANDLE)IndicatorRelease(h[i].v);
 }
}
