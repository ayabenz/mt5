// Research-only state-resume driver: iCustom with explicit default V5.7 inputs.
// No trade operations.
#property strict
#property version "1.00"
#property tester_indicator "XAUUSD_MTF_V5_7_P1_Persistent.ex5"
int gInd=INVALID_HANDLE;
int OnInit()
{
 if(_Period!=PERIOD_M15)return INIT_PARAMETERS_INCORRECT;
 gInd=iCustom(_Symbol,PERIOD_M15,"XAUUSD_MTF_V5_7_P1_Persistent",
   20,50,14,14,14,20.0,0.25,1.50,1.00,1.80,40,0.50,0.80,0.20,
   0,false,true,false,false,true,15.0,true,true,"alert.wav",
   true,true,"p1-restart-isolated",48);
 if(gInd==INVALID_HANDLE){Print("P1 restart driver indicator init failed: ",GetLastError());return INIT_FAILED;}
 return INIT_SUCCEEDED;
}
void OnTick()
{
 double data[1];if(gInd==INVALID_HANDLE)return;
 ResetLastError();
 if(CopyBuffer(gInd,0,0,1,data)!=1 && GetLastError()!=0)
  Print("P1 restart driver CopyBuffer error: ",GetLastError());
}
void OnDeinit(const int reason){if(gInd!=INVALID_HANDLE)IndicatorRelease(gInd);}
