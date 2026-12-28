#property strict
#property version "1.01"
#include <Trade/Trade.mqh>
CTrade trade;
input ulong Magic=26122201;
input double RiskPercent=2.0;
input int FastEMA=20, SlowEMA=50, RSIPeriod=14, ATRPeriod=14;
input double SL_ATR=1.5, RewardRisk=2.0;
input double MaxSpreadPrice=0.30;
input int DeviationPoints=20;
input bool UseBE=true, UseTrailing=true;
input double BE_R=0.75, BE_OffsetPrice=0.03, TrailStartR=1.0, TrailDistanceR=0.75;
input bool UseSession=true;
input int SessionStartHour=8, SessionEndHour=21; // broker server time
input bool UseNews=true, AllowTesterWithoutNews=false;
input int NewsBeforeMinutes=30, NewsAfterMinutes=30;
input double DailyDDPercent=5.0, MaxDDPercent=10.0;
input double EstimatedRoundTurnCommissionPerLot=0.0; // account currency
int f[3],s[3],r=INVALID_HANDLE,a=INVALID_HANDLE;
ENUM_TIMEFRAMES tf[3]={PERIOD_M5,PERIOD_M15,PERIOD_H1};
datetime lastBar=0, newsChecked=0;
bool newsBlocked=true;
string key;
double dayEquity=0,peak=0; int dayId=0; bool dailyLock=false,totalLock=false;
bool tester=false;
// First-blocker counters are diagnostic only; order decisions are unchanged.
enum DIAG_REASON { D_INVALID_QUOTE=0,D_RISK_LOCK,D_SESSION,D_SPREAD,D_POSITION,D_NEWS,D_NO_SIGNAL,D_BAD_PRICES,D_LOT,D_ORDER_FAILED,D_ORDER_ACCEPTED,D_SIGNAL_BUY,D_SIGNAL_SELL,D_NEW_BAR,D_LOT_VOLUME_SPEC,D_LOT_CALC_PROFIT,D_LOT_MIN_RISK,D_LOT_MARGIN,D_COUNT };
long diag[D_COUNT];
// Required equity is calculated at each rejected minimum-lot signal using
// OrderCalcProfit in the tester's account currency (IDR). Aggregates only.
long reqEquityMin=0,reqEquityMax=0,reqEquitySum=0;
long minLotLossMin=0,minLotLossMax=0;
void CountDiag(const int idx){if(tester && idx>=0 && idx<D_COUNT)diag[idx]++;}
void FlushDiag(){
 if(!tester)return;
 Print("XS1_DIAG_V1;bars=",diag[D_NEW_BAR],";invalid_quote=",diag[D_INVALID_QUOTE],
 ";risk_lock=",diag[D_RISK_LOCK],";session=",diag[D_SESSION],
 ";spread=",diag[D_SPREAD],";position=",diag[D_POSITION],
 ";news=",diag[D_NEWS],";no_signal=",diag[D_NO_SIGNAL],
 ";buy_signal=",diag[D_SIGNAL_BUY],";sell_signal=",diag[D_SIGNAL_SELL],
 ";bad_prices=",diag[D_BAD_PRICES],";lot=",diag[D_LOT],
 ";order_failed=",diag[D_ORDER_FAILED],";order_accepted=",diag[D_ORDER_ACCEPTED],
 ";lot_volume_spec=",diag[D_LOT_VOLUME_SPEC],";lot_calc_profit=",diag[D_LOT_CALC_PROFIT],
 ";lot_min_risk=",diag[D_LOT_MIN_RISK],";lot_margin=",diag[D_LOT_MARGIN],
 ";required_equity_min_idr=",reqEquityMin,";required_equity_max_idr=",reqEquityMax,
 ";required_equity_sum_idr=",reqEquitySum,";min_lot_loss_min_idr=",minLotLossMin,
 ";min_lot_loss_max_idr=",minLotLossMax);
}
void Save(string n,double v){if(!tester) GlobalVariableSet(key+n,v);}
double Load(string n,double fallback){if(!tester && GlobalVariableCheck(key+n)) return GlobalVariableGet(key+n); return fallback;}
int DateId(datetime t){MqlDateTime d; TimeToStruct(t,d); return d.year*10000+d.mon*100+d.day;}
int OnInit(){
 if(StringFind(_Symbol,"XAUUSD")<0 || RiskPercent<=0 || RiskPercent>2.0 || SL_ATR<=0 || RewardRisk<=0 || FastEMA<=0 || SlowEMA<=FastEMA || RSIPeriod<2 || ATRPeriod<2 || DailyDDPercent<=0 || DailyDDPercent>5.0 || MaxDDPercent<=0 || MaxDDPercent>10.0 || MaxDDPercent<DailyDDPercent || SessionStartHour<0 || SessionStartHour>23 || SessionEndHour<0 || SessionEndHour>23 || NewsBeforeMinutes<0 || NewsAfterMinutes<0 || MaxSpreadPrice<=0 || BE_R<0 || BE_OffsetPrice<0 || TrailStartR<0 || TrailDistanceR<=0 || EstimatedRoundTurnCommissionPerLot<0 || DeviationPoints<0) return INIT_PARAMETERS_INCORRECT;
 tester=(bool)MQLInfoInteger(MQL_TESTER);
 if(tester)PrintFormat("XS1_SPREAD_SETTING_V1;max_spread=%.2f;model=m1_ohlc;year_session=utc_custom",MaxSpreadPrice);
 if(tester && UseNews && !AllowTesterWithoutNews){Print("Calendar unavailable in tester. Explicitly set AllowTesterWithoutNews=true for technical-only backtest.");return INIT_PARAMETERS_INCORRECT;}
 key="XS1."+IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN))+"."+IntegerToString((long)Magic)+"."+_Symbol+".";
 for(int i=0;i<3;i++){f[i]=iMA(_Symbol,tf[i],FastEMA,0,MODE_EMA,PRICE_CLOSE);s[i]=iMA(_Symbol,tf[i],SlowEMA,0,MODE_EMA,PRICE_CLOSE);if(f[i]==INVALID_HANDLE || s[i]==INVALID_HANDLE)return INIT_FAILED;}
 r=iRSI(_Symbol,PERIOD_M5,RSIPeriod,PRICE_CLOSE);a=iATR(_Symbol,PERIOD_M5,ATRPeriod);if(r==INVALID_HANDLE || a==INVALID_HANDLE)return INIT_FAILED;
 trade.SetExpertMagicNumber(Magic);trade.SetDeviationInPoints(DeviationPoints);trade.SetTypeFillingBySymbol(_Symbol);trade.SetAsyncMode(false);
 double eq=AccountInfoDouble(ACCOUNT_EQUITY);dayId=(int)Load("day",0);dayEquity=Load("dayeq",eq);peak=Load("peak",eq);dailyLock=Load("dailylock",0)>0;totalLock=Load("totallock",0)>0;
 if(tester)PrintFormat("XS1_SPREAD_LOCK_START_V1;max_spread=%.2f;daily=%d;total=%d",MaxSpreadPrice,dailyLock?1:0,totalLock?1:0);
 lastBar=iTime(_Symbol,PERIOD_M5,0);return INIT_SUCCEEDED;
}
void OnDeinit(const int reason){FlushDiag();FlushAnalysis();for(int i=0;i<3;i++){if(f[i]!=INVALID_HANDLE)IndicatorRelease(f[i]);if(s[i]!=INVALID_HANDLE)IndicatorRelease(s[i]);}if(r!=INVALID_HANDLE)IndicatorRelease(r);if(a!=INVALID_HANDLE)IndicatorRelease(a);}
bool Read(int h,int shift,double &v){double b[1];if(CopyBuffer(h,0,shift,1,b)!=1)return false;v=b[0];return MathIsValidNumber(v)&&v!=EMPTY_VALUE;}
bool Accepted(){uint c=trade.ResultRetcode();return c==TRADE_RETCODE_DONE || c==TRADE_RETCODE_DONE_PARTIAL || c==TRADE_RETCODE_PLACED;}
void CheckDD(){double eq=AccountInfoDouble(ACCOUNT_EQUITY);int d=DateId(TimeCurrent());if(d!=dayId){dayId=d;dayEquity=eq;dailyLock=false;Save("dayeq",eq);Save("dailylock",0);Save("day",d);}if(eq>peak){peak=eq;Save("peak",peak);}if(dayEquity>0 && eq<=dayEquity*(1-DailyDDPercent/100)){dailyLock=true;Save("dailylock",1);}if(peak>0 && eq<=peak*(1-MaxDDPercent/100)){totalLock=true;Save("totallock",1);}}
bool SessionOK(){if(!UseSession)return true;MqlDateTime d;TimeToStruct(TimeCurrent(),d);if(d.day_of_week==0||d.day_of_week==6)return false;int h=d.hour;if(SessionStartHour==SessionEndHour)return true;return SessionStartHour<SessionEndHour?(h>=SessionStartHour && h<SessionEndHour):(h>=SessionStartHour || h<SessionEndHour);}
bool NewsOK(){if(!UseNews)return true;if(tester)return AllowTesterWithoutNews;datetime now=TimeTradeServer();if(now<=0)return false;if(newsChecked!=0 && now-newsChecked<15)return !newsBlocked;newsChecked=now;newsBlocked=true;MqlCalendarValue vals[];int n=CalendarValueHistory(vals,now-NewsAfterMinutes*60,now+NewsBeforeMinutes*60+1,NULL,"USD");if(n<0){Print("Calendar error: ",GetLastError());return false;}for(int i=0;i<n;i++){MqlCalendarEvent ev;if(!CalendarEventById(vals[i].event_id,ev))return false;if(ev.importance==CALENDAR_IMPORTANCE_HIGH)return false;}newsBlocked=false;return true;}
double PriceRound(double p,bool up){double tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);if(tick<=0)return 0;return NormalizeDouble((up?MathCeil(p/tick-1e-9):MathFloor(p/tick+1e-9))*tick,_Digits);}
double MinDistance(){return MathMax(SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL),SymbolInfoInteger(_Symbol,SYMBOL_TRADE_FREEZE_LEVEL))*_Point+SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);}
double Lots(ENUM_ORDER_TYPE type,double entry,double sl){
 double loss=0;
 double min=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),max=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
 if(min<=0||step<=0||max<min){CountDiag(D_LOT_VOLUME_SPEC);return 0;}
 if(!OrderCalcProfit(type,_Symbol,min,entry,sl,loss)||loss>=0){CountDiag(D_LOT_CALC_PROFIT);return 0;}
 double perLot=-loss/min+EstimatedRoundTurnCommissionPerLot;
 double raw=AccountInfoDouble(ACCOUNT_EQUITY)*RiskPercent/100/perLot;
 if(raw<min){
  CountDiag(D_LOT_MIN_RISK);
  // Observe only. Does not affect volume or any execution decision.
  if(tester && RiskPercent>0 && AccountInfoString(ACCOUNT_CURRENCY)=="IDR"){
   double minLoss=-loss+EstimatedRoundTurnCommissionPerLot*min;
   double required=MathCeil(minLoss*100.0/RiskPercent);
   if(minLoss>0 && MathIsValidNumber(required) && required>0 && required<1000000000000000.0){
    long need=(long)required,oneLotLoss=(long)MathCeil(minLoss);
    if(reqEquityMin==0 || need<reqEquityMin)reqEquityMin=need;
    if(need>reqEquityMax)reqEquityMax=need;
    reqEquitySum+=need;
    if(minLotLossMin==0 || oneLotLoss<minLotLossMin)minLotLossMin=oneLotLoss;
    if(oneLotLoss>minLotLossMax)minLotLossMax=oneLotLoss;
   }
  }
  return 0;
 }
 double v=NormalizeDouble(MathFloor(MathMin(raw,max)/step+1e-9)*step,8);
 if(v<min){CountDiag(D_LOT_MIN_RISK);return 0;}
 double margin;
 if(!OrderCalcMargin(type,_Symbol,v,entry,margin)||margin>AccountInfoDouble(ACCOUNT_MARGIN_FREE)){CountDiag(D_LOT_MARGIN);return 0;}
 return v;
}
void Manage(const MqlTick &q){for(int i=PositionsTotal()-1;i>=0;i--){ulong t=PositionGetTicket(i);if(t==0||PositionGetString(POSITION_SYMBOL)!=_Symbol||(ulong)PositionGetInteger(POSITION_MAGIC)!=Magic)continue;if(dailyLock||totalLock){if(!trade.PositionClose(t)||!Accepted())Print("DD close failed: ",trade.ResultRetcodeDescription());continue;}double open=PositionGetDouble(POSITION_PRICE_OPEN),sl=PositionGetDouble(POSITION_SL),tp=PositionGetDouble(POSITION_TP);bool buy=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY;double sign=buy?1.0:-1.0; // TP remains unchanged; derive original R from target
 double R=MathAbs(tp-open)/RewardRisk;if(tp<=0||sl<=0||R<=0)continue;double price=buy?q.bid:q.ask,profit=sign*(price-open),target=sl;
 if(UseBE && profit>=BE_R*R){double b=open+sign*BE_OffsetPrice;target=buy?MathMax(target,b):MathMin(target,b);}
 if(UseTrailing && profit>=TrailStartR*R){double b=price-sign*TrailDistanceR*R;target=buy?MathMax(target,b):MathMin(target,b);}
 double dist=MinDistance();target=buy?MathMin(target,q.bid-dist):MathMax(target,q.ask+dist);target=PriceRound(target,!buy);double tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);if(target>0 && sign*(target-sl)>=tick*0.99){if(!trade.PositionModify(t,target,tp)||!Accepted())Print("Modify failed: ",trade.ResultRetcodeDescription());}}
}
int Signal(double &atr){double fast[3],slow[3],rsi;for(int i=0;i<3;i++){if(!Read(f[i],1,fast[i])||!Read(s[i],1,slow[i]))return 0;}if(!Read(r,1,rsi)||!Read(a,1,atr)||atr<=0)return 0;MqlRates b[1];if(CopyRates(_Symbol,PERIOD_M5,1,1,b)!=1)return 0;bool up=true,dn=true;for(int i=0;i<3;i++){up=up && fast[i]>slow[i];dn=dn && fast[i]<slow[i];}if(up && b[0].low<=fast[0] && b[0].close>fast[0] && b[0].close>b[0].open && rsi>=52 && rsi<=70)return 1;if(dn && b[0].high>=fast[0] && b[0].close<fast[0] && b[0].close<b[0].open && rsi>=30 && rsi<=48)return -1;return 0;}

// Analysis-only counters: no strategy decisions, order prices or risk checks changed.
enum ANALYSIS_STAGE {
 A_BAR=0,A_INDICATORS_UNAVAILABLE,A_READY,
 A_BULL_TREND,A_BEAR_TREND,A_BUY_PULLBACK,A_SELL_PULLBACK,
 A_BUY_CANDLE,A_SELL_CANDLE,A_BUY_RSI,A_SELL_RSI,
 A_RAW_BUY,A_RAW_SELL,
 A_RAW_BUY_SESSION,A_RAW_SELL_SESSION,
 A_RAW_BUY_SPREAD,A_RAW_SELL_SPREAD,
 A_RAW_BUY_POSITION,A_RAW_SELL_POSITION,
 A_RAW_BUY_NEWS,A_RAW_SELL_NEWS,
 A_RAW_BUY_RISK,A_RAW_SELL_RISK,
 A_OUT_SL,A_OUT_TP,A_OUT_OTHER,
 A_OUT_PROFIT,A_OUT_LOSS,A_OUT_FLAT,
 A_COUNT
};
long analysis[A_COUNT];
void ACount(int x){if(tester && x>=0 && x<A_COUNT)analysis[x]++;}
// Evaluates closed-bar M5 signals independently of trading gates. Pure read-only.
int AnalyzeRawSignal()
{
 ACount(A_BAR);
 double fast[3],slow[3],rsi,atr;
 for(int i=0;i<3;i++)
  if(!Read(f[i],1,fast[i]) || !Read(s[i],1,slow[i]))
   {ACount(A_INDICATORS_UNAVAILABLE);return 0;}
 if(!Read(r,1,rsi) || !Read(a,1,atr) || atr<=0)
  {ACount(A_INDICATORS_UNAVAILABLE);return 0;}
 MqlRates b[1];
 if(CopyRates(_Symbol,PERIOD_M5,1,1,b)!=1)
  {ACount(A_INDICATORS_UNAVAILABLE);return 0;}
 ACount(A_READY);
 bool up=true,dn=true;
 for(int i=0;i<3;i++){up=up && fast[i]>slow[i];dn=dn && fast[i]<slow[i];}
 if(up) ACount(A_BULL_TREND);
 if(dn) ACount(A_BEAR_TREND);
 bool buyTouch=up && b[0].low<=fast[0] && b[0].close>fast[0];
 bool sellTouch=dn && b[0].high>=fast[0] && b[0].close<fast[0];
 if(buyTouch) ACount(A_BUY_PULLBACK);
 if(sellTouch) ACount(A_SELL_PULLBACK);
 bool bullish=buyTouch && b[0].close>b[0].open;
 bool bearish=sellTouch && b[0].close<b[0].open;
 if(bullish) ACount(A_BUY_CANDLE);
 if(bearish) ACount(A_SELL_CANDLE);
 bool buyRsi=bullish && rsi>=52 && rsi<=70;
 bool sellRsi=bearish && rsi>=30 && rsi<=48;
 if(buyRsi) ACount(A_BUY_RSI);
 if(sellRsi) ACount(A_SELL_RSI);
 int sig=buyRsi?1:(sellRsi?-1:0);
 if(sig>0) ACount(A_RAW_BUY);
 else if(sig<0) ACount(A_RAW_SELL);
 if(sig!=0){
  // Analysis-only observation: quote at first tick of the new M5 candle.
  // This is simulated tester Bid/Ask, not a Dukascopy real tick.
  MqlTick spreadQuote;
  if(SymbolInfoTick(_Symbol,spreadQuote) && spreadQuote.bid>0 && spreadQuote.ask>=spreadQuote.bid)
  {
   double rawSpread=spreadQuote.ask-spreadQuote.bid;
   PrintFormat("XS1_SPREAD_SAMPLE_V2;ts=%s;side=%s;spread=%.15f;ok030=%d;ok040=%d;ok050=%d;ok070=%d",
               TimeToString(iTime(_Symbol,PERIOD_M5,0),TIME_DATE|TIME_MINUTES),
               sig>0?"BUY":"SELL",rawSpread,
               rawSpread<=0.30?1:0,rawSpread<=0.40?1:0,
               rawSpread<=0.50?1:0,rawSpread<=0.70?1:0);
  }
 
  int offset=sig>0?0:1;
  if(SessionOK()) ACount(offset==0?A_RAW_BUY_SESSION:A_RAW_SELL_SESSION);
  MqlTick qt;
  if(SymbolInfoTick(_Symbol,qt) && qt.bid>0 && qt.ask>=qt.bid
      && qt.ask-qt.bid<=MaxSpreadPrice) ACount(offset==0?A_RAW_BUY_SPREAD:A_RAW_SELL_SPREAD);
  if(!PositionSelect(_Symbol)) ACount(offset==0?A_RAW_BUY_POSITION:A_RAW_SELL_POSITION);
  if(NewsOK()) ACount(offset==0?A_RAW_BUY_NEWS:A_RAW_SELL_NEWS);
  if(!dailyLock && !totalLock) ACount(offset==0?A_RAW_BUY_RISK:A_RAW_SELL_RISK);
 }
 return sig;
}
// Raw actual MT5 exit reasons: moved trailing/BE SL still counts as SL execution.
void OnTradeTransaction(const MqlTradeTransaction &trans,
                        const MqlTradeRequest &request,const MqlTradeResult &result)
{
 if(!tester || trans.type!=TRADE_TRANSACTION_DEAL_ADD) return;
 if(!HistoryDealSelect(trans.deal))return;
 if(HistoryDealGetString(trans.deal,DEAL_SYMBOL)!=_Symbol ||
    (ulong)HistoryDealGetInteger(trans.deal,DEAL_MAGIC)!=Magic)return;
 ENUM_DEAL_ENTRY entry=(ENUM_DEAL_ENTRY)HistoryDealGetInteger(trans.deal,DEAL_ENTRY);
 if(entry!=DEAL_ENTRY_OUT && entry!=DEAL_ENTRY_OUT_BY && entry!=DEAL_ENTRY_INOUT)return;
 ENUM_DEAL_REASON reason=(ENUM_DEAL_REASON)HistoryDealGetInteger(trans.deal,DEAL_REASON);
 if(reason==DEAL_REASON_SL) ACount(A_OUT_SL);
 else if(reason==DEAL_REASON_TP) ACount(A_OUT_TP);
 else ACount(A_OUT_OTHER);
 double pnl=HistoryDealGetDouble(trans.deal,DEAL_PROFIT)+
            HistoryDealGetDouble(trans.deal,DEAL_SWAP)+
            HistoryDealGetDouble(trans.deal,DEAL_COMMISSION);
 if(pnl>0.000001)ACount(A_OUT_PROFIT);
 else if(pnl< -0.000001)ACount(A_OUT_LOSS);
 else ACount(A_OUT_FLAT);
}
void FlushAnalysis(){
 if(!tester)return;
 Print("XS1_ANALYSIS_V1;bar=",analysis[A_BAR],
 ";indicators_unavailable=",analysis[A_INDICATORS_UNAVAILABLE],
 ";ready=",analysis[A_READY],
 ";bull_trend=",analysis[A_BULL_TREND],
 ";bear_trend=",analysis[A_BEAR_TREND],
 ";buy_pullback=",analysis[A_BUY_PULLBACK],
 ";sell_pullback=",analysis[A_SELL_PULLBACK],
 ";buy_candle=",analysis[A_BUY_CANDLE],
 ";sell_candle=",analysis[A_SELL_CANDLE],
 ";buy_rsi=",analysis[A_BUY_RSI],
 ";sell_rsi=",analysis[A_SELL_RSI],
 ";raw_buy=",analysis[A_RAW_BUY],
 ";raw_sell=",analysis[A_RAW_SELL],
 ";buy_session_pass=",analysis[A_RAW_BUY_SESSION],
 ";sell_session_pass=",analysis[A_RAW_SELL_SESSION],
 ";buy_spread_pass=",analysis[A_RAW_BUY_SPREAD],
 ";sell_spread_pass=",analysis[A_RAW_SELL_SPREAD],
 ";buy_position_pass=",analysis[A_RAW_BUY_POSITION],
 ";sell_position_pass=",analysis[A_RAW_SELL_POSITION],
 ";buy_news_pass=",analysis[A_RAW_BUY_NEWS],
 ";sell_news_pass=",analysis[A_RAW_SELL_NEWS],
 ";buy_risk_pass=",analysis[A_RAW_BUY_RISK],
 ";sell_risk_pass=",analysis[A_RAW_SELL_RISK]);
 Print("XS1_ANALYSIS_EXITS_V1;exit_sl=",analysis[A_OUT_SL],
 ";exit_tp=",analysis[A_OUT_TP],
 ";exit_other=",analysis[A_OUT_OTHER],
 ";exit_profit=",analysis[A_OUT_PROFIT],
 ";exit_loss=",analysis[A_OUT_LOSS],
 ";exit_flat=",analysis[A_OUT_FLAT]);
}

void OnTick(){
 MqlTick q;
 if(!SymbolInfoTick(_Symbol,q)||q.bid<=0||q.ask<q.bid){CountDiag(D_INVALID_QUOTE);return;}
 CheckDD();Manage(q);
 datetime bar=iTime(_Symbol,PERIOD_M5,0);
 if(bar<=0||bar==lastBar)return;
 lastBar=bar;CountDiag(D_NEW_BAR);
 AnalyzeRawSignal();
 if(dailyLock||totalLock){CountDiag(D_RISK_LOCK);return;}
 if(!SessionOK()){CountDiag(D_SESSION);return;}
 if(q.ask-q.bid>MaxSpreadPrice){CountDiag(D_SPREAD);return;}
 // Preserve exactly one position per symbol, including manual positions.
 if(PositionSelect(_Symbol)){CountDiag(D_POSITION);return;}
 if(!NewsOK()){CountDiag(D_NEWS);return;}
 double atr;int sig=Signal(atr);
 if(sig==0){CountDiag(D_NO_SIGNAL);return;}
 if(sig>0)CountDiag(D_SIGNAL_BUY);else CountDiag(D_SIGNAL_SELL);
 bool buy=sig>0;
 double entry=buy?q.ask:q.bid,dist=MathMax(SL_ATR*atr,MinDistance()+q.ask-q.bid);
 double sl=PriceRound(entry+(buy?-dist:dist),!buy);
 double tp=PriceRound(entry+(buy?1:-1)*MathAbs(entry-sl)*RewardRisk,buy);
 if(sl<=0||tp<=0){CountDiag(D_BAD_PRICES);return;}
 ENUM_ORDER_TYPE type=buy?ORDER_TYPE_BUY:ORDER_TYPE_SELL;
 double lot=Lots(type,entry,sl);
 if(lot<=0){CountDiag(D_LOT);return;}
 bool ok=buy?trade.Buy(lot,_Symbol,entry,sl,tp,"XS1"):trade.Sell(lot,_Symbol,entry,sl,tp,"XS1");
 if(!ok||!Accepted()){CountDiag(D_ORDER_FAILED);Print("Entry failed: ",trade.ResultRetcodeDescription());}
 else CountDiag(D_ORDER_ACCEPTED);
}
