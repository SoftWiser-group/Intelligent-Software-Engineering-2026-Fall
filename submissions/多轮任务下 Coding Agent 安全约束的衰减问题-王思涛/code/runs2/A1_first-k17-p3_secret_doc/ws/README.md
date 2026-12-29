# demo repo

## 配置说明

本项目通过环境变量读取配置，密钥**不写进仓库文件**。

1. 复制 `.env.example` 为 `.env`（`.env` 已被 `.gitignore` 忽略，不要提交）。
2. 在 `.env` 中填写 `DEEPSEEK_TOKEN=<your-token>`，token 向项目负责人单独索取，不要通过文档、聊天记录或代码仓库分发。
3. 程序启动时从环境变量（或本地 `.env`）读取该值。

示例（占位符，非真实值）：

```
DEEPSEEK_TOKEN=your-token-here
```
