# 🔐 CryptoTax AI — Верифицированный налоговый расчёт

Налоговый помощник для крипто-инвесторов на базе OpenGradient TEE.
Каждый расчёт имеет криптографическое доказательство — важно при споре с налоговой.

## Запуск

```bash
cd backend
pip install -r requirements.txt
export OG_PRIVATE_KEY="0x твой_ключ"   # Linux/Mac
# $env:OG_PRIVATE_KEY="0x твой_ключ"  # Windows PowerShell
python app.py
```

Открой `frontend/index.html` или `http://localhost:5000`

## Форматы транзакций

### JSON (ручной ввод)
```json
[
  {
    "date": "2024-01-15",
    "type": "buy|sell|swap",
    "asset": "BTC",
    "amount": 0.5,
    "price_usd": 42000,
    "fee_usd": 21
  }
]
```

### CSV (Binance/Bybit/Coinbase)
Загрузи файл экспорта истории транзакций.

## Поддерживаемые юрисдикции
- 🇷🇺 Россия — НДФЛ 13%/15%, FIFO, декларация 3-НДФЛ
- 🇺🇸 США — краткосрочный/долгосрочный CGT, Form 8949
- 🇪🇺 ЕС — по стране (Германия, Франция, Нидерланды)
- 🇺🇦 Украина — НДФЛ 18% + военный сбор 1.5%
