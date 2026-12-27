import os
import secrets
from fastapi import FastAPI, Depends, HTTPException
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from fastapi.responses import HTMLResponse
import ccxt.async_support as ccxt

app = FastAPI(title="Mavis AI")
security = HTTPBasic()

USERNAME = os.getenv("DASHBOARD_USERNAME", "mavis")
PASSWORD = os.getenv("DASHBOARD_PASSWORD", "")

def verify_user(credentials: HTTPBasicCredentials = Depends(security)):
    if not PASSWORD:
        raise HTTPException(503, "Dashboard password not configured")
    valid_user = secrets.compare_digest(credentials.username, USERNAME)
    valid_pass = secrets.compare_digest(credentials.password, PASSWORD)
    if not (valid_user and valid_pass):
        raise HTTPException(401, "Incorrect login")
    return credentials.username

@app.get("/health")
async def health():
    return {"status": "online", "bot": "Mavis AI"}

@app.get("/", response_class=HTMLResponse)
async def dashboard(user: str = Depends(verify_user)):
    return """
    <html>
    <head><title>Mavis AI Dashboard</title>
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <style>
    body{background:#10141c;color:white;font-family:Arial;padding:25px}
    .box{background:#202938;padding:20px;border-radius:14px;margin:15px 0}
    button{background:#f0b90b;border:0;padding:14px;border-radius:8px;font-weight:bold}
    </style></head>
    <body>
    <h1> MAVIS AI </h1>
    <div class="box">
    <h3>Binance Market Scanner</h3>
    <p>Spot + USD-M Futures</p>
    <p>Timeframes: 15m / 1H / 4H / 1D</p>
    <p>Minimum score: 95/100</p>
    <p>Live trading: DISABLED</p>
    <button onclick="scan()">SCAN MARKET</button>
    <pre id="result">Ready to scan</pre>
    </div>
    <script>
    async function scan(){
      document.getElementById('result').textContent='Scanning...';
      try{
        let r=await fetch('/api/scan');
        let d=await r.json();
        document.getElementById('result').textContent=
          JSON.stringify(d,null,2);
      }catch(e){
        document.getElementById('result').textContent=e.message;
      }
    }
    </script>
    </body></html>
    """

@app.get("/api/scan")
async def scan(user: str = Depends(verify_user)):
    exchange = ccxt.binance({"enableRateLimit": True})
    try:
        tickers = await exchange.fetch_tickers()
        coins = []
        for symbol, ticker in tickers.items():
            if symbol.endswith("/USDT") and ticker.get("quoteVolume"):
                coins.append({
                    "symbol": symbol,
                    "price": ticker.get("last"),
                    "volume": ticker.get("quoteVolume")
                })
        coins.sort(key=lambda x: x["volume"] or 0, reverse=True)
        return {
            "source": "Binance public market data",
            "execution": "DISABLED",
            "message": "Volume watchlist only; no verified bullish signals yet",
            "coins": coins[:20]
        }
    finally:
        await exchange.close()
