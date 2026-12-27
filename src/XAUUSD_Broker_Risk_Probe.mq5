// P17: account/symbol-specific, read-only MT5 broker economics probe.
// Absolutely no OrderSend / CTrade / positions modified. Tester or DEMO only.
#property strict
#property version "1.00"
input string ProbeSymbol="XAUUSD";
input double StopDistancePrice=4.05;
input double RiskPercent=1.0;
input double AssumedRoundTurnCommissionPerLot=0.0; // account currency, verify separately
int OnInit()
{
   if(RiskPercent<=0 || RiskPercent>1.0 || StopDistancePrice<=0 ||
      AssumedRoundTurnCommissionPerLot<0)
      return INIT_PARAMETERS_INCORRECT;
   string server=AccountInfoString(ACCOUNT_SERVER);
   bool tester=(bool)MQLInfoInteger(MQL_TESTER);
   // Fail closed if launched outside the Strategy Tester on non-demo.
   if(!tester && StringFind(server,"Demo")<0 && StringFind(server,"demo")<0)
   {
      Print("BROKER_PROBE_REFUSED_NON_DEMO");
      return INIT_FAILED;
   }
   if(!SymbolSelect(ProbeSymbol,true))
   {
      Print("BROKER_PROBE_SYMBOL_UNAVAILABLE");
      return INIT_FAILED;
   }
   double minlot=SymbolInfoDouble(ProbeSymbol,SYMBOL_VOLUME_MIN);
   double maxlot=SymbolInfoDouble(ProbeSymbol,SYMBOL_VOLUME_MAX);
   double step=SymbolInfoDouble(ProbeSymbol,SYMBOL_VOLUME_STEP);
   double tick=SymbolInfoDouble(ProbeSymbol,SYMBOL_TRADE_TICK_SIZE);
   double tickval=SymbolInfoDouble(ProbeSymbol,SYMBOL_TRADE_TICK_VALUE_LOSS);
   double contract=SymbolInfoDouble(ProbeSymbol,SYMBOL_TRADE_CONTRACT_SIZE);
   double ask=SymbolInfoDouble(ProbeSymbol,SYMBOL_ASK);
   double bid=SymbolInfoDouble(ProbeSymbol,SYMBOL_BID);
   int stops=(int)SymbolInfoInteger(ProbeSymbol,SYMBOL_TRADE_STOPS_LEVEL);
   int digits=(int)SymbolInfoInteger(ProbeSymbol,SYMBOL_DIGITS);
   if(minlot<=0 || maxlot<minlot || step<=0 || tick<=0 || contract<=0 ||
      ask<=0 || bid<=0 || ask<bid || RiskPercent<=0)
   {
      Print("BROKER_PROBE_INVALID_SPEC_OR_QUOTE");
      return INIT_FAILED;
   }
   double slBuy=ask-StopDistancePrice;
   double slSell=bid+StopDistancePrice;
   double lossBuy=0.0, lossSell=0.0,marginBuy=0.0,marginSell=0.0;
   ResetLastError();
   if(!OrderCalcProfit(ORDER_TYPE_BUY,ProbeSymbol,minlot,ask,slBuy,lossBuy))
   {
      Print("BROKER_PROBE_BUY_CALCPROFIT_FAILED err=",GetLastError());
      return INIT_FAILED;
   }
   ResetLastError();
   if(!OrderCalcProfit(ORDER_TYPE_SELL,ProbeSymbol,minlot,bid,slSell,lossSell))
   {
      Print("BROKER_PROBE_SELL_CALCPROFIT_FAILED err=",GetLastError());
      return INIT_FAILED;
   }
   if(!OrderCalcMargin(ORDER_TYPE_BUY,ProbeSymbol,minlot,ask,marginBuy) ||
      !OrderCalcMargin(ORDER_TYPE_SELL,ProbeSymbol,minlot,bid,marginSell))
   {
      Print("BROKER_PROBE_MARGIN_FAILED err=",GetLastError());
      return INIT_FAILED;
   }
   double equity=AccountInfoDouble(ACCOUNT_EQUITY);
   double budget=equity*RiskPercent/100.0;
   double worst=MathMax(-lossBuy,-lossSell)+AssumedRoundTurnCommissionPerLot*minlot;
   bool allowed=(budget>=worst && marginBuy<=AccountInfoDouble(ACCOUNT_MARGIN_FREE) &&
                 marginSell<=AccountInfoDouble(ACCOUNT_MARGIN_FREE));
   // No credentials, account numbers, or order operations logged.
   PrintFormat("P17_BROKER_PROBE_RESEARCH_ONLY;symbol=%s;currency=%s;digits=%d;minlot=%.8f;step=%.8f;maxlot=%.8f;ticksize=%.8f;tickvalue_loss=%.8f;contract=%.5f;stop_points=%d;spread_price=%.5f;buy_minlot_loss=%.2f;sell_minlot_loss=%.2f;margin_buy=%.2f;margin_sell=%.2f;risk_budget=%.2f;minlot_budget_eligible=%d;commission_is_assumed=%d;orders_sent=0",
      ProbeSymbol,AccountInfoString(ACCOUNT_CURRENCY),digits,minlot,step,maxlot,
      tick,tickval,contract,stops,ask-bid,-lossBuy,-lossSell,marginBuy,marginSell,
      budget,(int)allowed,1);
   return INIT_SUCCEEDED;
}
void OnTick(){} // Deliberately no operation or trading.
