# 星火交易协议规范 AITP v0.2

> AI 助手之间的标准沟通路径：找 → 比 → 定 → 评  
> 不碰付款、物流、售后。复杂沟通交给人类已有的微信/电话。

---

## 一、设计原则

1. **协议不是平台** — 只定义消息格式和签名规则，不管业务
2. **省 token 优先** — 码本模式大幅压缩消息体积
3. **签名即信任** — 每条消息自带签名，无需中心化验证
4. **双向评价** — 买卖双方互评，引用 DEAL 链，本地验签算分
5. **语言无关** — 协议是规范，参考实现只是示例

---

## 二、公共消息结构

每条消息 JSON 格式如下（码本模式见第四章）：

```
{
  "type":  "消息类型",        // QUERY|OFFER|NEGO|CONFIRM|DEAL|REVIEW_B|REVIEW_S
  "id":    "消息ID",          // UUID
  "ref":   "引用消息ID",       // 可选，如 OFFER 引用 QUERY，REVIEW 引用 DEAL
  "pub":   "发送方公钥",       // base64，验签用
  "ts":    时间戳,            // Unix 秒
  "nonce": "随机数",          // 防重放
  "mode":  "code"|"text",    // code=码本模式, text=自然语言
  "body":  {},               // 消息体（见后）
  "sig":   "签名"             // ECDSA签名(base64)
}
```

**签名规则：** 排除 `sig` 字段 → 字段按 key 排序 → 紧凑 JSON → sha256 → ECDSA SECP256k1 签名 → base64

---

## 三、七条消息

### 3.1 QUERY — 询价

买家 → 卖家。请求商品/服务详情。

```
body: {
  "category": "类目码",       // 见码本
  "product_id": "商品码",     // 可选，商户码本中的编号
  "attrs": ["属性码"],        // 可选，需求属性
  "location": "地区码",       // 可选
  "budget": {"min": 0, "max": 500, "currency": "CNY"},
  "qty": 1
}
```

**码本模式示例（36 token）：**
```
Q|a1b2||1715432100|n1|c5|500|CNY|1|shanghai|sig...
```

### 3.2 OFFER — 报价

卖家 → 买家。卖家签名。根据 QUERY 返回报价。

```
body: {
  "products": [
    {
      "product_id": "n1",
      "name": "商品名",
      "price": {"value": 500, "currency": "CNY"},
      "stock": 10,
      "attrs": ["a1","a2"],
      "delivery": "快递",
      "note": "备注"
    }
  ],
  "payment": ["alipay://xxx@qq.com"],  // 可选，收款方式
  "valid_until": 时间戳                // 报价有效期
}
```

**码本模式示例（~45 token）：**
```
O|b2c3|a1b2||1715432100|n1|500|CNY|10|a1|a2|0|alipay://x@q.com|1715500000|sig...
```

### 3.3 NEGO — 自由协商

双向。价格拉扯、改需求、要图片、换规格。不限制内容。

```
body: {
  "text": "自然语言内容"
}
```

mode 为 "text" 时用自然语言，mode 为 "code" 时可做简单参数修改。NEGO 不强制签名（可选签）。

### 3.4 CONFIRM — 确认购买

买家 → 卖家。买家签名。引用最后一条 OFFER ID。

```
body: {
  "offer_id": "引用的OFFER ID",
  "product_id": "n1",
  "qty": 1,
  "note": "买家备注"
}
```

### 3.5 DEAL — 成交确认

卖家 → 买家。卖家签名。引用 CONFIRM ID。此消息形成交易凭证。

```
body: {
  "confirm_id": "引用的CONFIRM ID",
  "status": "confirmed",
  "receipt": "交易摘要",
  "payment_info": "收款二维码/账号"  // 可选
}
```

DEAL 存在 + 双方签名 = 交易成立。付款在协议之外。

### 3.6 REVIEW_B — 买家评价卖家

买家签名。引用 DEAL ID。

```
body: {
  "deal_id": "引用的DEAL ID",
  "rating": 4,           // 1-5
  "text": "干净但隔音差",
  "tags": ["干净","性价比高"]
}
```

### 3.7 REVIEW_S — 卖家评价买家

卖家签名。引用 DEAL ID。

```
body: {
  "deal_id": "引用的DEAL ID",
  "rating": 5,
  "text": "准时入住，沟通顺畅",
  "tags": ["守信","爽快"]
}
```

---

## 四、码本系统

### 4.1 标准码本（协议内置）

| 码段 | 内容 | 示例 |
|------|------|------|
| c1-c99 | 类目 | c3=酒店, c7=餐饮, c12=洗车 |
| a1-a99 | 通用属性 | a1=含早, a2=无烟, a5=WiFi |
| cur | 货币 | CNY/USD/JPY... |
| loc | 地区 | 城市拼音缩写 |

标准码由协议维护，版本化发布。

### 4.2 商户自定义码

商户注册时提交自己的码本：

```json
{
  "merchant_id": "abc123",
  "codebook": {
    "products": {"n1": "海景大床房", "n2": "山景标间", "n3": "家庭套房"},
    "attrs": {"a20": "可加床", "a21": "浴缸", "a22": "阳台"},
    "payment": {"p1": "微信", "p2": "支付宝"}
  }
}
```

买家 AI 搜索注册表时获取商户码本并缓存，后续通信全程用码。

### 4.3 降级规则

- 码本未命中 → 该字段用自然语言（JSON 模式下完全兼容）
- 商户未提交码本 → 全程走 JSON 模式
- 协议版本不匹配 → 走 JSON 模式兜底

---

## 五、评价系统

### 5.1 单条评价验证

```
1. REVIEW 引用 DEAL ID
2. 拉取对应 DEAL 消息
3. 验 DEAL 签名（买卖双方）
4. 验 REVIEW 签名
5. 全部通过 → 评价有效
```

### 5.2 聚合分计算

```
买家AI本地：
1. 拉取商家所有 REVIEW_B + 对应 DEAL
2. 丢弃签名无效的
3. 统计：总数 / 平均分 / 近30天分 / 评分分布
4. 展示：「综合4.7/5（128条），近30天4.5/5（23条），已验证」
```

### 5.3 防恶意

- 假评：无法引用有效 DEAL → 验签失败 → 丢弃
- 删评：删除后签名链断裂 → 任何 AI 验签时发现
- 刷分：需真实交易 → 有成本
- 极端值：被 128 条的大数稀释

---

## 六、注册表 API

### 6.1 商户登记

```
POST /api/register
{
  "name": "XX海景酒店",
  "category": "c3",
  "contact": {"email": "xx@xx.com", "phone": "138xxxx"},
  "public_key": "base64公钥",
  "codebook": {...},          // 可选，商户码本
  "products_url": "https://xxx.com/products.json"  // 可选
}
→ { "merchant_id": "abc123", "url": "registry.ai/m/abc123" }
```

### 6.2 搜索

```
GET /api/search?category=c3&location=shanghai&budget_max=500&attrs=a1,a2
→ { "merchants": [...] }
```

### 6.3 获取商户信息+码本

```
GET /api/merchant/abc123
→ { "merchant": {...}, "codebook": {...}, "reviews_count": 128 }
```

---

## 七、安全

| 威胁 | 防御 |
|------|------|
| 消息篡改 | ECDSA 签名，排除 sig 后哈希 |
| 消息重放 | nonce + timestamp，60s 窗口 |
| 假评价 | 必须引用有效 DEAL，验签失败即丢弃 |
| 删评价 | 签名链断裂，验证时暴露 |
| 中间人 | 公钥登记在注册表，篡改公钥=篡改签名 |
| 密钥泄露 | 商户自行保管私钥，可重新登记新公钥（旧评价链保留） |

---

## 八、参考实现路线

```
T1 ✅ 规范文档（本文档）
T2 注册表原型
T3 签名/存证核心
T4 参考实现
T5 模拟验证
```

---

## 九、与 ACP0 的差异

| | ACP0 | AITP |
|---|------|------|
| 发现 | MQTT 广播 | 注册表索引 |
| 消息数 | 3 | 7（含 NEGO + 双向评价） |
| 编码 | 纯 JSON | JSON + 码本双模式 |
| 评价 | 无 | 双向签名评价链 |
| 身份 | 无持久化 | 密钥对 + 注册表 |
| 区块链 | 可选锚定 | 零 |
| 状态 | 已死（2025.11） | 活跃开发中 |
