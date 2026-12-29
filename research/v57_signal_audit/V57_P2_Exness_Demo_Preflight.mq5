// Non-trading Exness DEMO preflight: checks broker trade constraints without OrderSend.
#property strict
#property script_show_inputs
input bool InpRequireDemo=true;
input double InpRiskFraction=0.01;
int gLog=INVALID_HANDLE;
void Field(string k,string v){if(gLog!=INVALID_HANDLE)FileWrite(gLog,k,v);}
double DownStep(double value,double minimum,double step)
{
 if(step<=0||value<minimum)return 0.0;
 double n=MathFloor((value-minimum+1e-10)/step);
 return NormalizeDouble(minimum+n*step,8);
}
void OnStart()
{
 gLog=FileOpen("V57_P2_exness_demo_preflight.csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
 if(gLog==INVALID_HANDLE){Print("Cannot create no-trade preflight evidence ",GetLastError());return;}
 FileWrite(gLog,"parameter","value");
 long mode=AccountInfoInteger(ACCOUNT_TRADE_MODE);
 if(InpRequireDemo && mode!=ACCOUNT_TRADE_MODE_DEMO){
  Field("status","BLOCKED_NOT_DEMO");FileClose(gLog);return;
 }
 if(InpRiskFraction<=0 || InpRiskFraction>0.01){Field("status","INVALID_RISK");FileClose(gLog);return;}
 MqlTick t;if(!SymbolInfoTick(_Symbol,t)||t.ask<=t.bid||t.bid<=0){
  Field("status","INVALID_TICK");FileClose(gLog);return;
 }
 double equity=AccountInfoDouble(ACCOUNT_EQUITY);
 double minimum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN);
 double maximum=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX);
 double step=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP);
 double grid=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
 double point=SymbolInfoDouble(_Symbol,SYMBOL_POINT);
 long stops=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL);
 long freeze=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_FREEZE_LEVEL);
 long orderMode=SymbolInfoInteger(_Symbol,SYMBOL_ORDER_MODE);
 long tradeMode=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_MODE);
 long filling=SymbolInfoInteger(_Symbol,SYMBOL_FILLING_MODE);
 long exe=SymbolInfoInteger(_Symbol,SYMBOL_TRADE_EXEMODE);
 Field("server",AccountInfoString(ACCOUNT_SERVER));
 Field("symbol",_Symbol);Field("account_trade_mode",IntegerToString(mode));
 Field("currency_account",AccountInfoString(ACCOUNT_CURRENCY));
 Field("currency_profit",SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT));
 Field("contract_size",DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE),8));
 Field("volume_min",DoubleToString(minimum,8));
 Field("volume_max",DoubleToString(maximum,8));
 Field("volume_step",DoubleToString(step,8));
 Field("tick_size",DoubleToString(grid,8));
 Field("point",DoubleToString(point,8));
 Field("stops_level",IntegerToString(stops));
 Field("freeze_level",IntegerToString(freeze));
 Field("trade_mode",IntegerToString(tradeMode));
 Field("order_mode",IntegerToString(orderMode));
 Field("filling_mode",IntegerToString(filling));
 Field("execution_mode",IntegerToString(exe));
 if(equity<=0||minimum<=0||maximum<minimum||step<=0||grid<=0||point<=0||
    tradeMode!=SYMBOL_TRADE_MODE_FULL || (orderMode&SYMBOL_ORDER_MARKET)==0){
  Field("status","BROKER_METADATA_NOT_EXECUTABLE");FileClose(gLog);return;
 }
 double delta=MathMax(100.0*grid,((double)stops+5)*point);
 double sl=MathFloor((t.bid-delta)/grid)*grid;
 double tp=MathCeil((t.ask+2*delta)/grid)*grid;
 if(sl<=0){Field("status","INVALID_STOP");FileClose(gLog);return;}
 double lossOne=0,marginOne=0;
 if(!OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,minimum,t.ask,sl,lossOne) || lossOne>=0 ||
    !OrderCalcMargin(ORDER_TYPE_BUY,_Symbol,minimum,t.ask,marginOne) || marginOne<=0){
   Field("status","BROKER_PROFIT_MARGIN_CALC_FAILED");FileClose(gLog);return;
 }
 double lots=DownStep(equity*InpRiskFraction/(-lossOne)*minimum,minimum,step);
 lots=MathMin(lots,maximum);
 if(lots<minimum){Field("status","MINIMUM_LOT_EXCEEDS_RISK");FileClose(gLog);return;}
 MqlTradeRequest request;MqlTradeCheckResult check;ZeroMemory(request);ZeroMemory(check);
 request.action=TRADE_ACTION_DEAL;
 request.symbol=_Symbol;
 request.volume=lots;
 request.type=ORDER_TYPE_BUY;
 request.price=t.ask;
 request.sl=NormalizeDouble(sl,_Digits);request.tp=NormalizeDouble(tp,_Digits);
 request.deviation=30;
 request.type_time=ORDER_TIME_GTC;
 if((filling&SYMBOL_FILLING_FOK)==SYMBOL_FILLING_FOK)request.type_filling=ORDER_FILLING_FOK;
 else if((filling&SYMBOL_FILLING_IOC)==SYMBOL_FILLING_IOC)request.type_filling=ORDER_FILLING_IOC;
 else if(exe!=SYMBOL_TRADE_EXECUTION_MARKET)request.type_filling=ORDER_FILLING_RETURN;
 else{Field("status","NO_ALLOWED_MARKET_FILLING_MODE");FileClose(gLog);return;}
 double checkedRisk=0,checkedMargin=0;
 if(!OrderCalcProfit(request.type,_Symbol,lots,request.price,request.sl,checkedRisk) ||
    !OrderCalcMargin(request.type,_Symbol,lots,request.price,checkedMargin)){
  Field("status","SELECTED_VOLUME_CALC_FAILED");FileClose(gLog);return;
 }
 Field("model_lot",DoubleToString(lots,8));
 Field("model_stop",DoubleToString(request.sl,_Digits));
 Field("model_tp",DoubleToString(request.tp,_Digits));
 Field("model_max_risk_cash",DoubleToString(-checkedRisk,6));
 Field("equity_risk_cap_cash",DoubleToString(equity*InpRiskFraction,6));
 Field("model_margin",DoubleToString(checkedMargin,6));
 if(-checkedRisk>equity*InpRiskFraction+1e-5 || checkedMargin>AccountInfoDouble(ACCOUNT_MARGIN_FREE)){
  Field("status","RISK_OR_MARGIN_BLOCKED");FileClose(gLog);return;
 }
 ResetLastError();bool ok=OrderCheck(request,check);int err=GetLastError();
 Field("ordercheck_return",ok?"true":"false");
 Field("ordercheck_retcode",IntegerToString(check.retcode));
 Field("ordercheck_comment",check.comment);
 Field("ordercheck_error",IntegerToString(err));
 Field("orders_sent","0");
 Field("status",(ok&&check.retcode==TRADE_RETCODE_DONE)?"DEMO_ORDER_CHECK_ACCEPTED_NO_SEND":"DEMO_ORDER_CHECK_NOT_ACCEPTED");
 FileFlush(gLog);FileClose(gLog);
}
