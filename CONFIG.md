# API Key 配置指南

## 快速开始

### 步骤 1: 创建配置文件

项目已经自动创建了 `.env` 文件。如果没有，可以手动创建：

```bash
# Windows PowerShell
Copy-Item .env.example .env

# Linux/Mac
cp .env.example .env
```

### 步骤 2: 编辑 .env 文件

使用你喜欢的文本编辑器打开 `.env` 文件：

```bash
# Windows
notepad .env
# 或使用 VS Code
code .env

# Linux/Mac
nano .env
# 或
code .env
```

### 步骤 3: 填入 API Key

在 `.env` 文件中，将 `your_anthropic_api_key_here` 或 `your_openai_api_key_here` 替换为你的实际 API Key：

```env
# Anthropic Claude API Key
ANTHROPIC_API_KEY=sk-ant-api03-xxxxxxxxxxxxx

# OpenAI GPT API Key
OPENAI_API_KEY=sk-xxxxxxxxxxxxx
```

**重要提示**：
- 至少需要配置一个 API Key（Anthropic 或 OpenAI）
- 不要删除 `=` 号
- 不要在 API Key 前后添加引号
- 保存文件后，重启 Gateway 才能生效

## 获取 API Key

### Anthropic Claude API Key

1. 访问 https://console.anthropic.com/
2. 注册或登录账户
3. 进入 "API Keys" 页面
4. 点击 "Create Key" 创建新的 API Key
5. 复制 API Key（格式类似：`sk-ant-api03-...`）

### OpenAI GPT API Key

1. 访问 https://platform.openai.com/api-keys
2. 注册或登录账户
3. 点击 "Create new secret key"
4. 复制 API Key（格式类似：`sk-...`）

## 验证配置

启动 Gateway 后，如果看到以下消息，说明配置成功：

```
Starting Gateway on 127.0.0.1:18789
```

如果看到以下警告，说明 API Key 未配置（将使用模拟模式）：

```
ANTHROPIC_API_KEY not set, using simulator
OPENAI_API_KEY not set, using simulator
```

## 使用环境变量（可选）

除了使用 `.env` 文件，你也可以直接在系统环境变量中设置：

### Windows PowerShell

```powershell
# 临时设置（当前会话有效）
$env:ANTHROPIC_API_KEY="sk-ant-api03-xxxxxxxxxxxxx"
$env:OPENAI_API_KEY="sk-xxxxxxxxxxxxx"

# 永久设置（需要管理员权限）
[System.Environment]::SetEnvironmentVariable("ANTHROPIC_API_KEY", "sk-ant-api03-xxxxxxxxxxxxx", "User")
```

### Linux/Mac

```bash
# 临时设置（当前会话有效）
export ANTHROPIC_API_KEY="sk-ant-api03-xxxxxxxxxxxxx"
export OPENAI_API_KEY="sk-xxxxxxxxxxxxx"

# 永久设置（添加到 ~/.bashrc 或 ~/.zshrc）
echo 'export ANTHROPIC_API_KEY="sk-ant-api03-xxxxxxxxxxxxx"' >> ~/.bashrc
source ~/.bashrc
```

## 故障排除

### 问题 1: API Key 不生效

**解决方案**：
1. 检查 `.env` 文件是否在项目根目录
2. 确认 API Key 格式正确（没有多余的空格或引号）
3. 重启 Gateway 服务

### 问题 2: 仍然显示 "using simulator"

**解决方案**：
1. 检查 `.env` 文件中的变量名是否正确：
   - `ANTHROPIC_API_KEY`（不是 `ANTHROPIC_KEY`）
   - `OPENAI_API_KEY`（不是 `OPENAI_KEY`）
2. 确认 API Key 值已正确填入
3. 检查是否有拼写错误

### 问题 3: API 调用失败

**解决方案**：
1. 确认 API Key 有效且未过期
2. 检查账户余额（某些 API 需要付费）
3. 查看 Gateway 日志中的详细错误信息

## 安全提示

⚠️ **重要安全提示**：

1. **永远不要**将 `.env` 文件提交到 Git 仓库
2. **不要**在公共场合分享你的 API Key
3. 如果 API Key 泄露，立即在对应平台撤销并重新生成
4. `.env` 文件已添加到 `.gitignore`，不会被意外提交

## 示例配置

### 仅使用 Anthropic Claude

```env
ANTHROPIC_API_KEY=sk-ant-api03-xxxxxxxxxxxxx
# OPENAI_API_KEY=your_openai_api_key_here
```

### 仅使用 OpenAI GPT

```env
# ANTHROPIC_API_KEY=your_anthropic_api_key_here
OPENAI_API_KEY=sk-xxxxxxxxxxxxx
```

### 同时使用两个 API

```env
ANTHROPIC_API_KEY=sk-ant-api03-xxxxxxxxxxxxx
OPENAI_API_KEY=sk-xxxxxxxxxxxxx
```

当同时配置两个 API Key 时，系统会根据模型名称自动选择对应的 API。

