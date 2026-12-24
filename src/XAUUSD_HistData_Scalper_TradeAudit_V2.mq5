// Trade audit V2: MAE/MFE and full position deal ledger (research only).
#property strict
#property version "1.03"
#include <Trade/Trade.mqh>
CTrade trade;
input ulong Magic=26122203;
input double RiskPercent=1.0;
input int FastEMA=20, SlowEMA=50, RSIPeriod=14, ATRPeriod=14;
input double SL_ATR=1.5, RewardRisk=2.0;
input double MaxSpreadPrice=0.50;
input int DeviationPoints=20;
input bool UseBE=true, UseTrailing=true;
input double BE_R=0.75, BE_OffsetPrice=0.03, TrailStartR=1.0, TrailDistanceR=0.75;
input bool UseSession=true;
input int SessionStartHour=8, SessionEndHour=21; // broker server time
input bool UseNews=true, AllowTesterWithoutNews=false;
input int NewsBeforeMinutes=30, NewsAfterMinutes=30;
input double DailyDDPercent=3.0, MaxDDPercent=10.0;
input double EstimatedRoundTurnCommissionPerLot=0.0; // account currency
input double FixedUSDIDRRate=18000.0; // research-only fixed assumed conversion USD -> IDR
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
 if(_Symbol!="XAUUSD_HISTDATA" || RiskPercent<=0 || RiskPercent>1.0 || SL_ATR<=0 || RewardRisk<=0 || FastEMA<=0 || SlowEMA<=FastEMA || RSIPeriod<2 || ATRPeriod<2 || DailyDDPercent<=0 || DailyDDPercent>3.0 || MaxDDPercent<=0 || MaxDDPercent>10.0 || MaxDDPercent<DailyDDPercent || SessionStartHour<0 || SessionStartHour>23 || SessionEndHour<0 || SessionEndHour>23 || NewsBeforeMinutes<0 || NewsAfterMinutes<0 || MaxSpreadPrice<=0 || BE_R<0 || BE_OffsetPrice<0 || TrailStartR<0 || TrailDistanceR<=0 || EstimatedRoundTurnCommissionPerLot<0 || FixedUSDIDRRate!=18000.0 || DeviationPoints<0) return INIT_PARAMETERS_INCORRECT;
 tester=(bool)MQLInfoInteger(MQL_TESTER);
 if(tester && UseNews && !AllowTesterWithoutNews){Print("Calendar unavailable in tester. Explicitly set AllowTesterWithoutNews=true for technical-only backtest.");return INIT_PARAMETERS_INCORRECT;}
 key="XS1."+IntegerToString(AccountInfoInteger(ACCOUNT_LOGIN))+"."+IntegerToString((long)Magic)+"."+_Symbol+".";
 for(int i=0;i<3;i++){f[i]=iMA(_Symbol,tf[i],FastEMA,0,MODE_EMA,PRICE_CLOSE);s[i]=iMA(_Symbol,tf[i],SlowEMA,0,MODE_EMA,PRICE_CLOSE);if(f[i]==INVALID_HANDLE || s[i]==INVALID_HANDLE)return INIT_FAILED;}
 r=iRSI(_Symbol,PERIOD_M5,RSIPeriod,PRICE_CLOSE);a=iATR(_Symbol,PERIOD_M5,ATRPeriod);if(r==INVALID_HANDLE || a==INVALID_HANDLE)return INIT_FAILED;
 trade.SetExpertMagicNumber(Magic);trade.SetDeviationInPoints(DeviationPoints);trade.SetTypeFillingBySymbol(_Symbol);trade.SetAsyncMode(false);
 double eq=AccountInfoDouble(ACCOUNT_EQUITY);dayId=(int)Load("day",0);dayEquity=Load("dayeq",eq);peak=Load("peak",eq);dailyLock=Load("dailylock",0)>0;totalLock=Load("totallock",0)>0;
 lastBar=iTime(_Symbol,PERIOD_M5,0);return INIT_SUCCEEDED;
}
void OnDeinit(const int reason){FlushDiag();for(int i=0;i<3;i++){if(f[i]!=INVALID_HANDLE)IndicatorRelease(f[i]);if(s[i]!=INVALID_HANDLE)IndicatorRelease(s[i]);}if(r!=INVALID_HANDLE)IndicatorRelease(r);if(a!=INVALID_HANDLE)IndicatorRelease(a);}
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
 // Account equity and OrderCalcProfit are in IDR. XAUUSD price/contract P&L is USD.
 // Fixed rate is an independent research risk bound, NOT a second conversion
 // of OrderCalcProfit. Keep the larger estimated loss for conservative sizing.
 double contract=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE);
 double tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
 double adverse=(type==ORDER_TYPE_BUY ? entry-sl : sl-entry);
 if(AccountInfoString(ACCOUNT_CURRENCY)!="IDR" ||
    SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT)!="USD" ||
    contract<=0 || tick<=0 || adverse<=0 || !MathIsValidNumber(adverse)){
   CountDiag(D_LOT_VOLUME_SPEC);return 0;
 }
 if(!OrderCalcProfit(type,_Symbol,min,entry,sl,loss)||loss>=0 ||
    !MathIsValidNumber(loss)){
   CountDiag(D_LOT_CALC_PROFIT);return 0;
 }
 double fixedLoss=adverse*contract*min*FixedUSDIDRRate;
 if(!MathIsValidNumber(fixedLoss)||fixedLoss<=0){
   CountDiag(D_LOT_CALC_PROFIT);return 0;
 }
 double riskLoss=MathMax(-loss,fixedLoss);
 double perLot=riskLoss/min+EstimatedRoundTurnCommissionPerLot;
 double raw=AccountInfoDouble(ACCOUNT_EQUITY)*RiskPercent/100/perLot;
 if(raw<min){
  CountDiag(D_LOT_MIN_RISK);
  // Observe only. Does not affect volume or any execution decision.
  if(tester && RiskPercent>0 && AccountInfoString(ACCOUNT_CURRENCY)=="IDR"){
   double minLoss=riskLoss+EstimatedRoundTurnCommissionPerLot*min;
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
 double boundedLoss=0;
 if(!OrderCalcProfit(type,_Symbol,v,entry,sl,boundedLoss)||boundedLoss>=0 || !MathIsValidNumber(boundedLoss)){
   CountDiag(D_LOT_CALC_PROFIT);return 0;
 }
 double finalLoss=MathMax(-boundedLoss,adverse*contract*v*FixedUSDIDRRate)
                  +EstimatedRoundTurnCommissionPerLot*v;
 if(!MathIsValidNumber(finalLoss)||
    finalLoss>AccountInfoDouble(ACCOUNT_EQUITY)*RiskPercent/100.0+0.000001){
   CountDiag(D_LOT_MIN_RISK);return 0;
 }
 return v;
}
void Manage(const MqlTick &q){for(int i=PositionsTotal()-1;i>=0;i--){ulong t=PositionGetTicket(i);if(t==0||PositionGetString(POSITION_SYMBOL)!=_Symbol||(ulong)PositionGetInteger(POSITION_MAGIC)!=Magic)continue;if(dailyLock||totalLock){if(!trade.PositionClose(t)||!Accepted())Print("DD close failed: ",trade.ResultRetcodeDescription());continue;}double open=PositionGetDouble(POSITION_PRICE_OPEN),sl=PositionGetDouble(POSITION_SL),tp=PositionGetDouble(POSITION_TP);bool buy=PositionGetInteger(POSITION_TYPE)==POSITION_TYPE_BUY;double sign=buy?1.0:-1.0; // TP remains unchanged; derive original R from target
 double R=MathAbs(tp-open)/RewardRisk;if(tp<=0||sl<=0||R<=0)continue;double price=buy?q.bid:q.ask,profit=sign*(price-open),target=sl;
 if(UseBE && profit>=BE_R*R){double b=open+sign*BE_OffsetPrice;target=buy?MathMax(target,b):MathMin(target,b);}
 if(UseTrailing && profit>=TrailStartR*R){double b=price-sign*TrailDistanceR*R;target=buy?MathMax(target,b):MathMin(target,b);}
 double dist=MinDistance();target=buy?MathMin(target,q.bid-dist):MathMax(target,q.ask+dist);target=PriceRound(target,!buy);double tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);if(target>0 && sign*(target-sl)>=tick*0.99){if(!trade.PositionModify(t,target,tp)||!Accepted())Print("Modify failed: ",trade.ResultRetcodeDescription());else if(tester && traceActive){if(UseBE && profit>=BE_R*R)traceBEChanges++;if(UseTrailing && profit>=TrailStartR*R)traceTrailChanges++;}}}
}
int Signal(double &atr){double fast[3],slow[3],rsi;for(int i=0;i<3;i++){if(!Read(f[i],1,fast[i])||!Read(s[i],1,slow[i]))return 0;}if(!Read(r,1,rsi)||!Read(a,1,atr)||atr<=0)return 0;MqlRates b[1];if(CopyRates(_Symbol,PERIOD_M5,1,1,b)!=1)return 0;bool up=true,dn=true;for(int i=0;i<3;i++){up=up && fast[i]>slow[i];dn=dn && fast[i]<slow[i];}if(up && b[0].low<=fast[0] && b[0].close>fast[0] && b[0].close>b[0].open && rsi>=52 && rsi<=70)return 1;if(dn && b[0].high>=fast[0] && b[0].close<fast[0] && b[0].close<b[0].open && rsi>=30 && rsi<=48)return -1;return 0;}
// Diagnostic-only state: no effect on entry sizing, orders or protection thresholds.
int traceTradeNo=0,traceDir=0,traceBEChanges=0,traceTrailChanges=0;
double traceMFE=0,traceMAE=0,traceEntryPrice=0;
bool traceActive=false;
double traceRSI=0,traceATR=0,traceSpread=0,traceH1Gap=0,traceM15Gap=0,tracePullback=0;
double traceRiskPrice=0,traceVolume=0,traceCandleRange=0;
datetime traceEntryTime=0;
void TrackExcursion(const double price)
{
 if(!tester || !traceActive || traceRiskPrice<=0)return;
 double pnlMove=traceDir*(price-traceEntryPrice);
 if(!MathIsValidNumber(pnlMove))return;
 traceMFE=MathMax(traceMFE,pnlMove);
 traceMAE=MathMax(traceMAE,-pnlMove);
}

void OnTradeTransaction(const MqlTradeTransaction &trans,
                        const MqlTradeRequest &request,
                        const MqlTradeResult &result)
{
 if(!tester || !traceActive || trans.type!=TRADE_TRANSACTION_DEAL_ADD)return;
 if(!HistoryDealSelect(trans.deal))return;
 if(HistoryDealGetString(trans.deal,DEAL_SYMBOL)!=_Symbol)return;
 if((ulong)HistoryDealGetInteger(trans.deal,DEAL_MAGIC)!=Magic)return;
 long entry=(long)HistoryDealGetInteger(trans.deal,DEAL_ENTRY);
 if(entry!=DEAL_ENTRY_OUT && entry!=DEAL_ENTRY_OUT_BY && entry!=DEAL_ENTRY_INOUT)return;
 datetime closed=(datetime)HistoryDealGetInteger(trans.deal,DEAL_TIME);
 double profit=HistoryDealGetDouble(trans.deal,DEAL_PROFIT);
 double commission=HistoryDealGetDouble(trans.deal,DEAL_COMMISSION);
 double swap=HistoryDealGetDouble(trans.deal,DEAL_SWAP);
 double exitPrice=HistoryDealGetDouble(trans.deal,DEAL_PRICE);
 int reason=(int)HistoryDealGetInteger(trans.deal,DEAL_REASON);
 // Capture exit price explicitly because a broker stop can execute before
 // the EA receives a normal OnTick() callback for the terminal tick.
 TrackExcursion(exitPrice);
 double allProfit=0,allCommission=0,allSwap=0,allFee=0;
 int dealCount=0;
 long positionId=HistoryDealGetInteger(trans.deal,DEAL_POSITION_ID);
 bool ledgerOK=(positionId>0 && HistorySelectByPosition((ulong)positionId));
 if(ledgerOK){
   int n=HistoryDealsTotal();
   for(int k=0;k<n;k++){
      ulong ticket=HistoryDealGetTicket(k);
      if(ticket==0)continue;
      if(HistoryDealGetString(ticket,DEAL_SYMBOL)!=_Symbol)continue;
      allProfit+=HistoryDealGetDouble(ticket,DEAL_PROFIT);
      allCommission+=HistoryDealGetDouble(ticket,DEAL_COMMISSION);
      allSwap+=HistoryDealGetDouble(ticket,DEAL_SWAP);
      allFee+=HistoryDealGetDouble(ticket,DEAL_FEE);
      dealCount++;
   }
 }
 double allNet=allProfit+allCommission+allSwap+allFee;
 // Only sanitized numerical data. Never log login, ticket, server or source journal.
 MqlDateTime entryClock;TimeToStruct(traceEntryTime,entryClock);
 PrintFormat("XS1_TRADE_TRACE_V2;id=%d;dir=%d;hour=%d;rsi=%.4f;atr=%.4f;spread=%.4f;h1gap=%.4f;m15gap=%.4f;pullback=%.4f;candle=%.4f;sl_distance=%.4f;lot=%.5f;hold_sec=%d;be_mod=%d;trail_mod=%d;reason=%d;profit=%.2f;commission=%.2f;swap=%.2f;exit_price=%.4f;mae_r=%.5f;mfe_r=%.5f;ledger_ok=%d;deal_count=%d;ledger_profit=%.2f;ledger_commission=%.2f;ledger_swap=%.2f;ledger_fee=%.2f;ledger_net=%.2f",
   traceTradeNo,traceDir,entryClock.hour,traceRSI,traceATR,traceSpread,
   traceH1Gap,traceM15Gap,tracePullback,traceCandleRange,traceRiskPrice,
   traceVolume,(int)(closed-traceEntryTime),traceBEChanges,traceTrailChanges,
   reason,profit,commission,swap,exitPrice,
   traceMAE/traceRiskPrice,traceMFE/traceRiskPrice,(int)ledgerOK,dealCount,
   allProfit,allCommission,allSwap,allFee,allNet);
 traceActive=false;
}
void OnTick(){
 MqlTick q;
 if(!SymbolInfoTick(_Symbol,q)||q.bid<=0||q.ask<q.bid){CountDiag(D_INVALID_QUOTE);return;}
 if(traceActive)TrackExcursion(traceDir>0?q.bid:q.ask);
 CheckDD();Manage(q);
 datetime bar=iTime(_Symbol,PERIOD_M5,0);
 if(bar<=0||bar==lastBar)return;
 lastBar=bar;CountDiag(D_NEW_BAR);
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
 else {
  CountDiag(D_ORDER_ACCEPTED);
  if(tester){
   traceTradeNo++;traceDir=buy?1:-1;traceBEChanges=0;traceTrailChanges=0;
   traceMFE=0;traceMAE=0;traceEntryPrice=entry;
   if(PositionSelect(_Symbol) && (ulong)PositionGetInteger(POSITION_MAGIC)==Magic)
     traceEntryPrice=PositionGetDouble(POSITION_PRICE_OPEN);
   traceEntryTime=TimeCurrent();traceATR=atr;traceSpread=q.ask-q.bid;
   traceRiskPrice=MathAbs(entry-sl);traceVolume=lot;
   double currentRSI=0,m15Fast=0,m15Slow=0,h1Fast=0,h1Slow=0,m5Fast=0;
   Read(r,1,currentRSI);Read(f[1],1,m15Fast);Read(s[1],1,m15Slow);
   Read(f[2],1,h1Fast);Read(s[2],1,h1Slow);Read(f[0],1,m5Fast);
   traceRSI=currentRSI;traceM15Gap=(m15Fast-m15Slow)/atr;traceH1Gap=(h1Fast-h1Slow)/atr;
   MqlRates barData[1];
   if(CopyRates(_Symbol,PERIOD_M5,1,1,barData)==1){
     tracePullback=(barData[0].close-m5Fast)/atr;
     traceCandleRange=(barData[0].high-barData[0].low)/atr;
   }else{tracePullback=0;traceCandleRange=0;}
   traceActive=true;
  }
 }
}
