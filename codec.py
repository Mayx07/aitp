"""AITP 码本编码 — JSON ↔ Code 双模式互转
Code 模式用管道符分隔，定序字段，省 token 70%+
"""
import json


# ─── 消息类型码 ────────────────────────────────
TYPE_CODES = {
    "QUERY": "Q",
    "OFFER": "O",
    "NEGO": "N",
    "CONFIRM": "C",
    "DEAL": "D",
    "REVIEW_B": "RB",
    "REVIEW_S": "RS",
}
TYPE_DECODE = {v: k for k, v in TYPE_CODES.items()}


# ─── 各消息类型的 code 格式字段顺序 ─────────────
FORMATS = {
    "QUERY":     "type id ref pub ts nonce category product_id location budget_min budget_max currency qty attrs",
    "OFFER":     "type id ref pub ts nonce product_id name price currency stock attrs payment valid_until",
    "NEGO":      "type id ref pub ts nonce mode text",
    "CONFIRM":   "type id ref pub ts nonce offer_id product_id qty note",
    "DEAL":      "type id ref pub ts nonce confirm_id status receipt payment_info",
    "REVIEW_B":  "type id ref pub ts nonce deal_id rating text tags",
    "REVIEW_S":  "type id ref pub ts nonce deal_id rating text tags",
}


def _get_field(msg: dict, field: str) -> str:
    """从消息中提取字段值（支持嵌套 body.price.value 等）"""
    body = msg.get("body", {})
    field_map = {
        "category": body.get("category", ""),
        "product_id": body.get("product_id", ""),
        "location": body.get("location", ""),
        "budget_min": body.get("budget", {}).get("min", ""),
        "budget_max": body.get("budget", {}).get("max", ""),
        "currency": body.get("budget", {}).get("currency", "") or body.get("currency", ""),
        "qty": body.get("qty", ""),
        "attrs": "",  # handled separately
        "name": body.get("name", "") or (body.get("products", [{}])[0].get("name", "") if body.get("products") else ""),
        "price": body.get("price", {}).get("value", "") or (body.get("products", [{}])[0].get("price", {}).get("value", "") if body.get("products") else ""),
        "stock": body.get("stock", "") or (body.get("products", [{}])[0].get("stock", "") if body.get("products") else ""),
        "payment": body.get("payment", "") or (body.get("payment", [""])[0] if isinstance(body.get("payment"), list) else ""),
        "valid_until": body.get("valid_until", ""),
        "mode": msg.get("mode", ""),
        "text": body.get("text", ""),
        "rating": body.get("rating", ""),
        "tags": "",  # handled separately
        "deal_id": body.get("deal_id", ""),
        "offer_id": body.get("offer_id", ""),
        "confirm_id": body.get("confirm_id", ""),
        "status": body.get("status", ""),
        "receipt": body.get("receipt", ""),
        "payment_info": body.get("payment_info", ""),
        "note": body.get("note", ""),
    }
    return str(field_map.get(field, ""))


def msg_to_code(msg: dict) -> str:
    """JSON 消息 → code 模式字符串"""
    msg_type = msg["type"]
    fields = FORMATS[msg_type].split()
    parts = []

    for f in fields:
        if f == "type":
            parts.append(TYPE_CODES.get(msg_type, msg_type))
        elif f == "tags":
            parts.append(",".join(msg.get("body", {}).get("tags", [])))
        elif f == "attrs":
            parts.append(",".join(msg.get("body", {}).get("attrs", [])))
        elif f in ("id", "ref", "pub", "ts", "nonce", "sig"):
            parts.append(str(msg.get(f, "")))
        elif f == "mode":
            parts.append(msg.get("mode", "text"))
        else:
            parts.append(_get_field(msg, f))
    return "|".join(parts)


def code_to_msg(code: str) -> dict:
    """code 模式字符串 → JSON 消息"""
    parts = code.split("|")
    type_code = parts[0]
    msg_type = TYPE_DECODE.get(type_code, type_code)
    fields = FORMATS[msg_type].split()

    values = {}
    body = {}
    for i, f in enumerate(fields):
        val = parts[i] if i < len(parts) else ""
        if f == "type":
            values["type"] = msg_type
        elif f in ("id", "ref", "pub", "ts", "nonce", "mode"):
            values[f] = val
        elif f == "sig":
            values["sig"] = val
        elif f == "tags":
            body[f] = [t for t in val.split(",") if t]
        elif f == "attrs":
            body[f] = [a for a in val.split(",") if a]
        elif f == "budget_min":
            body.setdefault("budget", {})["min"] = int(val) if val else 0
        elif f == "budget_max":
            body.setdefault("budget", {})["max"] = int(val) if val else 0
        elif f == "price":
            body["price"] = {"value": int(val) if val else 0, "currency": body.get("currency", "CNY")}
        elif f == "currency":
            if "price" not in body:
                body.setdefault("budget", {})["currency"] = val
            body["currency"] = val
        elif f in ("name", "stock", "payment", "valid_until",
                     "category", "qty", "note", "text",
                     "deal_id", "offer_id", "confirm_id",
                     "status", "receipt", "payment_info"):
            body[f] = val
        elif f == "rating":
            body[f] = int(val) if val else 0
        elif f == "product_id":
            body[f] = val
        elif f == "location":
            body[f] = val
    values["body"] = body
    return values


def estimate_tokens(msg: dict, code_str: str = None) -> dict:
    """估算 JSON vs Code 的 token 用量"""
    json_str = json.dumps(msg, ensure_ascii=False, separators=(",", ":"))
    json_tokens = len(json_str) // 3  # 粗略：3字符≈1token
    code_str = code_str or msg_to_code(msg)
    code_tokens = len(code_str) // 3
    return {
        "json_tokens": json_tokens,
        "code_tokens": code_tokens,
        "saved": json_tokens - code_tokens,
        "saved_pct": round((1 - code_tokens / json_tokens) * 100) if json_tokens else 0,
        "json_preview": json_str[:80],
        "code_preview": code_str[:80],
    }


# ─── 演示 ──────────────────────────────────────

if __name__ == "__main__":
    # 构造一条 OFFER 消息
    offer_json = {
        "type": "OFFER",
        "id": "1b7d894cb347",
        "ref": "6ae4ada7cf6b",
        "pub": "Sugo8+VjjmJhIMqlbtMvYRhE18i378...",
        "ts": "1778512345",
        "nonce": "a1b2c3d4",
        "mode": "code",
        "body": {
            "product_id": "n1",
            "name": "海景大床房",
            "price": {"value": 480, "currency": "CNY"},
            "stock": 3,
            "attrs": ["a1", "a2"],
            "payment": "alipay://hotel@sv.com",
        },
    }

    code = msg_to_code(offer_json)
    est = estimate_tokens(offer_json, code)

    print("JSON 模式:")
    print(f"  {est['json_preview']}...")
    print(f"  token ≈ {est['json_tokens']}")
    print(f"\nCode 模式:")
    print(f"  {est['code_preview']}...")
    print(f"  token ≈ {est['code_tokens']}")
    print(f"\n节省: {est['saved']} token ({est['saved_pct']}%)")

    # 验证互转
    decoded = code_to_msg(code)
    print(f"\n互转验证: type={decoded['type']} body.keys={list(decoded['body'].keys())}")
