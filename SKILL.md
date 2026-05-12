---
name: ai-trade-protocol
description: 'AI Trade Protocol — open infrastructure for AI-to-AI commerce negotiation. Defines message formats and signature rules only; never touches funds.'
metadata:
  author: Mayx07
  version: 1.0.0
  category: ai-ml
  tags:
    - agent-commerce
    - decentralized-trust
    - ecdsa-signatures
    - review-chain
    - token-efficiency
    - codec
---

# AITP — AI Trade Protocol

> Standard negotiation path for AI assistants: Discover → Compare → Commit → Review. Protocol defines message formats and signature rules only — never touches funds.

## Workspace

- Repository: https://github.com/Mayx07/aitp (MIT)
- One-liner: `curl -sL https://raw.githubusercontent.com/Mayx07/aitp/main/setup.sh | bash`
- Demo: `python3 demo.py` (7-step full pipeline)

## Workflow

1. **Install** — `pip install ecdsa requests` + `git clone`
2. **Launch** — `python3 registry.py &` (registry service, port 8650)
3. **Verify** — `python3 demo.py` (all 7 steps must pass)
4. **Stop** — `pkill -f registry.py`

## Protocol Messages (7 Steps)

```
QUERY       Buyer→Seller    Request quote            Unsigned
OFFER       Seller→Buyer    Quote + inventory        Seller-signed
NEGO        Bidirectional   Free negotiation         Both-signed
CONFIRM     Buyer→Seller    Confirm purchase         Buyer-signed
DEAL        Seller→Buyer    Deal confirmation        Seller-signed  ← transaction proof formed
REVIEW_B    Buyer→Seller    Review seller            Buyer-signed (refs DEAL ID)
REVIEW_S    Seller→Buyer    Review buyer             Seller-signed (refs DEAL ID)
```

## Rules

- Don't touch payment/funds flow — protocol stops at proof layer
- Don't sign over the `sig` field — exclude sig → sort JSON → sha256 → ECDSA
- Don't accept reviews not bound to a valid DEAL ID — prevents fake reviews
- Codec mode saves ~58% tokens, use it for production, JSON for debugging

## Validation

- [ ] `demo.py` all 7 steps pass
- [ ] Token savings ~58%
- [ ] Registry local signature verification passes
- [ ] `setup.sh` completes with all ✅

## Architecture Layers

```
Identity → Registry → Protocol (7 msgs) → Proof → Payment (untouched) → Display
```

- Identity: Merchant generates keypair → public key registered = identity
- Registry: Searchable merchant index
- Protocol: AI↔AI standardized messages
- Proof: Dual-signed transaction records + bidirectional review chain → local verification
- Payment: Outside protocol (Alipay/WeChat)
- Display: Buyer AI local verification → score + trust status

## Contrast

| Dimension | Traditional Platform | AITP |
|-----------|:---:|:---:|
| Commission | 15-30% | 0 |
| Onboarding | Days of review | Minutes |
| Review trust | Platform-controlled | ECDSA chain, locally verifiable |
| Fund custody | Platform holds funds | Never touches funds |
| Centralization | Strong | None |

## References

- `SPEC.md` — Protocol specification (message formats, signature rules, codec system)
- `registry.py` — Registry service (register, search, lookup)
- `crypto.py` — Signatures (ECDSA keys, verification, review chain)
- `codec.py` — Codec (JSON ↔ compact code)
- `demo.py` — Full end-to-end demonstration
- `setup.sh` — One-click install and verify
