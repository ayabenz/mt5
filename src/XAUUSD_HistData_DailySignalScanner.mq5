// Research scanner: M1/M5 signal coverage; absolutely no order submissions.
#property strict
#property version "1.00"
input bool TechnicalOnlyNewsExemption=false;
input double MaxSpreadPrice=0.50;
input double FixedUSDIDRRate=18000.0;
int fast[5],slow[5],rsi[2],atr=INVALID_HANDLE;
ENUM_TIMEFRAMES frames[5]={PERIOD_M1,PERIOD_M5,PERIOD_M15,PERIOD_H1,PERIOD_H4};
datetime seenM1=0,seenM5=0;
struct Observation {int date;long bars1,bars5,raw1,raw5,quality1,quality5,risk1,risk5;};
Observation obs[400];int nDays=0;
bool Read(int h,int shift,double &v){double b[1];if(h==INVALID_HANDLE||CopyBuffer(h,0,shift,1,b)!=1)return false;v=b[0];return MathIsValidNumber(v)&&v!=EMPTY_VALUE;}
int Day(datetime t){MqlDateTime d;TimeToStruct(t,d);return d.year*10000+d.mon*100+d.day;}
int Index(datetime t){
 int date=Day(t);if(nDays>0&&obs[nDays-1].date==date)return nDays-1;
 if(nDays>=400)return -1;
 ZeroMemory(obs[nDays]);obs[nDays].date=date;return nDays++;
}
bool Session(datetime t){MqlDateTime d;TimeToStruct(t,d);return d.day_of_week!=0&&d.day_of_week!=6&&d.hour>=8&&d.hour<21;}
int Setup(int index,double &vol){
 double f[5],s[5],v;
 for(int i=0;i<5;i++)if(!Read(fast[i],1,f[i])||!Read(slow[i],1,s[i]))return 0;
 if(!Read(rsi[index],1,v)||!Read(atr,1,vol)||vol<=0)return 0;
 MqlRates b[1];
 if(CopyRates(_Symbol,frames[index],1,1,b)!=1)return 0;
 // H4 is observed but is not imposed as a mandatory filter.
 bool buy=f[index]>s[index]&&f[2]>s[2]&&f[3]>s[3];
 bool sell=f[index]<s[index]&&f[2]<s[2]&&f[3]<s[3];
 if(buy&&b[0].low<=f[index]&&b[0].close>f[index]&&b[0].close>b[0].open&&v>=52&&v<=70)return 1;
 if(sell&&b[0].high>=f[index]&&b[0].close<f[index]&&b[0].close<b[0].open&&v>=30&&v<=48)return -1;
 return 0;
}
bool RiskOK(int dir,double vol,const MqlTick &q){
 if(AccountInfoString(ACCOUNT_CURRENCY)!="IDR"||SymbolInfoString(_Symbol,SYMBOL_CURRENCY_PROFIT)!="USD")return false;
 double lot=SymbolInfoDouble(_Symbol,SYMBOL_VOLUME_MIN),contract=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_CONTRACT_SIZE),tick=SymbolInfoDouble(_Symbol,SYMBOL_TRADE_TICK_SIZE);
 double entry=dir>0?q.ask:q.bid;
 double stops=(double)MathMax(SymbolInfoInteger(_Symbol,SYMBOL_TRADE_STOPS_LEVEL),SymbolInfoInteger(_Symbol,SYMBOL_TRADE_FREEZE_LEVEL))*_Point;
 double dist=MathMax(1.5*vol,stops+tick+q.ask-q.bid);
 double stop=entry-dir*dist,loss=0;
 if(lot<=0||contract<=0||tick<=0||stop<=0||!OrderCalcProfit(dir>0?ORDER_TYPE_BUY:ORDER_TYPE_SELL,_Symbol,lot,entry,stop,loss)||loss>=0||!MathIsValidNumber(loss))return false;
 return MathMax(-loss,dist*contract*lot*FixedUSDIDRRate)<=AccountInfoDouble(ACCOUNT_EQUITY)*0.01+1e-6;
}
void Scan(int index,datetime bar,const MqlTick &q){
 int day=Index(bar);if(day<0)return;
 if(index==0)obs[day].bars1++;else obs[day].bars5++;
 double vol=0;int dir=Setup(index,vol);if(dir==0)return;
 if(index==0)obs[day].raw1++;else obs[day].raw5++;
 if(!Session(bar)||q.ask-q.bid>MaxSpreadPrice)return;
 // Quality excludes historical USD news; no tradability claim.
 if(index==0)obs[day].quality1++;else obs[day].quality5++;
 if(RiskOK(dir,vol,q)){if(index==0)obs[day].risk1++;else obs[day].risk5++;}
}
int OnInit(){
 if(!(bool)MQLInfoInteger(MQL_TESTER)||!TechnicalOnlyNewsExemption||_Symbol!="XAUUSD_HISTDATA"||MaxSpreadPrice!=0.50||FixedUSDIDRRate!=18000.0)return INIT_PARAMETERS_INCORRECT;
 for(int i=0;i<5;i++){fast[i]=iMA(_Symbol,frames[i],20,0,MODE_EMA,PRICE_CLOSE);slow[i]=iMA(_Symbol,frames[i],50,0,MODE_EMA,PRICE_CLOSE);if(fast[i]==INVALID_HANDLE||slow[i]==INVALID_HANDLE)return INIT_FAILED;}
 rsi[0]=iRSI(_Symbol,PERIOD_M1,14,PRICE_CLOSE);rsi[1]=iRSI(_Symbol,PERIOD_M5,14,PRICE_CLOSE);atr=iATR(_Symbol,PERIOD_M5,14);
 if(rsi[0]==INVALID_HANDLE||rsi[1]==INVALID_HANDLE||atr==INVALID_HANDLE)return INIT_FAILED;
 seenM1=iTime(_Symbol,PERIOD_M1,0);seenM5=iTime(_Symbol,PERIOD_M5,0);
 Print("XS1_SCANNER_ONLY_V1 orders=0 historical_news_tested=0");return INIT_SUCCEEDED;
}
void OnTick(){
 MqlTick q;if(!SymbolInfoTick(_Symbol,q)||q.bid<=0||q.ask<q.bid)return;
 datetime m1=iTime(_Symbol,PERIOD_M1,0);if(m1<=0||m1==seenM1)return;seenM1=m1;Scan(0,m1,q);
 datetime m5=iTime(_Symbol,PERIOD_M5,0);if(m5>0&&m5!=seenM5){seenM5=m5;Scan(1,m5,q);}
}
void OnDeinit(const int reason){
 int days1=0,days5=0,daysRaw=0,daysQuality=0,daysRisk=0;
 for(int i=0;i<nDays;i++){
  Observation d=obs[i];
  if(d.raw1>0)days1++;if(d.raw5>0)days5++;
  if(d.raw1+d.raw5>0)daysRaw++;
  if(d.quality1+d.quality5>0)daysQuality++;
  if(d.risk1+d.risk5>0)daysRisk++;
  PrintFormat("XS1_SCAN_DAY_V1;day=%d;bars_m1=%I64d;bars_m5=%I64d;raw_m1=%I64d;raw_m5=%I64d;quality_m1=%I64d;quality_m5=%I64d;risk_m1=%I64d;risk_m5=%I64d",d.date,d.bars1,d.bars5,d.raw1,d.raw5,d.quality1,d.quality5,d.risk1,d.risk5);
 }
 PrintFormat("XS1_SCAN_SUMMARY_V1;days=%d;m1_days=%d;m5_days=%d;raw_days=%d;quality_days=%d;risk_days=%d;orders=0",nDays,days1,days5,daysRaw,daysQuality,daysRisk);
 for(int i=0;i<5;i++){if(fast[i]!=INVALID_HANDLE)IndicatorRelease(fast[i]);if(slow[i]!=INVALID_HANDLE)IndicatorRelease(slow[i]);}
 if(rsi[0]!=INVALID_HANDLE)IndicatorRelease(rsi[0]);if(rsi[1]!=INVALID_HANDLE)IndicatorRelease(rsi[1]);if(atr!=INVALID_HANDLE)IndicatorRelease(atr);
}
