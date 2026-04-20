# Email MCP Setup

当前项目选择的邮件 MCP 是 `simple-email-mcp`，原因很直接：

1. 它是 Python 包，当前这台机器不需要额外安装 `node/npm`
2. 它支持通用 `IMAP/SMTP`
3. 适合网易邮箱这类标准邮件服务

## 已完成

- 已在项目虚拟环境中安装 `simple-email-mcp`
- 已提供网易邮箱模板：`simple-email-mcp.accounts.example.json`

## 你需要补充的信息

要把网易邮箱真正接进来，还需要：

1. 网易邮箱地址
2. 客户端授权码

仅仅在网页中登录网易邮箱，不足以让 MCP 或 SMTP 直接代发邮件。

## 配置步骤

1. 复制 `simple-email-mcp.accounts.example.json` 为你自己的 `accounts.json`
2. 填入邮箱地址和授权码
3. 把对应路径接入 MCP 客户端配置
4. 重启客户端，让 MCP 生效

## Windows 下的配置示意

如果你的 MCP 客户端支持类似 Claude/Codex Desktop 的 JSON 配置，可以使用：

```json
{
  "mcpServers": {
    "email": {
      "command": "D:/UserFiles/Desktop/项目1：微调/.venv/Scripts/simple-email-mcp.exe",
      "env": {
        "ACCOUNTS_FILE": "D:/UserFiles/Desktop/项目1：微调/configs/mcp/accounts.json"
      }
    }
  }
}
```

## 网易邮箱常见设置

如果你使用的是：

- `@163.com`，通常是 `imap.163.com` 和 `smtp.163.com`
- `@126.com`，通常是 `imap.126.com` 和 `smtp.126.com`
- `@yeah.net`，通常是 `imap.yeah.net` 和 `smtp.yeah.net`

端口通常使用：

- IMAP: `993`
- SMTP SSL: `465`
- 或 SMTP STARTTLS: `587`

如果你的网易邮箱后台显示的设置与此不同，以后台显示为准。
