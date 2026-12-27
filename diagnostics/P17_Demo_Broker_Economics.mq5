#property strict
#property script_show_inputs
// P17 read-only HFM DEMO economics probe. No orders and no account identifiers.
// Model historical pricing/commissions separately; these are current demo symbol specs.
string kSymbol="XAUUSD";
void OnStart()
{
 string server=AccountInfoString(ACCOUNT_SERVER);
 if(StringFind(server,"Demo")<0 && StringFind(server,"demo")<0)
 {
   Print("P17_REFUSED_NON_DEMO_ACCOUNT");TerminalClose(0);return;
 }
 int f=FileOpen("p17-demo-broker-economics.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
 if(f==INVALID_HANDLE)
 { Print("P17_BROKER_PROBE_CSV_ERROR=",GetLastError());TerminalClose(0);return; }
 FileWrite(f,"symbol","account_currency","minlot","vol_step","vol_max","tick_size",
   "tick_value_loss","contract_oz","profit_ccy","margin_ccy",
   "bid","ask","spread","stop_level_points","stop_price_distance",
   "loss_buy_minlot","loss_sell_minlot","margin_buy_minlot","margin_sell_minlot",
   "equity","free_margin","risk_budget_1pct","required_equity_buy_1pct",
   "required_equity_sell_1pct","minlot_risk_eligible_without_commission",
   "orders_sent");
 if(!SymbolSelect(kSymbol,true))
 {FileClose(f);Print("P17_BROKER_SYMBOL_SELECT_ERROR");TerminalClose(0);return;}
 MqlTick q;ZeroMemory(q);
 if(!SymbolInfoTick(kSymbol,q) || q.bid<=0 || q.ask<q.bid)
 {FileClose(f);Print("P17_BROKER_MISSING_QUOTE");TerminalClose(0);return;}
 double minlot=SymbolInfoDouble(kSymbol,SYMBOL_VOLUME_MIN);
 double step=SymbolInfoDouble(kSymbol,SYMBOL_VOLUME_STEP);
 double maxlot=SymbolInfoDouble(kSymbol,SYMBOL_VOLUME_MAX);
 double ticksize=SymbolInfoDouble(kSymbol,SYMBOL_TRADE_TICK_SIZE);
 double tickvalue=SymbolInfoDouble(kSymbol,SYMBOL_TRADE_TICK_VALUE_LOSS);
 double contract=SymbolInfoDouble(kSymbol,SYMBOL_TRADE_CONTRACT_SIZE);
 double equity=AccountInfoDouble(ACCOUNT_EQUITY);
 double free=AccountInfoDouble(ACCOUNT_MARGIN_FREE);
 int stops=(int)SymbolInfoInteger(kSymbol,SYMBOL_TRADE_STOPS_LEVEL);
 if(minlot<=0 || step<=0 || maxlot<minlot || ticksize<=0 || contract<=0 || equity<=0)
 {FileClose(f);Print("P17_BROKER_INVALID_VOLUME_OR_EQUITY");TerminalClose(0);return;}
 // Frozen Python hypothesis: $4.00 SL plus $0.05 adverse exit slippage.
 // The additional $0.05 is included in the stop endpoint for conservatism.
 double stop=4.05;
 double lossBuy=0.0,lossSell=0.0,marginBuy=0.0,marginSell=0.0;
 bool ok=
   OrderCalcProfit(ORDER_TYPE_BUY,kSymbol,minlot,q.ask,q.ask-stop,lossBuy) &&
   OrderCalcProfit(ORDER_TYPE_SELL,kSymbol,minlot,q.bid,q.bid+stop,lossSell) &&
   OrderCalcMargin(ORDER_TYPE_BUY,kSymbol,minlot,q.ask,marginBuy) &&
   OrderCalcMargin(ORDER_TYPE_SELL,kSymbol,minlot,q.bid,marginSell);
 if(!ok || lossBuy>=0 || lossSell>=0 || marginBuy<0 || marginSell<0)
 {FileClose(f);Print("P17_ORDER_CALC_PROFIT_MARGIN_FAILED=",GetLastError());TerminalClose(0);return;}
 double risk=equity*.01;
 double buyReq=(-lossBuy)/.01;
 double sellReq=(-lossSell)/.01;
 // Commission and spread changes can only raise actual execution costs.
 // Thus this is a NECESSARY, not sufficient, eligibility check.
 bool eligible=((-lossBuy)<=risk && (-lossSell)<=risk &&
               marginBuy<=free && marginSell<=free);
 FileWrite(f,kSymbol,AccountInfoString(ACCOUNT_CURRENCY),
  DoubleToString(minlot,8),DoubleToString(step,8),DoubleToString(maxlot,8),
  DoubleToString(ticksize,8),DoubleToString(tickvalue,8),
  DoubleToString(contract,5),SymbolInfoString(kSymbol,SYMBOL_CURRENCY_PROFIT),
  SymbolInfoString(kSymbol,SYMBOL_CURRENCY_MARGIN),
  DoubleToString(q.bid,5),DoubleToString(q.ask,5),
  DoubleToString(q.ask-q.bid,5),stops,DoubleToString(stop,5),
  DoubleToString(-lossBuy,2),DoubleToString(-lossSell,2),
  DoubleToString(marginBuy,2),DoubleToString(marginSell,2),
  DoubleToString(equity,2),DoubleToString(free,2),
  DoubleToString(risk,2),DoubleToString(buyReq,2),
  DoubleToString(sellReq,2),(int)eligible,0);
 FileFlush(f);FileClose(f);
 PrintFormat("P17_BROKER_READONLY_DONE;minlot=%.4f;contract_oz=%.2f;buy_loss=%.2f;sell_loss=%.2f;risk_budget=%.2f;eligible_ignoring_commission=%d;orders_sent=0",
  minlot,contract,-lossBuy,-lossSell,risk,(int)eligible);
 TerminalClose(0);
}
