import os
import json
import urllib.request
import urllib.parse
import yfinance as yf

# Récupération des secrets configurés dans GitHub
SUPABASE_URL = os.environ["SUPABASE_URL"].rstrip("/")
SUPABASE_KEY = os.environ["SUPABASE_SERVICE_ROLE_KEY"]

# Table de correspondance pour les tickers européens / ETF
YAHOO_SYMBOL_MAP = {
    # Actions / ETF Euronext Paris (.PA)
    "PSP5": "PSP5.PA",
    "PAEEM": "PAEEM.PA",
    "CW8": "CW8.PA",
    "WPEA": "WPEA.PA",
    "MWRD": "MWRD.PA",
    "ETZ": "ETZ.PA",
    "SEL": "SEL.PA",
    "STLAP": "STLAP.PA",
    "ALLPL": "ALLPL.PA",
    "ORA": "ORA.PA",
    "AF": "AF.PA",
    "STM": "STM.PA",
    "CS": "CS.PA",
    "ACA": "ACA.PA",
    "DBG": "DBG.PA",
    "CEBH": "CEBH.PA",
    "PUST": "PUST.PA",
    "WSRI": "WSRI.PA",
    # ETF Xetra (.DE), Amsterdam (.AS), Londres (.L)
    "ISED": "ISED.AS",
    "36B3": "36B3.DE",
    "IS0E": "IS0E.DE",
    "IWDA": "IWDA.AS",
    "SUWS": "SUWS.L",
    "EIMI": "EIMI.L",
    "IAUP": "IAUP.L",
}


def supabase_request(method, path, payload=None):
    url = f"{SUPABASE_URL}/rest/v1/{path}"
    headers = {
        "apikey": SUPABASE_KEY,
        "Authorization": f"Bearer {SUPABASE_KEY}",
        "Content-Type": "application/json",
    }
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req) as resp:
        body = resp.read().decode("utf-8")
        return json.loads(body) if body else None


def get_yahoo_symbol(ticker):
    tk = str(ticker or "").strip().upper()
    return YAHOO_SYMBOL_MAP.get(tk, tk)


def fetch_price(symbol):
    try:
        t = yf.Ticker(symbol)
        hist = t.history(period="5d")
        if not hist.empty and "Close" in hist:
            price = float(hist["Close"].dropna().iloc[-1])
            if price > 0:
                return round(price, 4)
    except Exception as e:
        print(f"Erreur yfinance pour {symbol}: {e}")
    return None


def main():
    assets = supabase_request("GET", "portfolio_assets?select=ticker")
    if not assets:
        print("Aucun actif trouvé dans portfolio_assets.")
        return

    updated = 0
    failed = []

    for row in assets:
        ticker = row.get("ticker")
        if not ticker:
            continue

        yahoo_sym = get_yahoo_symbol(ticker)
        price = fetch_price(yahoo_sym)

        if price is not None:
            encoded_tk = urllib.parse.quote(ticker, safe="")
            try:
                supabase_request(
                    "PATCH",
                    f"portfolio_assets?ticker=eq.{encoded_tk}",
                    {"current_price": price},
                )
                print(f"OK : {ticker} ({yahoo_sym}) -> {price}")
                updated += 1
            except Exception as e:
                print(f"Erreur DB pour {ticker}: {e}")
                failed.append(f"{ticker} (DB)")
        else:
            print(f"Introuvable : {ticker} ({yahoo_sym})")
            failed.append(f"{ticker} ({yahoo_sym})")

    print(f"\nTerminé : {updated}/{len(assets)} mis à jour.")
    if failed:
        print("À vérifier :", ", ".join(failed))


if __name__ == "__main__":
    main()
