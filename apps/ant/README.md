# ANT 每日观察

## 启动

在仓库根目录运行 `python3 apps/ant/server.py`，然后打开 <http://127.0.0.1:8785>。服务启动即尝试更新，之后每 15 分钟更新一轮。浏览器关闭时，只要服务继续运行，后台仍会更新。页面每分钟读取一次快照。可用 `--port 9000` 修改端口，`--interval 1800` 设置更新间隔（最少 60 秒），`--state /path/to/snapshot.json` 指定快照文件，`--once` 更新一次后退出。

快照默认保存在 `~/.cache/ant-research/snapshot.json`，网页和服务仅绑定本机回环地址。按 `Ctrl-C` 停止服务。

## 数据与限制

SEC 披露、财务和持股数据优先使用在线来源。请求失败时沿用上次成功数据，首次同步失败时使用 `seed.json` 中的历史资料。Hacker News 讨论通过 Algolia 自动检索。价格图表由 TradingView 组件更新，行情可能延迟，页面另附 Stock Analysis 链接。

SEC 要求声明式 User-Agent（形如「机构名 + 联系邮箱」），否则三个 SEC 源会被拒绝（HTTP 403），页面只能显示种子数据。默认 UA 用 RFC 2606 保留域占位；自己长期跑请设成自己的联系邮箱：

```bash
ANT_SEC_USER_AGENT="你的名字 你的邮箱" python3 apps/ant/server.py
```

页面每个数据源都标注 `live` / `stale` / `seed` / `unavailable` 四种状态；403 会在状态说明里直接写明是 User-Agent 问题，不会静默降级。
