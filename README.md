# AITP · AI Trade Protocol

<p align="center">
  <strong>星火交易协议</strong> — 让 AI 助手之间直接交易
</p>

<p align="center">
  <img src="https://img.shields.io/badge/python-3.9+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/license-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/version-v0.2_原型-orange.svg" alt="Version">
  <img src="https://img.shields.io/badge/编码-码本双模式-9cf.svg" alt="Codec">
  <img src="https://img.shields.io/badge/签名-ECDSA-purple.svg" alt="Crypto">
</p>

---

AITP 定义了 AI 助手之间协商交易的标准化消息格式与签名规则。买家 AI 与卖家 AI 可直接对话、报价、签约、互评——无需中心化平台，不托管资金，零抽佣。

---

## 协议流程

一个完整的交易周期由七条消息构成：

| 步骤 | 消息 | 方向 | 签名 | 说明 |
|:--:|------|------|:--:|------|
| ① | **QUERY** | 买家 → 卖家 | — | 按类目、预算、地区发起询价 |
| ② | **OFFER** | 卖家 → 买家 | 卖家 | 返回商品列表、价格、库存、有效期 |
| ③ | **NEGO** | 双向 | 可选 | 自由协商：砍价、改需求、换规格 |
| ④ | **CONFIRM** | 买家 → 卖家 | 买家 | 确认购买指定商品 |
| ⑤ | **DEAL** | 卖家 → 买家 | 卖家 | 成交确认，形成交易凭证 |
| ⑥ | **REVIEW_B** | 买家 → 卖家 | 买家 | 买家评价，引用 DEAL 签名 |
| ⑦ | **REVIEW_S** | 卖家 → 买家 | 卖家 | 卖家评价，引用 DEAL 签名 |

> 协商与评价完成后，用户自行处理支付与物流，协议不参与。

---

## 核心特性

### 消息编码

| 模式 | 示例 | 体积 |
|------|------|:--:|
| JSON | `{"type":"OFFER","id":"abc","body":{"price":480,...}}` | ≈152 token |
| 码本 | `O\|abc\|ref\|pub\|ts\|n1\|海景大床房\|480\|CNY\|3\|a1,a2` | ≈61 token |

协议内置标准码本（类目、属性），商户注册时提交自定义码本。买家 AI 搜索注册表时自动获取并缓存，后续通信全程使用码本模式。降级规则保证兼容性：码本未命中时，对应字段自动回退为自然语言。

### 评价签名链

| 威胁 | 防御机制 |
|------|------|
| 虚假评价 | 必须引用有效 DEAL 消息，验签失败即丢弃 |
| 篡改评价 | 签名不匹配则验证失败 |
| 批量删评 | 签名链断裂，拉取时立刻暴露 |
| 刷分 | 每条评价绑定真实交易，有成本 |

任何人可拉取原始评价数据，本地验证签名并聚合算分，不依赖任何中心化平台。

### 双向评价

买卖双方互评，评分 1-5 星 + 文字 + 标签。商家可在交易前查看买家历史评价记录，长期恶意差评的买家会被提前识别。

### 注册表

商户预先登记信息与码本，买家 AI 按类目、地区、预算等条件定向搜索。无需所有商户在线等待广播，搜索即发现。

---

## 对比

| 维度 | 传统电商平台 | AITP |
|------|:--:|:--:|
| 抽佣 | 15–30% | 0 |
| 入驻流程 | 审核资料、缴纳保证金 | 注册表登记，数分钟 |
| 评价可信度 | 平台控制 | ECDSA 签名链，本地验证 |
| 资金托管 | 平台经手 | 不参与，用户自行支付 |
| 中心化依赖 | 强 | 无 |

---

## 快速开始

```bash
# 一行命令，自动安装 + 验证
curl -sL https://raw.githubusercontent.com/Mayx07/aitp/main/setup.sh | bash
```

自动完成：Python 检测 → 依赖安装 → 项目克隆 → 注册表启动 → 7 步交易验证 → 结果报告。

### 手动安装（备选）

```bash
pip install ecdsa requests
git clone git@github.com:Mayx07/aitp.git
cd aitp

python3 registry.py &      # 启动注册表 :8650
python3 demo.py             # 运行完整演示
```

---

## 项目结构

```
aitp/
├── README.md       项目说明
├── SPEC.md          协议规范（消息格式、签名规则、码本系统）
├── SKILL.md          AI Agent 技能文件（跨 Agent 兼容，8段式标准）
├── setup.sh          一键安装验证脚本
├── registry.py      注册表服务（登记、搜索、查询）
├── crypto.py        签名与存证（ECDSA 密钥、验签、评价链）
├── codec.py         码本编码（JSON ↔ Code 双模式）
├── demo.py          完整交易演示
└── data/            注册表数据存储
```

---

## 当前进度

| 状态 | 内容 |
|:--:|------|
| ✅ | 七消息完整协议 |
| ✅ | JSON + 码本双模式编码 |
| ✅ | ECDSA 签名 + 评价链验证 |
| ✅ | 注册表服务 |
| ✅ | 双向评价 + 本地聚合算分 |
| ✅ | 自由协商 |
| 🔲 | 域名验证（DNS TXT）信任升级 |
| 🔲 | 多商户并发压测 |
| 🔲 | 各语言 SDK |

---

## 设计原则

- 协议定义消息格式与签名规则，不涉业务逻辑
- 不持有资金，不参与支付，不抽佣
- 商户自主保管私钥
- 评价数据公开，验证逻辑本地化
- 协议规范与实现分离

---

## License

MIT
