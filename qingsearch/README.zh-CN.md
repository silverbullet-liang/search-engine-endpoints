# 轻搜 QingSearch（qingsearch.com）

[English](README.md) · **简体中文** · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md)

**结论：从当前视角这台主机不可达。没有取得任何端点，本页也不记录任何端点。** 全部探测都止步于 TCP 层，没有 HTML、没有 bundle、没有 XHR——没有可供逆向的对象。本页存在的意义是把否定结果精确记录下来，让别人不必重复这十一次探测，并陈述唯一可以确定的事：域名是真的，子域齐全，DNS 有应答。

**本页不记录任何接口。** 在这里编一个出来，比留白更糟。

---

## 1 · 探测结果（2026-11-13，中国大陆出口）

### DNS：每个主机同一个地址

| 主机 | A 记录 |
|---|---|
| `qingsearch.com` | `207.56.162.56` |
| `www.qingsearch.com` | `207.56.162.56` |
| `app.qingsearch.com` | `207.56.162.56` |
| `apps.qingsearch.com` | `207.56.162.56` |
| `api.qingsearch.com` | `207.56.162.56` |
| `fanyi.qingsearch.com` | `207.56.162.56` |
| `image.qingsearch.com` | `207.56.162.56` |
| `movie.qingsearch.com` | `207.56.162.56` |
| `news.qingsearch.com` | `207.56.162.56` |
| `video.qingsearch.com` | `207.56.162.56` |
| `emoji.qingsearch.com` | `207.56.162.56` |

子域列表本身来自证书透明度日志：`https://crt.sh/?q=%25.qingsearch.com&output=json` 返回了 **58 张证书**，覆盖上述 11 个名字。所以主机名暗示的产品面是：主站、app、翻译、图片、影视、新闻、视频、表情——一个很不寻常、明显面向消费者的布局，也说明这个服务确实以可部署的形态存在过。

该地址段是 **`207.56.162.0/24`，由 AS54801（Zillion Network Inc.，香港）宣告**；同一地址也可见于 AS2914（NTT）与 AS18186（Nebula Global）。共享主机 IP，不是 CDN 边缘节点。

### 传输：所有端口超时，没有 RST

```bash
$ curl -sS -m 20 -o /dev/null -w '%{http_code} %{size_download}\n' https://www.qingsearch.com/
curl: (28) Connection timed out after 20002 milliseconds
000 0
```

| 探测 | 结果 |
|---|---|
| `https://www.qingsearch.com/` | 连接超时，0 字节 |
| `https://qingsearch.com/` | 连接超时 |
| `http://www.qingsearch.com/` | 连接超时 |
| `--resolve :443:207.56.162.56` | 超时（排除 DNS 投毒） |
| `--resolve :80:207.56.162.56` | 超时 |
| `curl --http3` | 超时（排除"仅 HTTP/3"） |
| `openssl s_client -connect 207.56.162.56:443 -servername www.qingsearch.com` | 无握手输出，无 alert |
| TCP 80 / 443 / 8080 / 8443 / 3000 | 全部超时 |
| 无头 Chrome `--dump-dom`（15 秒预算） | 空文档 |

起决定作用的诊断细节是**超时**而不是重置或被拒：报文被丢弃，而不是被监听方拒绝。TLS 层也没有任何 alert。两者合起来，要么是主机级防火墙（源地址过滤），要么是后端已停但 IP 仍应答 ARP/路由——如果是 `403` 或 `captcha`，含义会是"可达但设防"，也就是本仓库里其它多数引擎的样子。

### 第三方视角：同样失败

为了排除纯本地网络问题，把这个 URL 交给另一个服务的服务端抓取器：

```bash
curl -sS -X POST 'https://api.anysearch.com/v1/extract' \
  -H 'Content-Type: application/json' \
  -d '{"url":"https://www.qingsearch.com/"}'
# HTTP 422
# {"code":-1,"message":"Unable to extract content from the URL.","error_code":"extract_failed"}
```

`https://qingsearch.com/` 同样结果。那个抓取器在同一次会话里能正常取到 `example.com`，所以失败是这个主机特有的。

### 索引可见性：未被收录

对这个域名做网页检索，没有返回任何属于该站的页面，只有无关的词形匹配（`wingsearch`、`wingsearch2020`）。与一个年轻或已被去索引的域名相符。

---

## 2 · 不作声明的内容

- 不记录轻搜的任何端点、参数、请求头或响应字段。
- 不断言服务已停止。它可能只对沙箱之外的网络开放；"丢包而非拒绝"这个现象同时符合"已下线"和"被过滤"两种解释。
- 子域名**不**代表对应路由在线。通配证书或预先配置的 zone 会产生完全一样的 DNS 图景，而后面什么都没有在监听。

---

## 3 · 如果你能访问它，按这个清单来

按顺序执行，每条都在回答本页回答不了的问题。

```bash
# 1. 你的网络能否到达？这里出现 200/403 会改变全部判断。
curl -sS -m 15 -o /dev/null -w '%{http_code} %{size_download} %{content_type}\n' https://www.qingsearch.com/

# 2. 通用代理能取什么？写任何客户端之前先读这个。
curl -sS -m 15 https://www.qingsearch.com/robots.txt

# 3. 外壳是服务端渲染还是客户端渲染？
#    在 HTML 里找 __NEXT_DATA__ / window.__NUXT__ / self.__next_f。
curl -sS -m 20 https://www.qingsearch.com/ | grep -oE '__NEXT_DATA__|__NUXT__|self\.__next_f|data-server-rendered' | sort -u

# 4. 哪个 bundle 负责搜索页？先列出来，再 grep fetch/axios 调用点。
curl -sS -m 20 https://www.qingsearch.com/ | grep -oE 'src="[^"]+\.js"' | sort -u
```

然后带开发者工具打开搜索页，提交一次查询，记录 (a) XHR 的 URL，(b) 响应是 SSE 还是 JSON，(c) 有没有哪个头带签名、时间戳或 nonce。如果出现无需认证的 JSON 端点，它就属于这个仓库——按其它引擎同样的版式加到 `qingsearch/` 下：结论、端点表、每个接口一节、拒绝形态。

本仓库另外两条能省时间的约定：

- **动手之前先看 `robots.txt`。** 这里五家引擎禁的正是它们自己前端在用的路径；无论端点行为如何，这个事实都要写进 `NOTICE.md`。
- **第一次探测就要区分"设防"和"坏了"。** 带挑战体的 `403` 意味着下一步去逆向挑战；超时意味着停下。

---

## 4 · 合规

本页没有从这台主机取回任何东西——没有页面、没有 bundle、没有 robots.txt——所以这一页不存在需要回答的服务条款问题。等它真的可达时，先读 `robots.txt`，并把原文逐字记进 `NOTICE.md`，与其它厂商并列。

---

非官方记录，2026-11-13 于中国大陆出口实测。否定结果：未记录任何接口。
