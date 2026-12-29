// Read-only on-tick quote recorder + P0 signal driver. No OrderSend/CTrade.
#property strict
#property version "1.10"
#property tester_indicator "XAUUSD_MTF_V5_7_P0_EventReplay.ex5"
input string InpIndicatorName="XAUUSD_MTF_V5_7_P0_EventReplay";
int gInd=INVALID_HANDLE;
int gTicks=INVALID_HANDLE;
int gMeta=INVALID_HANDLE;
int gRisk=INVALID_HANDLE;
long gLastMsc=0;
datetime gLastM5=0;
int gGaps=0;
void LogProperties()
{
 string filename="V57_P1_meta_"+_Symbol+".csv";
 gMeta=FileOpen(filename,FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
 if(gMeta==INVALID_HANDLE){Print("P1 metadata FileOpen failed ",GetLastError());return;}
 FileWrite(gMeta,"symbol","contract_size","volume_min","volume_max","volume_step","tick_size","tick_value","margin_initial","currency_profit","currency_account","profit_1lot_for_price_1","profit_currency_matches_account");
 double current=SymbolInfoDouble(_Symbol,SYMBOL_BID);
 double probe=0.0;
 bool ok=OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,1.0,current,current+1.0,probe);
 string profitCurrency=SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT);
 string accountCurrency=AccountInfoString(ACCOUNT_CURRENCY);
 FileWrite(gMeta,_Symbol,
   DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE),8),
   DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),8),
   DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MAX),8),
   DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_STEP),8),
   DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE),8),
   DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_VALUE),8),
   DoubleToString(SymbolInfoDouble(_Symbol,SYMBOL_MARGIN_INITIAL),8),
   profitCurrency,accountCurrency,
   ok?DoubleToString(probe,8):"",
   (ok && profitCurrency==accountCurrency?"true":"false"));
 FileFlush(gMeta);
}

void LogDynamicRisk(const MqlTick &t)
{
 if(gRisk==INVALID_HANDLE)return;
 double profitBuy=0,profitSell=0,marginBuy=0,marginSell=0;
 bool pb=OrderCalcProfit(ORDER_TYPE_BUY,_Symbol,1.0,t.ask,t.ask+1.0,profitBuy);
 bool ps=OrderCalcProfit(ORDER_TYPE_SELL,_Symbol,1.0,t.bid,t.bid-1.0,profitSell);
 bool mb=OrderCalcMargin(ORDER_TYPE_BUY,_Symbol,1.0,t.ask,marginBuy);
 bool ms=OrderCalcMargin(ORDER_TYPE_SELL,_Symbol,1.0,t.bid,marginSell);
 FileWrite(gRisk,IntegerToString((long)t.time_msc),
    pb?DoubleToString(profitBuy,8):"",ps?DoubleToString(profitSell,8):"",
    mb?DoubleToString(marginBuy,8):"",ms?DoubleToString(marginSell,8):"");
}

int OnInit()
{
 if(_Period!=PERIOD_M15)return INIT_PARAMETERS_INCORRECT;
 gInd=iCustom(_Symbol,PERIOD_M15,InpIndicatorName);
 if(gInd==INVALID_HANDLE){Print("iCustom failed ",GetLastError());return INIT_FAILED;}
 gTicks=FileOpen("V57_P1_ticks_"+_Symbol+".csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
 if(gTicks==INVALID_HANDLE){Print("P1 tick recorder failed ",GetLastError());return INIT_FAILED;}
 FileWrite(gTicks,"time_msc","bid","ask");
 gRisk=FileOpen("V57_P1_risk_"+_Symbol+".csv",FILE_WRITE|FILE_CSV|FILE_ANSI|FILE_COMMON,',');
 if(gRisk==INVALID_HANDLE)return INIT_FAILED;
 FileWrite(gRisk,"time_msc","profit_buy_1lot_per_1","profit_sell_1lot_per_1","margin_buy_1lot","margin_sell_1lot");
 LogProperties();
 if(gMeta==INVALID_HANDLE)return INIT_FAILED;
 return INIT_SUCCEEDED;
}
void OnTick()
{
 MqlTick t;
 if(!SymbolInfoTick(_Symbol,t))return;
 if(t.time_msc<gLastMsc){Print("P1 non-monotonic tick sequence ",t.time_msc);return;}
 gLastMsc=(long)t.time_msc;
 FileWrite(gTicks,IntegerToString((long)t.time_msc),
   DoubleToString(t.bid,_Digits),DoubleToString(t.ask,_Digits));
 datetime closed=iTime(_Symbol,PERIOD_M5,1);
 if(gLastM5!=0 && closed>gLastM5+300){gGaps++; Print("P1_GAP_M5 elapsed seconds=",closed-gLastM5);}
 if(closed>0 && closed!=gLastM5){gLastM5=closed;LogDynamicRisk(t);}
 if(gInd!=INVALID_HANDLE)
 {
  double values[1];ResetLastError();
  if(CopyBuffer(gInd,0,0,1,values)!=1 && GetLastError()!=0)
   Print("P1 CopyBuffer error ",GetLastError());
 }
}
void OnDeinit(const int reason)
{
 Print("P1_M5_GAPS=",gGaps);
 if(gInd!=INVALID_HANDLE)IndicatorRelease(gInd);
 if(gTicks!=INVALID_HANDLE){FileFlush(gTicks);FileClose(gTicks);}
 if(gMeta!=INVALID_HANDLE)FileClose(gMeta);
 if(gRisk!=INVALID_HANDLE){FileFlush(gRisk);FileClose(gRisk);}
}
