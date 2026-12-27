#property strict
#property script_show_inputs
// P17: read-only HFM demo symbol economics. NO orders, NO account balance disclosure.
// Market is closed on weekends: a synthetic reference is allowed for
// OrderCalcProfit slope diagnostics but NEVER treated as a live broker quote.
string kSymbol="XAUUSD";
void Status(const string label)
{
 int h=FileOpen("p17-demo-status.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
 if(h!=INVALID_HANDLE){FileWriteString(h,label);FileClose(h);}
 Print(label);
}
void OnStart()
{
 string server=AccountInfoString(ACCOUNT_SERVER);
 if(StringFind(server,"Demo")<0 && StringFind(server,"demo")<0)
 {Status("P17_REFUSED_NON_DEMO_ACCOUNT");TerminalClose(0);return;}
 Status("P17_START");
 int f=FileOpen("p17-demo-broker-economics.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
 if(f==INVALID_HANDLE)
 {Status("P17_BROKER_PROBE_CSV_ERROR");TerminalClose(0);return;}
 FileWrite(f,"symbol","account_currency","demo_account_connected","minlot","vol_step","vol_max",
   "tick_size","tick_value_loss","contract_oz","profit_ccy","margin_ccy",
   "bid","ask","spread","quote_reference_kind","stop_level_points",
   "stop_price_distance","loss_buy_minlot","loss_sell_minlot",
   "margin_buy_minlot","margin_sell_minlot",
   "required_equity_buy_1pct","required_equity_sell_1pct",
   "margin_buy_calc_ok","margin_sell_calc_ok","margin_buy_error","margin_sell_error",
   "profit_buy_calc_ok","profit_sell_calc_ok","profit_buy_error","profit_sell_error",
   "losses_verified_positive","orders_sent");
 if(!SymbolSelect(kSymbol,true))
 {FileClose(f);Status("P17_BROKER_SYMBOL_SELECT_ERROR");TerminalClose(0);return;}
 MqlTick quote;ZeroMemory(quote);
 bool observed=SymbolInfoTick(kSymbol,quote) && quote.bid>0 && quote.ask>=quote.bid;
 bool fresh=observed && quote.time>0 && TimeCurrent()-quote.time<600;
 // Fixed diagnostic reference for weekends / stale or absent market quotes.
 // It is NOT an executable weekend price or measured spread.
 double bid=fresh?quote.bid:2000.0;
 double ask=fresh?quote.ask:2000.30;
 string quoteKind=fresh?"fresh_demo_quote":"synthetic_weekend_reference";
 double minlot=SymbolInfoDouble(kSymbol,SYMBOL_VOLUME_MIN);
 double step=SymbolInfoDouble(kSymbol,SYMBOL_VOLUME_STEP);
 double maxlot=SymbolInfoDouble(kSymbol,SYMBOL_VOLUME_MAX);
 double ticksize=SymbolInfoDouble(kSymbol,SYMBOL_TRADE_TICK_SIZE);
 double tickvalue=SymbolInfoDouble(kSymbol,SYMBOL_TRADE_TICK_VALUE_LOSS);
 double contract=SymbolInfoDouble(kSymbol,SYMBOL_TRADE_CONTRACT_SIZE);
 int stops=(int)SymbolInfoInteger(kSymbol,SYMBOL_TRADE_STOPS_LEVEL);
 if(minlot<=0 || step<=0 || maxlot<minlot || ticksize<=0 || contract<=0)
 {FileClose(f);Status("P17_BROKER_INVALID_VOLUME_SPEC");TerminalClose(0);return;}
 double stop=4.05; // fixed $4 stop + adverse $0.05 exit slippage
 double lossBuy=0.0,lossSell=0.0,marginBuy=0.0,marginSell=0.0;
 ResetLastError();
 bool b=OrderCalcProfit(ORDER_TYPE_BUY,kSymbol,minlot,ask,ask-stop,lossBuy);
 int bErr=GetLastError();
 ResetLastError();
 bool s=OrderCalcProfit(ORDER_TYPE_SELL,kSymbol,minlot,bid,bid+stop,lossSell);
 int sErr=GetLastError();
 ResetLastError();
 bool m1=OrderCalcMargin(ORDER_TYPE_BUY,kSymbol,minlot,ask,marginBuy);
 int m1Err=GetLastError();
 ResetLastError();
 bool m2=OrderCalcMargin(ORDER_TYPE_SELL,kSymbol,minlot,bid,marginSell);
 int m2Err=GetLastError();
 bool verified=b && s && lossBuy<0 && lossSell<0;
 // A closed-market currency conversion can return zero despite a successful
 // OrderCalcProfit call. Preserve raw evidence but NEVER promote it as valid.
 bool connected=(bool)TerminalInfoInteger(TERMINAL_CONNECTED) &&
   AccountInfoInteger(ACCOUNT_LOGIN)>0 && StringLen(AccountInfoString(ACCOUNT_CURRENCY))>0;
 double buyReq=verified?(-lossBuy)/0.01:0.0;
 double sellReq=verified?(-lossSell)/0.01:0.0;
 FileWrite(f,kSymbol,AccountInfoString(ACCOUNT_CURRENCY),(int)connected,
  DoubleToString(minlot,8),DoubleToString(step,8),DoubleToString(maxlot,8),
  DoubleToString(ticksize,8),DoubleToString(tickvalue,8),
  DoubleToString(contract,5),SymbolInfoString(kSymbol,SYMBOL_CURRENCY_PROFIT),
  SymbolInfoString(kSymbol,SYMBOL_CURRENCY_MARGIN),
  DoubleToString(bid,5),DoubleToString(ask,5),DoubleToString(ask-bid,5),quoteKind,
  stops,DoubleToString(stop,5),DoubleToString(-lossBuy,2),DoubleToString(-lossSell,2),
  DoubleToString(marginBuy,2),DoubleToString(marginSell,2),
  DoubleToString(buyReq,2),DoubleToString(sellReq,2),
  (int)m1,(int)m2,m1Err,m2Err,
  (int)b,(int)s,bErr,sErr,(int)verified,0);
 FileFlush(f);FileClose(f);
 if(!connected || !verified || !m1 || !m2)
    Status(StringFormat("P17_BROKER_PARTIAL_ONLY;profit_verified=%d;loss_buy=%.4f;loss_sell=%.4f;margin_buy_ok=%d;margin_sell_ok=%d;buyerr=%d;sellerr=%d;merr=%d;merr2=%d",
       (int)verified,lossBuy,lossSell,(int)m1,(int)m2,bErr,sErr,m1Err,m2Err));
 else Status("P17_BROKER_READONLY_SUCCESS");
 PrintFormat("P17_DEMO_BROKER_OBSERVED;reference=%s;minlot=%.4f;contract=%.2f;buy_loss=%.2f;sell_loss=%.2f;orders_sent=0",
   quoteKind,minlot,contract,-lossBuy,-lossSell);
 TerminalClose(0);
}
