// Research-only MT5 Strategy Tester driver. Never opens trades.
#property strict
#property version "1.00"
#property tester_indicator "XAUUSD_MTF_V5_7_P0_EventReplay.ex5"
input string InpIndicatorName="XAUUSD_MTF_V5_7_P0_EventReplay";
int gInd=INVALID_HANDLE;
int OnInit()
{
 if(_Period!=PERIOD_M15){Print("Research driver requires M15");return INIT_PARAMETERS_INCORRECT;}
 gInd=iCustom(_Symbol,PERIOD_M15,InpIndicatorName);
 if(gInd==INVALID_HANDLE){Print("iCustom failed: ",GetLastError());return INIT_FAILED;}
 return INIT_SUCCEEDED;
}
void OnTick()
{
 if(gInd==INVALID_HANDLE)return;
 double values[1];
 ResetLastError();
 if(CopyBuffer(gInd,0,0,1,values)!=1 && GetLastError()!=0)
   Print("Indicator CopyBuffer failed: ",GetLastError());
}
void OnDeinit(const int reason){if(gInd!=INVALID_HANDLE)IndicatorRelease(gInd);}
