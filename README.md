# Mini GenUI · DeepSeek Flash

最小可运行的生成式 ChatUI 原型：FastAPI + Pydantic + HTTPX + 原生 HTML/CSS/ES Modules。无数据库、无需 npm install、无需前端构建。模型按需生成声明式 JSON，客户端用可信组件及受限算术解释器渲染与联动，不执行模型生成的代码。

## 1. 本地启动

需要 Python 3.10+（推荐 3.11+）。在解压后的 `mini-genui` 目录执行：

```bash
python -m venv .venv
# macOS / Linux
source .venv/bin/activate
# Windows PowerShell 则执行： .\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

浏览器访问 http://127.0.0.1:8000 ，点击「离线体验 · 养老金测算」即可体验参数联动。此示例是明确标记的固定 JSON，不是实际模型生成。

在 Multica 工作区中，也可从仓库目录执行 `"$MULTICA_CLI_PATH" env start web`。服务由工作区管理，实际访问地址会由命令输出，并显示在工单的 Environments 栏；无需固定使用 8000 端口。停止时执行 `"$MULTICA_CLI_PATH" env stop web`。

### 启用真实模型

从 https://platform.deepseek.com/ 创建 API Key，停止正在运行的服务，在启动服务的同一终端中设置环境变量（不要将实际密钥写入源码、提交 Git 或发送给他人）：

macOS / Linux:

```bash
export DEEPSEEK_API_KEY='替换为自己的Key'
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Windows PowerShell:

```powershell
$env:DEEPSEEK_API_KEY = '替换为自己的Key'
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

默认模型 `deepseek-flash`，地址 `https://api.deepseek.com`。可通过 `DEEPSEEK_MODEL`、`DEEPSEEK_BASE_URL` 覆盖；自定义服务应支持 JSON Output 和 DeepSeek thinking 参数，否则需修改 `app.py`。环境变量只在后端读取。

## 2. 验证真实 GenUI

依次输入以下请求，观察是否生成适配问题的不同 UI；组件底部可展开查看原始结构（经服务端校验及默认字段补全）。

- 用交互表单测算个人养老金节税，年度缴费1.2万元、税率30%、25年，允许调整三项参数，不考虑投资收益和领取税费。
- 假设8卡服务器350万元，5年折旧，支持调整服务器价格、折旧年限、有效利用率和整机每秒输出Token数，计算每百万输出Token的折旧成本，不计电费。
- 生成等额本息贷款月供计算器，本金100万元，年利率3.5%，期限20年，允许调整参数，利率最小0.1%，不计手续费。
- 用一句话解释什么是生成式UI（应仅返回普通文本）。

## 3. 协议和代码结构

```
app.py                  FastAPI、模型请求、提示词和降级处理
schema.py               Pydantic 组件协议与公式验证
demo.json               离线示例
static/index.html       ChatUI
static/main.js          对话状态、组件渲染和状态联动
static/engine.js        受限公式解释器
static/style.css        界面样式
tests/test_app.py       API、校验、模拟模型调用测试
tests/engine.test.js    计算逻辑单元测试
```

`POST /api/chat` 请求：`{"messages":[{"role":"user","content":"生成交互测算"}]}`。
响应：`{"answer":"说明文字", "ui":null}` 或 `{"answer":"说明文字", "ui":{...}}`。
控件支持 slider、number、select；指标由数字、控件引用、二元运算表达式组成。例如：

```json
{"op":"div","args":[{"op":"mul","args":[{"ref":"amount"},{"ref":"rate"}]},100]}
```

支持 add/sub/mul/div/pow/min/max。每张卡独立维护浏览器状态；参数变更不会发送任何网络请求。无效 UI 降级为纯文本；空白、截断或无法解析的模型输出返回明确错误。无任意 JS 执行、HTML 注入或模型指定的外部 URL。

## 4. 本地测试

```bash
python -m unittest discover -s tests -v
# 可选：Node.js 20+，无需安装 npm 依赖
node --test tests/engine.test.js
```

交付时已通过 4 个 Python 测试、3 个 Node 测试和 JS 语法检查。模型测试使用模拟 HTTP 响应；未使用真实 API Key、未完成浏览器端到端自动化测试。

## 5. 范围与后续演进

- 第一版为非流式 JSON 返回；普通回答采用纯文本，暂无 Markdown 富文本、图表、文件上传、持久化、认证及会话共享。
- 交互参数仅保存在卡片本地，未自动注入后续对话上下文；新对话清除历史。
- 自定义轻量协议借鉴 A2UI 思路，但不兼容完整 A2UI 标准或 SDK。下一步可用 A2UI renderer 替换本地渲染器，添加 SSE 流式协议和工具调用。
- Schema 校验只保证结构与安全运算范围，不保证模型生成的业务公式正确。生产金融场景应通过已审计的后端计算工具返回权威结果，模型只选择工具和组织 UI。
- 仅限本地 PoC，不建议直接暴露公网：需要身份认证、访问限流、请求体限制、审计、数据分级与内容安全等生产控制。真实模型模式将对话内容发送给所配置的模型服务，不要输入敏感或行内数据。

## 参考

- DeepSeek Chat Completions: https://api-docs.deepseek.com/api/create-chat-completion/
- A2UI: https://github.com/a2ui-project/a2ui
