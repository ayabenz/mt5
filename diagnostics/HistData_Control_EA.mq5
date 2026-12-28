#property strict
// Read-only control EA: no order submissions. Used to distinguish MT5
// tick-history/agent problems from opaque third-party EX5 compatibility.
int OnInit()
{
   return INIT_SUCCEEDED;
}
void OnTick()
{
   // Intentionally no trading logic.
}
