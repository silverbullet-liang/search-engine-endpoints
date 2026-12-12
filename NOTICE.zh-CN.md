# NOTICE

[English](NOTICE.md) · **简体中文** · [繁體中文](NOTICE.zh-TW.md) · [日本語](NOTICE.ja.md)

本文件不是法律意见，而是本仓库**自己给自己划的线**，以及划线依据的原始证据。你在使用本仓库任何内容前，应当自行评估所在地法律与目标站点条款。

---

## 1. 定性

本仓库记录的是**可公开观测的 HTTP 端点的事实**：路径、参数名、参数语义、响应结构。这类记录属于对公开接口行为的描述性研究，常用于互操作性分析、无障碍工具、搜索结果可访问性研究、以及安全研究中的攻击面梳理。

它**不是**：官方 SDK、官方 API 的替代、数据供应商、爬虫框架、自动化采集工具。

许可范围：本仓库的**文档与示例代码**以 MIT 发布（见 [LICENSE](LICENSE)）。文档所记录的搜索结果内容**不属于本仓库** —— 其权利归各来源方与各搜索引擎公司所有，本仓库不转售、不再分发这些内容。

## 2. 目标站点的明确意愿（原文）

### 2.1 `robots.txt`：四家对通配代理的规则

**四家的搜索端点，对 `User-agent: *` 全部处于禁止或受限状态。** 这是本仓库一切做法的前提。

| 站点 | `User-agent: *` 段 | 与本仓库记录端点的关系 |
|---|---|---|
| `www.bing.com` | `Disallow: /search`、`/images/async?`、`/images/search?`、`/th?`、`/api/` … | 覆盖全部搜索端点 |
| `www.baidu.com` | `Disallow: /` | 全站禁止 |
| `image.baidu.com` | `Disallow: /` | 全站禁止（对具名爬虫则为 `Allow: /`） |
| `www.so.com` | `Disallow: /s`、`/link`、`/brw` | 覆盖 Web 搜索 |
| `image.so.com` | `Disallow: /j?`、`/i?`、`/z?`、`/zv?`、`/zj?` | 覆盖图片接口 |
| `www.sogou.com` | `Disallow: /` | 全站禁止 |
| `pic.sogou.com` | 白名单：仅放行 6 个目录，其余 Disallow（含 `/napi`） | 覆盖图片接口 |

原文照录：

```
# www.bing.com
User-agent: *
Disallow: /search
Disallow: /images/async?
Disallow: /images/search?
Disallow: /th?
Disallow: /api/

# www.baidu.com / image.baidu.com
User-agent: *
Disallow: /

# www.so.com
User-agent: *
Disallow: /s
Disallow: /link
Disallow: /brw

# image.so.com
User-agent: *
Disallow: /j?
Disallow: /i?
Disallow: /z?
Disallow: /zv?
Disallow: /zj?

# www.sogou.com
User-agent: *
Disallow: /
```

#### 2.1.1 一个反直觉的事实

360 的 `image.so.com/j` 是四家里唯一能直接返回结构化图片数据的接口（单次 124 KB、38 个字段），而它恰好被 `Disallow: /j?` 点名禁止。

**技术可达与授权允许是两件事。** 本仓库记录前者，不以后者背书。

### 2.2 2026-11 增补的三家

三家均于 2026-11-13 实测。

**AnySearch —— 明确允许。**

```
# https://www.anysearch.com/robots.txt  (200)
User-Agent: *
Allow: /
Allow: /docs
Allow: /pricing
Disallow: /console$
Disallow: /console?
Disallow: /console/
```

通配代理 `Allow: /`，只关闭控制台。服务方同时开源了自己的客户端（`github.com/anysearch-ai/anysearch-skill`，Apache-2.0），其中写明匿名可访问与同一批端点。所以那一页记录的是**服务方自己公布的契约**，并逐条用真实响应验证。

**博查 AI —— 两面都合于本仓库的划线。**

```
# https://open.bochaai.com/robots.txt  (200)
User-agent: *
Allow: /
Disallow: /dashboard
Disallow: /login
Disallow: /api-keys
…                                    # 仅控制台路径
```

文档站允许抓取、只关闭账号控制台。`bocha.cn/robots.txt` 与 `api.bochaai.com/robots.txt` 都返回 404 —— 不存在 robots 文件。本仓库不绕过密钥：记录的是拒绝形态与契约形态，不提供绕过 `401` 的办法。

**轻搜 QingSearch —— 什么都没取。** 主机连 TCP 握手都没完成，页面、bundle、`robots.txt` 全部未取回。那一页不存在需要回答的条款问题，也不记录任何接口。

### 2.3 RSS 输出的版权声明

`/search?format=rss` 的响应体里带有这段文字（原文，未改动）：

> 版权所有 © 2026 Microsoft。保留所有权利。不得以任何方式或出于任何目的使用、复制或传输这些 XML 结果，除非出于个人的非商业用途在 RSS 聚合器中呈现必应结果。对这些结果的任何其他使用都需要获得 Microsoft Corporation 的明确书面许可。一经访问此网页或以任何方式使用这些结果，即表示您同意受上述限制的约束。

这条比 `robots.txt` 更严格：它限制的不只是"抓取"，而是**结果内容本身的使用、复制与传输**。所以：

- 本仓库**不分发任何搜索结果内容**。`samples/` 里的样本是裁剪后的结构示例，字段值已替换为 `example.com` / 占位串。
- 任何把 RSS 结果存库、再分发、喂给第三方、用于商业产品的做法，都需要自行取得 Microsoft 的书面许可 —— 本仓库不为这类用法提供支持。

### 2.4 服务条款

使用各家服务分别受其条款约束：Microsoft Services Agreement、百度用户协议、360 服务协议、搜狗服务协议，以及后来收录平台的同类条款。这类条款通常包含"禁止以自动化方式访问""禁止绕过技术措施""禁止给服务造成不合理负载"的条目。

本仓库**不逐条引录**条款正文 —— 条款会改版，引录容易过期失真。以各家官网当前版本为准。

## 3. 本仓库明确不做的事

以下行为**不在本仓库范围内**，文档中也不会给出做法：

1. **批量或持续性采集**搜索结果。
2. **绕过**任何人机验证、风控挑战或访问限制。文档中观察到的全部拒绝形态都在此列：`vcf.bing.com/bd/verify`、`status=bdvexc`、`wappass` 图形验证码、`qcaptcha`、`/antispider/`、`antiFlag`、`info:"forbid"`、博查的 `401`。
3. **伪造客户端指纹**（TLS/HTTP2 指纹、浏览器指纹）以改变服务端对待方式。
4. **轮换 IP / 代理池**以规避按来源的限额或封禁。
5. **再分发**搜索结果内容、图像、或其中的第三方链接集合。
6. 把端点用于**替代官方商业授权**的生产数据源。

第 2、3、4 条尤其重要：文档里"Web 搜索分页对外部客户端无效""图片接口返回 forbid"这类陈述是**结论**，不是待解决的障碍。本仓库不提供攻克它们的方法，也不在 issue 中讨论。

## 4. 读者应当知道的现实风险

- 端点无版本、无 SLA、随时变更。文档里每个数字都带实测日期，过期即失效。
- 服务端可能在不通知的情况下返回降级页或空响应，这类拒绝**看起来像成功**（HTTP 200）：见各家"拒绝形态"小节。
- 风控结论与出口 IP 强相关。同一份代码在不同网络下结果可能相反 —— 搜狗的拦截页会直接显示它看到的 IP。
- 依赖这些端点做产品，等于把可用性押在明确表示不欢迎自动化访问的第三方服务上。工程上这是负债，不是方案。

## 5. 商标

"Bing"、"必应"、"Microsoft" 是 Microsoft Corporation 的商标；"百度" 是北京百度网讯科技有限公司的商标；"360" 是三六零科技集团的商标；"搜狗" 是北京搜狗科技发展有限公司的商标；"博查"、"AnySearch"、"轻搜" 分别为其各自权利人的商标。

本仓库在**指称性**意义上使用这些名称（说明记录对象是什么），不使用任何 Logo，不暗示关联、赞助或背书。

## 6. 侵权处理

若权利人认为本仓库内容侵犯其权利，请开 issue 说明具体文件与理由，维护者会在核实后删除相关内容。

## 7. UAPI Pro Search 的 robots 口径

`https://uapis.cn/robots.txt` 对 `User-agent: *` 声明 `Disallow: /api/`，文档页则允许抓取。本仓库把 `/api/v1/search/*` 记录为**显式调用的公开接口**，不用于抓取站点内容；集成时须遵守其公平使用政策与访客积分限制。原文关键段：

```
User-agent: *
Allow: /
Allow: /api/llms.txt
Disallow: /api/
Disallow: /dashboard/
Disallow: /editor/
Disallow: /console/
```
