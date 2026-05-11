#!/usr/bin/env python3
"""AITP 注册表服务 — 极简原型
商户登记 / 搜索 / 信息查询 / JSON 文件存储
"""

import json, os, time, uuid, hashlib
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
MERCHANTS_FILE = os.path.join(DATA_DIR, "merchants.json")


def load_merchants():
    if not os.path.exists(MERCHANTS_FILE):
        return {}
    with open(MERCHANTS_FILE) as f:
        return json.load(f)


def save_merchants(data):
    os.makedirs(DATA_DIR, exist_ok=True)
    with open(MERCHANTS_FILE, "w") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


class RegistryHandler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass  # 静默日志

    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", len(body))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length)) if length else {}

        if path == "/api/register":
            self._register(body)
        else:
            self._send_json({"error": "not found"}, 404)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        params = parse_qs(parsed.query)

        if path == "/api/search":
            self._search(params)
        elif path.startswith("/api/merchant/"):
            merchant_id = path.split("/")[-1]
            self._get_merchant(merchant_id)
        elif path == "/api/stats":
            self._stats()
        else:
            self._send_json({"error": "not found"}, 404)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    # ─── API ───────────────────────────────────────────

    def _register(self, body):
        required = ["name", "category", "public_key"]
        for r in required:
            if not body.get(r):
                return self._send_json({"error": f"缺少必填字段: {r}"}, 400)

        merchants = load_merchants()

        # 检查公钥是否已注册
        for mid, m in merchants.items():
            if m.get("public_key") == body["public_key"]:
                return self._send_json({"error": "该公钥已注册", "merchant_id": mid}, 409)

        merchant_id = uuid.uuid4().hex[:12]
        merchant = {
            "id": merchant_id,
            "name": body["name"],
            "category": body["category"],
            "public_key": body["public_key"],
            "contact": body.get("contact", {}),
            "codebook": body.get("codebook", {}),
            "products_url": body.get("products_url", ""),
            "trust_level": "managed",  # managed | verified
            "created_at": int(time.time()),
            "updated_at": int(time.time()),
        }
        merchants[merchant_id] = merchant
        save_merchants(merchants)

        self._send_json(
            {
                "merchant_id": merchant_id,
                "url": f"registry.ai/m/{merchant_id}",
                "trust_level": "managed",
            },
            201,
        )

    def _search(self, params):
        merchants = load_merchants()
        results = []

        category = params.get("category", [None])[0]
        location = params.get("location", [None])[0]
        budget_max = params.get("budget_max", [None])[0]
        attrs = params.get("attrs", [None])[0]

        for mid, m in merchants.items():
            # 类目过滤
            if category and m.get("category") != category:
                continue

            # 位置过滤（简单字符串匹配）
            if location:
                codebook = m.get("codebook", {})
                loc = codebook.get("location", "")
                if location.lower() not in loc.lower():
                    continue

            # 属性过滤
            if attrs:
                codebook = m.get("codebook", {})
                merchant_attrs = list(codebook.get("attrs", {}).keys())
                want_attrs = attrs.split(",")
                if not all(a in merchant_attrs for a in want_attrs):
                    continue

            results.append(
                {
                    "id": mid,
                    "name": m["name"],
                    "category": m["category"],
                    "trust_level": m["trust_level"],
                }
            )

        self._send_json({"merchants": results, "count": len(results)})

    def _get_merchant(self, merchant_id):
        merchants = load_merchants()
        m = merchants.get(merchant_id)
        if not m:
            return self._send_json({"error": "商户不存在"}, 404)

        # 返回公钥 + 码本 + 基本信息（不暴露联系方式详情）
        self._send_json(
            {
                "id": m["id"],
                "name": m["name"],
                "category": m["category"],
                "public_key": m["public_key"],
                "codebook": m.get("codebook", {}),
                "products_url": m.get("products_url", ""),
                "trust_level": m["trust_level"],
                "created_at": m["created_at"],
                "reviews_count": 0,  # 后续接入评价系统
            }
        )

    def _stats(self):
        merchants = load_merchants()
        self._send_json(
            {
                "total_merchants": len(merchants),
                "categories": list(set(m["category"] for m in merchants.values())),
            }
        )


if __name__ == "__main__":
    port = 8650
    print(f"📋 AITP 注册表启动 → http://localhost:{port}")
    HTTPServer(("0.0.0.0", port), RegistryHandler).serve_forever()
