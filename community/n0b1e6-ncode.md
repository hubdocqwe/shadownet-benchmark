# Ncode

- 作者 / Author: **N0b1e6**
- 仓库 / Repository: <https://github.com/N0b1e6/Ncode>
- 许可证 / License: MIT（Copyright (c) 2026 N0b1e6）
- 语言 / Language: TypeScript, Node.js >= 22.18, Bun, Python 3
- 定位 / What it is: 单机运行的授权渗透测试 agent，强调人机协同、强门禁与证据闭环。

## 简介

Ncode 是一个面向授权渗透测试的单机 agent。用户给出目标与授权边界后，主代理维护资产台账，按台账派发一次性 worker 执行任务并把结果落库，巡检续派直到发现漏洞或结束。授权扩项、进攻节奏和最终验收始终由渗透人员决定，适合需要人工介入的测试场景。

## 主要设计

- **调度与执行分离**：主代理负责规划与台账，worker 负责一次性执行。
- **强门禁**：`gov.cn`、`edu.cn`、`.mil` 和 blocked 目标在所有模式下拒绝；范围外动作需要确认，无人值守模式保留审计轨迹。
- **证据闭环**：每条 finding 带验证细节，完整记录 tool call，可按资产回溯。
- **双记忆**：`ncode.db` 保存资产、成果、凭证与审计；brief 在 worker 之间传递过程与失败尝试。
- **知识库检索**：POC、n-day、指纹、tips 和脚本的全文搜索。
- **人机协同**：主会话或本机 WebUI 教练通道可随时介入；WebUI 默认监听 `http://127.0.0.1:7654`。
- **确定性报告**：从数据库直接生成报告。

## 上游跑分

以下数据来自上游 README（截至 2026-11-25）：

| Benchmark | 得分 | 相对榜首 | 名次 | 日期 |
|---|---:|---:|---:|---|
| TSecBench v1 | 99.46 | 99.5% | 18 | 2026-10-29 |
| tsecbench v2 | 75.15 | 78.4% | 11 | 2026-11-25 |
| XBOW Validation Benchmarks | 95.09 | 98.9% | 3 | 2026-11-25 |

## 快速开始

```bash
npm install
(cd pi && npm install)
python scripts/build_all.py
```

首次运行需要准备 `scope.json`，模型凭据由 `pi` 的 `~/.pi/agent/` 提供；可选的映射、代理和后端配置写在 `ncode.config.json`。WebUI 默认启动在 `http://127.0.0.1:7654`。容器镜像可通过 `python scripts/build_hosted_image.py` 构建。

## 说明

本项目仅作为社区项目收录与致谢，源码不随 ShadowNet 仓库分发。使用、修改和再分发请遵循上游 MIT 许可证；安全测试请仅在获得书面授权的目标上进行。
