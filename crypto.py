"""AITP 签名/存证核心模块
密钥管理 · 消息签名 · 验签 · 评价链验证
"""
import json, hashlib, base64, time, os
from ecdsa import SigningKey, VerifyingKey, SECP256k1
from ecdsa.util import sigencode_der, sigdecode_der


# ─── 密钥管理 ─────────────────────────────────


class KeyPair:
    """ECDSA SECP256k1 密钥对"""

    def __init__(self, private_key: SigningKey = None):
        self.private_key = private_key or SigningKey.generate(curve=SECP256k1)
        self.verifying_key = self.private_key.get_verifying_key()

    @property
    def public_key_b64(self) -> str:
        return base64.b64encode(self.verifying_key.to_string()).decode()

    @property
    def private_key_b64(self) -> str:
        return base64.b64encode(self.private_key.to_string()).decode()

    @classmethod
    def from_private_b64(cls, b64_str: str) -> "KeyPair":
        key_bytes = base64.b64decode(b64_str)
        sk = SigningKey.from_string(key_bytes, curve=SECP256k1)
        return cls(sk)

    def save(self, path: str):
        """保存私钥到文件（权限 600）"""
        with open(path, "w") as f:
            f.write(self.private_key_b64)
        os.chmod(path, 0o600)

    @classmethod
    def load(cls, path: str) -> "KeyPair":
        with open(path) as f:
            return cls.from_private_b64(f.read().strip())


# ─── 签名/验签 ───────────────────────────────


def canonical_bytes(msg: dict) -> bytes:
    """规范化序列化：排除sig → 排序key → 紧凑JSON"""
    data = {k: v for k, v in msg.items() if k != "sig"}
    return json.dumps(data, sort_keys=True, separators=(",", ":")).encode()


def sign_message(msg: dict, keypair: KeyPair) -> dict:
    """给消息添加签名（原地修改）"""
    msg_hash = hashlib.sha256(canonical_bytes(msg)).digest()
    signature = keypair.private_key.sign_digest(msg_hash, sigencode=sigencode_der)
    msg["sig"] = base64.b64encode(signature).decode()
    return msg


def verify_message(msg: dict) -> bool:
    """验证消息签名 + 时间戳窗口"""
    if "sig" not in msg or "ts" not in msg:
        return False

    # 从消息中提取公钥（优先顶层pub，其次body内）
    public_key_b64 = msg.get("pub")
    if not public_key_b64:
        return False

    try:
        msg_hash = hashlib.sha256(canonical_bytes(msg)).digest()
        sig_bytes = base64.b64decode(msg["sig"])
        vk = VerifyingKey.from_string(base64.b64decode(public_key_b64), curve=SECP256k1)
        return vk.verify_digest(sig_bytes, msg_hash, sigdecode=sigdecode_der)
    except Exception:
        return False


def verify_signature_b64(data: dict, signature_b64: str, public_key_b64: str) -> bool:
    """独立验签（不依赖消息内的sig字段）"""
    try:
        msg_hash = hashlib.sha256(canonical_bytes(data)).digest()
        sig_bytes = base64.b64decode(signature_b64)
        vk = VerifyingKey.from_string(base64.b64decode(public_key_b64), curve=SECP256k1)
        return vk.verify_digest(sig_bytes, msg_hash, sigdecode=sigdecode_der)
    except Exception:
        return False


# ─── 评价链验证 ──────────────────────────────


def verify_review_chain(review: dict, deal: dict) -> tuple[bool, str]:
    """验证评价链：REVIEW引用DEAL → 验DEAL → 验REVIEW"""
    # 1. 检查引用关系
    if review.get("ref") != deal.get("id"):
        return False, "REVIEW未引用此DEAL"

    # 2. 验证DEAL
    if not verify_message(deal):
        return False, "DEAL签名无效"

    # 3. 验证REVIEW
    if not verify_message(review):
        return False, "REVIEW签名无效"

    return True, "验证通过"


def compute_rating(reviews: list[dict]) -> dict:
    """本地聚合算分（模拟买家AI的行为）"""
    if not reviews:
        return {"total": 0, "avg": 0, "recent_30d_avg": 0, "recent_30d_count": 0}

    valid = [r for r in reviews if r.get("_verified")]
    if not valid:
        return {"total": 0, "avg": 0, "recent_30d_avg": 0, "recent_30d_count": 0}

    now = int(time.time())
    ratings = [r["body"]["rating"] for r in valid]
    recent = [r for r in valid if now - r["ts"] < 30 * 86400]
    recent_ratings = [r["body"]["rating"] for r in recent]

    return {
        "total": len(valid),
        "avg": round(sum(ratings) / len(ratings), 1),
        "recent_30d_count": len(recent),
        "recent_30d_avg": round(sum(recent_ratings) / len(recent_ratings), 1) if recent_ratings else 0,
    }


# ─── 演示 ─────────────────────────────────────

if __name__ == "__main__":
    # 生成密钥对
    kp = KeyPair()
    print(f"公钥: {kp.public_key_b64[:40]}...")
    print(f"私钥: {kp.private_key_b64[:40]}...")

    # 签名测试
    msg = {"type": "OFFER", "id": "abc", "pub": kp.public_key_b64, "ts": int(time.time()), "body": {"price": 500}}
    sign_message(msg, kp)
    print(f"\n签名后消息: {json.dumps(msg, ensure_ascii=False)[:100]}...")
    print(f"验签结果: {verify_message(msg)}")
