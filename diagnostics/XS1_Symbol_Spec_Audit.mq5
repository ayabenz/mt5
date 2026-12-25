#property strict
#property script_show_inputs
// XAUUSD Strategy 1: read-only broker vs HistData symbol specification audit.
// No trade/order-sending methods, no custom tick mutations, no account identifiers.
string kSymbolBroker="XAUUSD",kSymbolResearch="XAUUSD_HISTDATA";
string F(double n){return DoubleToString(n,8);}
bool WriteSymbol(int handle,const string symbol,const string label)
{
 bool custom=false;
 bool found=SymbolExist(symbol,custom);
 if(!found && label=="research")
 {
   ResetLastError();
   bool created=CustomSymbolCreate(symbol,"Historical\\HistData",kSymbolBroker);
   PrintFormat("XS1_SPEC_REGISTER created=%d error=%d",(int)created,GetLastError());
   found=SymbolExist(symbol,custom);
 }
 bool selected=found&&SymbolSelect(symbol,true);
 if(!selected){PrintFormat("XS1_SPEC_ERROR symbol=%s exists=%d selected=%d error=%d",label,(int)found,(int)selected,GetLastError());return false;}
 MqlTick tick;ZeroMemory(tick);
 bool hasQuote=SymbolInfoTick(symbol,tick) && tick.ask>0 && tick.bid>0 && tick.ask>=tick.bid;
 double tickSize=SymbolInfoDouble(symbol,SYMBOL_TRADE_TICK_SIZE);
 double tickValue=SymbolInfoDouble(symbol,SYMBOL_TRADE_TICK_VALUE);
 double tickProfit=SymbolInfoDouble(symbol,SYMBOL_TRADE_TICK_VALUE_PROFIT);
 double tickLoss=SymbolInfoDouble(symbol,SYMBOL_TRADE_TICK_VALUE_LOSS);
 double contract=SymbolInfoDouble(symbol,SYMBOL_TRADE_CONTRACT_SIZE);
 double minLot=SymbolInfoDouble(symbol,SYMBOL_VOLUME_MIN);
 double maxLot=SymbolInfoDouble(symbol,SYMBOL_VOLUME_MAX);
 double lotStep=SymbolInfoDouble(symbol,SYMBOL_VOLUME_STEP);
 double point=SymbolInfoDouble(symbol,SYMBOL_POINT);
 int digits=(int)SymbolInfoInteger(symbol,SYMBOL_DIGITS);
 long calcMode=SymbolInfoInteger(symbol,SYMBOL_TRADE_CALC_MODE);
 long tradeMode=SymbolInfoInteger(symbol,SYMBOL_TRADE_MODE);
 long stops=SymbolInfoInteger(symbol,SYMBOL_TRADE_STOPS_LEVEL);
 long freeze=SymbolInfoInteger(symbol,SYMBOL_TRADE_FREEZE_LEVEL);
 string profitCCY=SymbolInfoString(symbol,SYMBOL_CURRENCY_PROFIT);
 string marginCCY=SymbolInfoString(symbol,SYMBOL_CURRENCY_MARGIN);
 string baseCCY=SymbolInfoString(symbol,SYMBOL_CURRENCY_BASE);
 double spread=hasQuote?tick.ask-tick.bid:-1.0;
 double volume=(minLot>0&&minLot<=0.01)?0.01:minLot;
 double refPrice=hasQuote?tick.ask:0.0;
 double priceMove=1.50;
 double profitBuy=0,profitSell=0,marginBuy=0;
 bool buyCalc=false,sellCalc=false,marginCalc=false;
 int buyError=0,sellError=0,marginError=0;
 if(hasQuote&&volume>0)
 {
   ResetLastError();
   buyCalc=OrderCalcProfit(ORDER_TYPE_BUY,symbol,volume,refPrice,refPrice-priceMove,profitBuy);
   buyError=GetLastError();
   ResetLastError();
   sellCalc=OrderCalcProfit(ORDER_TYPE_SELL,symbol,volume,tick.bid,tick.bid+priceMove,profitSell);
   sellError=GetLastError();
   ResetLastError();
   marginCalc=OrderCalcMargin(ORDER_TYPE_BUY,symbol,volume,refPrice,marginBuy);
   marginError=GetLastError();
 }
 FileWrite(handle,label,(int)found,(int)custom,(int)selected,(int)hasQuote,
   F(point),digits,F(tickSize),F(tickValue),F(tickProfit),F(tickLoss),F(contract),
   F(minLot),F(maxLot),F(lotStep),calcMode,tradeMode,stops,freeze,
   baseCCY,profitCCY,marginCCY,F(spread),F(volume),F(priceMove),
   (int)buyCalc,F(profitBuy),buyError,(int)sellCalc,F(profitSell),sellError,
   (int)marginCalc,F(marginBuy),marginError);
 FileFlush(handle);
 PrintFormat("XS1_SPEC_RESULT source=%s custom=%d quote=%d min_lot=%.4f tick_size=%.6f contract=%.2f ordercalc_buy=%d ordercalc_margin=%d",
   label,(int)custom,(int)hasQuote,minLot,tickSize,contract,(int)buyCalc,(int)marginCalc);
 return true;
}
void OnStart()
{
 int f=FileOpen("xs1-symbol-spec-audit.csv",FILE_WRITE|FILE_CSV|FILE_ANSI,',');
 if(f==INVALID_HANDLE){PrintFormat("XS1_SPEC_FATAL output_unavailable=%d",GetLastError());TerminalClose(0);return;}
 FileWrite(f,"source","exists","custom","selected","has_quote","point","digits","tick_size",
   "tick_value","tick_value_profit","tick_value_loss","contract_size",
   "volume_min","volume_max","volume_step","calc_mode","trade_mode",
   "stops_level_points","freeze_level_points","base_ccy","profit_ccy","margin_ccy",
   "current_spread_price","test_volume","test_adverse_price_move",
   "ordercalc_buy_ok","ordercalc_buy_pnl","ordercalc_buy_error",
   "ordercalc_sell_ok","ordercalc_sell_pnl","ordercalc_sell_error",
   "ordercalc_margin_ok","ordercalc_margin","ordercalc_margin_error");
 bool broker=WriteSymbol(f,kSymbolBroker,"broker");
 bool research=WriteSymbol(f,kSymbolResearch,"research");
 FileClose(f);
 PrintFormat("XS1_SPEC_COMPLETE broker=%d research=%d",(int)broker,(int)research);
 TerminalClose(0);
}
