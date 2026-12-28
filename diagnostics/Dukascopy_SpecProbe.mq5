#property strict
#property script_show_inputs
void OnStart()
{
 const string s="XAUUSD_DUKASCOPY_M1";
 int f=FileOpen("duka-spec-probe.txt",FILE_WRITE|FILE_TXT|FILE_ANSI);
 if(f==INVALID_HANDLE) return;
 bool exists=false;
 bool custom=false;
 exists=SymbolExist(s,custom);
 long start=0,expiry=0,trade=0,mode=0;
 if(exists){
    start=SymbolInfoInteger(s,SYMBOL_START_TIME);
    expiry=SymbolInfoInteger(s,SYMBOL_EXPIRATION_TIME);
    trade=SymbolInfoInteger(s,SYMBOL_TRADE_MODE);
    mode=SymbolInfoInteger(s,SYMBOL_TRADE_CALC_MODE);
 }
 FileWriteString(f,IntegerToString((long)custom)+","+IntegerToString(start)+","+IntegerToString(expiry)+","+IntegerToString(trade)+","+IntegerToString(mode));
 FileClose(f);
 TerminalClose(0);
}
