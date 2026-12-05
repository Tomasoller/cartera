# Mi cartera

App web instalable (PWA) para seguir una cartera de inversión.

- `index.html`: la app. Las posiciones se guardan solo en el navegador (localStorage), nunca en este repositorio.
- `scripts/fetch_prices.py` + `.github/workflows/prices.yml`: cada 15 min en horario de mercado descarga precios (Yahoo Finance) a `prices.json`, y una vez al día el histórico a `history.json`.
- Cripto: precio en vivo desde CoinGecko en el navegador.
- `symbols.json`: ISIN y símbolos de mercado de cada activo.
