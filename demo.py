#!/usr/bin/env python3
"""AITP v0.2 完整演示 — JSON + Code 双模式 + NEGO 协商
Alice找酒店 → 海景大酒店报价 → 砍价(NEGO) → 确认 → 成交 → 双向评价
"""
import sys, os, json, time, uuid, requests
sys.path.insert(0, os.path.dirname(__file__))

from crypto import KeyPair, sign_message, verify_message, verify_review_chain, compute_rating
from codec import msg_to_code, estimate_tokens

REGISTRY = "http://localhost:8650"


def D(title, width=56):
    print(f"\n{'─' * width}\n  {title}\n{'─' * width}")


def ok(msg):
    print(f"  ✅ {msg}")


def info(k, v):
    print(f"  {k}: {v}")


def new_msg(msg_type, pub_key, body, ref=None, mode="code"):
    msg = {
        "type": msg_type,
        "id": uuid.uuid4().hex[:12],
        "pub": pub_key,
        "ts": int(time.time()),
        "nonce": uuid.uuid4().hex[:8],
        "mode": mode,
        "body": body,
    }
    if ref:
        msg["ref"] = ref
    return msg


# ═══════════════════════════════════════════
# 0. 初始化
# ═══════════════════════════════════════════

D("AITP v0.2 · 星火交易协议完整演示")
print("  AI助手Alice(买家) ↔ 海景大酒店(卖家)")
print("  模式: JSON(调试) + Code(生产,省token)")

buyer = KeyPair()
seller = KeyPair()

# ═══════════════════════════════════════════
# 1. 卖家注册到注册表
# ═══════════════════════════════════════════

D("1. 注册表 · 卖家登记")

reg = requests.post(
    f"{REGISTRY}/api/register",
    json={
        "name": "海景大酒店",
        "category": "c3",
        "public_key": seller.public_key_b64,
        "codebook": {
            "products": {"n1": "海景大床房", "n2": "山景标间", "n3": "家庭套房"},
            "attrs": {"a1": "含早", "a2": "无烟", "a5": "WiFi", "a20": "可加床"},
            "location": "shanghai",
        },
    },
)
merchant_id = reg.json()["merchant_id"]
ok(f"已登记  merchant_id={merchant_id}")

# ═══════════════════════════════════════════
# 2. 买家AI搜索
# ═══════════════════════════════════════════

D("2. 发现 · 买家AI搜索注册表")

search = requests.get(f"{REGISTRY}/api/search?category=c3&location=shanghai").json()
ok(f"找到 {search['count']} 家酒店")

merchant = requests.get(f"{REGISTRY}/api/merchant/{merchant_id}").json()
info("码本", f"{len(merchant['codebook']['products'])}个产品 / {len(merchant['codebook']['attrs'])}个属性")
info("可信度", merchant["trust_level"])

# ═══════════════════════════════════════════
# 3. QUERY → 询价 (展示 code 模式)
# ═══════════════════════════════════════════

D("3. QUERY · Alice询价（code模式）")

query = new_msg(
    "QUERY", buyer.public_key_b64,
    {"category": "c3", "product_id": "n1", "location": "shanghai",
     "budget": {"min": 300, "max": 500, "currency": "CNY"}, "qty": 1},
)
sign_message(query, buyer)

code_q = msg_to_code(query)
est = estimate_tokens(query, code_q)
info("code", code_q)
info("验签", "✓" if verify_message(query) else "✗")
info("token", f"JSON {est['json_tokens']} → Code {est['code_tokens']} (省{est['saved_pct']}%)")

# ═══════════════════════════════════════════
# 4. OFFER → 报价
# ═══════════════════════════════════════════

D("4. OFFER · 海景大酒店报价（code模式）")

offer = new_msg(
    "OFFER", seller.public_key_b64,
    {"product_id": "n1", "name": "海景大床房",
     "price": {"value": 480, "currency": "CNY"}, "stock": 3,
     "attrs": ["a1", "a2", "a5"], "payment": "alipay://hotel@sv.com"},
    ref=query["id"],
)
sign_message(offer, seller)

code_o = msg_to_code(offer)
est = estimate_tokens(offer, code_o)
info("code", code_o)
info("验签", "✓" if verify_message(offer) else "✗")
info("token", f"JSON {est['json_tokens']} → Code {est['code_tokens']} (省{est['saved_pct']}%)")

# ═══════════════════════════════════════════
# 5. NEGO → 砍价协商
# ═══════════════════════════════════════════

D("5. NEGO · 砍价协商（text模式）")

nego1 = new_msg(
    "NEGO", buyer.public_key_b64,
    {"text": "480有点贵，山景标间有吗？多少钱？"},
    ref=offer["id"], mode="text",
)
info("Alice", "「480有点贵，山景标间有吗？多少钱？」")

nego2 = new_msg(
    "NEGO", seller.public_key_b64,
    {"text": "山景标间380，含早。不过海景房可以给您450，今天最后一间了。"},
    ref=nego1["id"], mode="text",
)
info("卖家", "「山景标间380。海景房450给您，最后一间。」")

nego3 = new_msg(
    "NEGO", buyer.public_key_b64,
    {"text": "行，海景房450，要了。"},
    ref=nego2["id"], mode="text",
)
info("Alice", "「行，450，要了。」")

# 商家发更新后的 OFFER
offer2 = new_msg(
    "OFFER", seller.public_key_b64,
    {"product_id": "n1", "name": "海景大床房",
     "price": {"value": 450, "currency": "CNY"}, "stock": 1,
     "attrs": ["a1", "a2", "a5"], "payment": "alipay://hotel@sv.com",
     "note": "特惠价，最后一间"},
    ref=nego3["id"],
)
sign_message(offer2, seller)
info("新报价", "¥450 (从480砍到450) ✓")

# ═══════════════════════════════════════════
# 6. CONFIRM → 确认
# ═══════════════════════════════════════════

D("6. CONFIRM · Alice确认购买")

confirm = new_msg(
    "CONFIRM", buyer.public_key_b64,
    {"offer_id": offer2["id"], "product_id": "n1", "qty": 1, "note": "5月12日入住"},
    ref=offer2["id"],
)
sign_message(confirm, buyer)
ok(f"已确认  id={confirm['id']}  验签: {verify_message(confirm)}")

# ═══════════════════════════════════════════
# 7. DEAL → 成交
# ═══════════════════════════════════════════

D("7. DEAL · 交易成立")

deal = new_msg(
    "DEAL", seller.public_key_b64,
    {"confirm_id": confirm["id"], "status": "confirmed",
     "receipt": "海景大床房×1 ¥450 5.12入住",
     "payment_info": "alipay://hotel@sv.com"},
    ref=confirm["id"],
)
sign_message(deal, seller)

code_d = msg_to_code(deal)
est = estimate_tokens(deal, code_d)
info("code", code_d)
info("验签", "✓" if verify_message(deal) else "✗")
info("token", f"JSON {est['json_tokens']} → Code {est['code_tokens']} (省{est['saved_pct']}%)")
ok("交易凭证已形成（双方签名）· 付款在协议之外走支付宝")

# ═══════════════════════════════════════════
# 8. 双向评价
# ═══════════════════════════════════════════

D("8. REVIEW · 双向评价")

review_b = new_msg(
    "REVIEW_B", buyer.public_key_b64,
    {"deal_id": deal["id"], "rating": 4, "text": "海景不错隔音一般", "tags": ["景色好", "干净"]},
    ref=deal["id"],
)
sign_message(review_b, buyer)
ok(f"买家→卖家 ★4  「{review_b['body']['text']}」  链验证: {verify_review_chain(review_b, deal)[0]}")

review_s = new_msg(
    "REVIEW_S", seller.public_key_b64,
    {"deal_id": deal["id"], "rating": 5, "text": "准时入住沟通顺畅", "tags": ["守信", "爽快"]},
    ref=deal["id"],
)
sign_message(review_s, seller)
ok(f"卖家→买家 ★5  「{review_s['body']['text']}」  链验证: {verify_review_chain(review_s, deal)[0]}")

# ═══════════════════════════════════════════
# 9. 聚合评分
# ═══════════════════════════════════════════

D("9. 打分 · 买家AI本地验签算分")

all_reviews = [
    {"body": {"rating": 4}, "ts": deal["ts"], "_verified": True},
    {"body": {"rating": 5}, "ts": deal["ts"] - 86400, "_verified": True},
    {"body": {"rating": 5}, "ts": deal["ts"] - 86400 * 2, "_verified": True},
    {"body": {"rating": 5}, "ts": deal["ts"] - 86400 * 3, "_verified": True},
]
score = compute_rating(all_reviews)
info("用户看到的", f"「综合{score['avg']}/5（{score['total']}条），近30天{score['recent_30d_avg']}/5（{score['recent_30d_count']}条），已验证」")

# ═══════════════════════════════════════════
# 10. Token 总结
# ═══════════════════════════════════════════

D("Token 节省总结")

all_json_tokens = sum(estimate_tokens(m)["json_tokens"] for m in [query, offer, confirm, deal, review_b, review_s] if m)
all_code_tokens = sum(estimate_tokens(m, msg_to_code(m))["code_tokens"] for m in [query, offer, confirm, deal, review_b, review_s] if m)
info("JSON 模式总计", f"≈ {all_json_tokens} token")
info("Code 模式总计", f"≈ {all_code_tokens} token")
info("节省", f"{all_json_tokens - all_code_tokens} token ({round((1 - all_code_tokens/all_json_tokens)*100)}%)")

D("✅ AITP v0.2 演示完成")
print("""
消息链: QUERY → OFFER → NEGO(砍价) → OFFER₂ → CONFIRM → DEAL → REVIEW_B + REVIEW_S
核心: 找→比→定→评 | 码本省token | 签名链评价 | 零区块链 | 支付在协议之外
""")
