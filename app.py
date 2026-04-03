import asyncio
import json
import os
import csv
import io
from datetime import datetime

import opengradient as og
from flask import Flask, jsonify, request
from flask_cors import CORS

app = Flask(__name__, static_folder='frontend', static_url_path='')
CORS(app)

OG_PRIVATE_KEY = os.environ.get("OG_PRIVATE_KEY", "")
LLM_MODEL = og.TEE_LLM.GPT_4_1_2025_04_14

llm = og.LLM(private_key=OG_PRIVATE_KEY)

def init_approval():
    try:
        llm.ensure_opg_approval(0.1)
        print("✅ OPG approval ready")
    except Exception as e:
        print(f"⚠️  OPG approval warning: {e}")

@app.route('/')
def index():
    return app.send_static_file('index.html')

# ── Парсинг CSV транзакций ────────────────────────
def parse_csv(content: str) -> list:
    """Парсит CSV с транзакциями. Поддерживает форматы Binance, Bybit, кастомный."""
    rows = []
    try:
        reader = csv.DictReader(io.StringIO(content))
        for row in reader:
            rows.append(dict(row))
    except Exception:
        pass
    return rows

def parse_manual(data: list) -> list:
    """Принимает массив транзакций из JSON."""
    return data

# ── AI анализ налогов ─────────────────────────────
async def analyze_taxes(transactions: list, country: str = "RU") -> dict:
    tx_text = json.dumps(transactions, ensure_ascii=False, indent=2)

    country_rules = {
        "RU": "Россия: НДФЛ 13% (15% свыше 5 млн руб). Крипта — имущество. Срок владения не влияет на ставку. Доход = продажа - себестоимость (FIFO). Декларация 3-НДФЛ до 30 апреля.",
        "US": "США: краткосрочный CGT (менее 1 года) = обычный подоходный налог. Долгосрочный CGT (более 1 года) = 0%/15%/20%. FIFO по умолчанию. Form 8949 + Schedule D.",
        "EU": "ЕС: зависит от страны. Германия: 0% после 1 года владения. Франция: 30% flat tax. Нидерланды: налог на богатство 1.2%/год.",
        "UA": "Украина: НДФЛ 18% + военный сбор 1.5% = 19.5% с дохода от продажи крипты.",
    }
    rules = country_rules.get(country, country_rules["RU"])

    messages = [
        {
            "role": "system",
            "content": (
                f"Ты — профессиональный налоговый консультант по криптовалютам. "
                f"Налоговое законодательство: {rules}\n\n"
                "Твоя задача: проанализировать транзакции и рассчитать налоги. "
                "Отвечай ТОЛЬКО валидным JSON без пояснений вне JSON. "
                "Структура ответа:\n"
                "{\n"
                '  "summary": {"total_income": число, "total_cost": число, "total_profit": число, "tax_amount": число, "tax_rate": число, "currency": "RUB|USD|EUR"},\n'
                '  "transactions_analysis": [{"id": "...", "type": "buy|sell|swap", "asset": "...", "amount": число, "price": число, "cost_basis": число, "profit_loss": число, "tax": число, "notes": "..."}],\n'
                '  "tax_report": "подробное объяснение расчёта на русском",\n'
                '  "recommendations": ["совет 1", "совет 2"],\n'
                '  "warnings": ["предупреждение если есть"],\n'
                '  "methodology": "FIFO|LIFO|HIFO",\n'
                '  "declaration_deadline": "дата",\n'
                '  "verification_note": "Расчёт выполнен верифицированным AI OpenGradient TEE"\n'
                "}"
            )
        },
        {
            "role": "user",
            "content": f"Проанализируй следующие крипто-транзакции и рассчитай налоги:\n\n{tx_text}\n\nСтрана: {country}"
        }
    ]

    result = await llm.chat(
        model=LLM_MODEL,
        messages=messages,
        max_tokens=2000,
        temperature=0.0
    )

    raw = result.chat_output.get("content", "{}")
    try:
        import re
        match = re.search(r'\{.*\}', raw, re.DOTALL)
        data = json.loads(match.group()) if match else {}
        data["payment_hash"] = result.payment_hash
        return data
    except Exception:
        return {"error": "Ошибка парсинга ответа AI", "raw": raw}

async def generate_declaration(analysis: dict, country: str) -> str:
    messages = [
        {
            "role": "system",
            "content": "Ты — налоговый консультант. Составь текст декларации на русском языке на основе анализа транзакций."
        },
        {
            "role": "user",
            "content": f"На основе этого анализа составь краткий текст для налоговой декларации:\n{json.dumps(analysis, ensure_ascii=False)}\nСтрана: {country}"
        }
    ]
    result = await llm.chat(model=LLM_MODEL, messages=messages, max_tokens=800, temperature=0.1)
    return result.chat_output.get("content", "")

# ── Роуты ─────────────────────────────────────────
@app.route("/api/analyze", methods=["POST"])
def analyze():
    """Анализирует транзакции и считает налоги."""
    body = request.get_json(force=True)
    country = body.get("country", "RU")
    transactions = body.get("transactions", [])
    csv_content = body.get("csv", "")

    if csv_content:
        transactions = parse_csv(csv_content)

    if not transactions:
        return jsonify({"error": "Нет транзакций для анализа"}), 400

    result = asyncio.run(analyze_taxes(transactions, country))
    return jsonify(result)

@app.route("/api/declaration", methods=["POST"])
def declaration():
    """Генерирует текст декларации."""
    body = request.get_json(force=True)
    analysis = body.get("analysis", {})
    country = body.get("country", "RU")
    text = asyncio.run(generate_declaration(analysis, country))
    return jsonify({"declaration": text})

@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "llm": bool(OG_PRIVATE_KEY),
        "time": datetime.now().isoformat()
    })

if __name__ == "__main__":
    init_approval()
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT', 5000)), debug=False)
