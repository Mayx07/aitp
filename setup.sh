#!/usr/bin/env bash
set -e

# ═══════════════════════════════════════════════
#  AITP · 一键安装和验证
#  用法: curl -sL https://raw.githubusercontent.com/Mayx07/aitp/main/setup.sh | bash
# ═══════════════════════════════════════════════

GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m'

pass()  { echo -e "${GREEN}  ✅ $1${NC}"; }
fail()  { echo -e "${RED}  ❌ $1${NC}"; exit 1; }
info()  { echo -e "${YELLOW}  → $1${NC}"; }

echo "═══════════════════════════════════════════════"
echo "  AITP · 星火交易协议 v0.2  安装和验证"
echo "═══════════════════════════════════════════════"

# ── 1. 检查 Python ──
info "检查 Python..."
python3 --version >/dev/null 2>&1 || fail "需要 Python 3.9+"
pass "Python $(python3 --version 2>&1 | cut -d' ' -f2)"

# ── 2. 装依赖 ──
info "安装依赖 (ecdsa, requests)..."
pip install ecdsa requests --break-system-packages -q 2>/dev/null || pip install ecdsa requests -q 2>/dev/null
python3 -c "import ecdsa, requests" 2>/dev/null || fail "依赖安装失败"
pass "依赖就绪"

# ── 3. 获取项目 ──
AITP_DIR="/tmp/aitp"
if [ -d "$AITP_DIR/.git" ]; then
    info "项目已存在，更新..."
    cd "$AITP_DIR" && git pull -q 2>/dev/null || true
else
    info "克隆项目..."
    rm -rf "$AITP_DIR"
    git clone -q git@github.com:Mayx07/aitp.git "$AITP_DIR" 2>/dev/null || \
    git clone -q https://github.com/Mayx07/aitp.git "$AITP_DIR"
fi
pass "项目就绪 ($AITP_DIR)"

# ── 4. 启动注册表 ──
info "启动注册表服务 (端口 8650)..."
cd "$AITP_DIR"
python3 registry.py &
REG_PID=$!
sleep 2

# 验证注册表是否启动
if ! kill -0 $REG_PID 2>/dev/null; then
    fail "注册表启动失败"
fi
pass "注册表运行中 (PID $REG_PID)"

# ── 5. 跑完整验证 ──
echo ""
echo "─────────────────────────────────────────────────"
echo "  运行完整交易验证..."
echo "─────────────────────────────────────────────────"
DEMO_OUTPUT=$(python3 demo.py 2>&1)
DEMO_EXIT=$?

# ── 6. 清理 ──
kill $REG_PID 2>/dev/null || true

# ── 7. 检查结果 ──
echo "$DEMO_OUTPUT"
echo ""

if [ $DEMO_EXIT -ne 0 ]; then
    fail "demo.py 执行失败 (exit $DEMO_EXIT)"
fi

# 逐项验证
check() {
    echo "$DEMO_OUTPUT" | grep -q "$1" && pass "$2" || fail "$2"
}

check "✅ AITP v0.2 演示完成"      "完整流程通过"
check "token (58%\|59%\|60%\|55%\|56%\|57%\|58%\|61%\|62%\|63%\|64%\|65%)" "码本编码节省 token"
check "链验证: True"                 "评价签名链验证"
check "已登记  merchant_id"         "注册表登记"
check "交易凭证已形成"               "DEAL 凭证形成"

echo ""
echo "═══════════════════════════════════════════════"
echo -e "  ${GREEN}AITP v0.2 — 全部验证通过${NC}"
echo "═══════════════════════════════════════════════"
echo ""
echo "  项目: https://github.com/Mayx07/aitp"
echo "  规范: SPEC.md  |  注册表 registry.py:8650"
echo "  消息: QUERY → OFFER → NEGO → CONFIRM → DEAL → REVIEW"
echo ""
