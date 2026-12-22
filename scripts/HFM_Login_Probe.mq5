#property strict
#property script_show_inputs
// Read-only login probe. No OrderSend, no positions and no trading actions.
void OnStart()
{
   const string name = "hfm-login-probe.status";
   bool connected = false, selected = false, quote = false;
   long login = 0;
   string server = "";
   long quoteTime = 0;
   for(int i=0; i<45; ++i)
   {
      connected = (bool)TerminalInfoInteger(TERMINAL_CONNECTED);
      login = AccountInfoInteger(ACCOUNT_LOGIN);
      server = AccountInfoString(ACCOUNT_SERVER);
      selected = SymbolSelect("XAUUSD", true);
      MqlTick tick;
      ZeroMemory(tick);
      quote = selected && SymbolInfoTick("XAUUSD", tick) && tick.bid>0 && tick.ask>0 && tick.time>0;
      if(quote) quoteTime=(long)tick.time;
      if(connected && login>0 && server=="HFMarketsGlobal-Demo 4" && quote) break;
      Sleep(2000);
   }
   int f=FileOpen(name, FILE_WRITE|FILE_TXT|FILE_ANSI|FILE_COMMON);
   if(f==INVALID_HANDLE) { Print("Login probe failed to write local status; code=", GetLastError()); return; }
   FileWriteString(f, "connected="+(connected?"true":"false")+"\n");
   FileWriteString(f, "login="+IntegerToString(login)+"\n");
   FileWriteString(f, "server="+server+"\n");
   FileWriteString(f, "symbol_selected="+(selected?"true":"false")+"\n");
   FileWriteString(f, "quote_available="+(quote?"true":"false")+"\n");
   FileWriteString(f, "quote_time="+IntegerToString(quoteTime)+"\n");
   FileClose(f);
   // Never print account ID, prices, or credentials in public action logs.
   Print("Login probe completed. Results are available only in ephemeral local status.");
}
