import json, logging, os
from pathlib import Path
import httpx
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import ValidationError
from schema import Answer, ChatRequest

ROOT = Path(__file__).resolve().parent
DEMO = Answer.model_validate_json((ROOT/'demo.json').read_text(encoding='utf-8'))
PROMPT = '''你是一个具有生成式UI能力的中文助手。必须返回单个 JSON 对象，不要使用 Markdown 代码围栏。普通问答返回 {"answer":"自然语言回答", "ui":null}。仅在用户有明确的测算、参数调整、方案比较需求，且可由确定性算术完成时生成 ui。不要为了展示UI而收集不必要的信息。不要编造用户缺失的关键业务数据；示例参数必须说明是假设，金融模型必须写明口径和限制。
ui 的 controls 支持 slider、number、select；每个控件 id 唯一且仅用英文字母开头和字母数字下划线。数值控件必须包含 min/max/step/default，default 与步长对齐；select 必须包含 options 数组（label/value），default 为选项之一，禁止为 select 设置数值范围。所有数值必须有限。metrics 使用 expr 表达式树：数字常量、{"ref":"控件id"}，或 {"op":"add|sub|mul|div|pow|min|max", "args":[表达式,表达式]}。只能引用 controls 中存在的 ID；禁止引用其他 metric、任意代码、字符串公式、HTML、URL 或外部资源。百分数的单位和换算要一致。最多8个控件、8个指标，表达式深度最多12。无法安全表达时 ui=null。answer 和 note 都是纯文本，回答中的固定数值不应与可变参数混淆。请用合理默认值，并解释计算口径。下面是一个完整 JSON 示例，仅为结构参考，必须根据当前问题生成内容，不要机械复用养老金示例：\n''' + DEMO.model_dump_json(exclude_none=True)

app = FastAPI(title='Mini GenUI')
app.mount('/static', StaticFiles(directory=ROOT/'static'), name='static')

@app.get('/')
async def home(): return FileResponse(ROOT/'static'/'index.html')

@app.get('/api/demo', response_model=Answer)
async def demo(): return DEMO

@app.get('/api/config')
async def config(): return {'configured':bool(os.environ.get('DEEPSEEK_API_KEY')), 'model':os.getenv('DEEPSEEK_MODEL','deepseek-flash')}

@app.post('/api/chat', response_model=Answer)
async def chat(req: ChatRequest):
    key = os.getenv('DEEPSEEK_API_KEY')
    if not key: raise HTTPException(503,'未配置 DEEPSEEK_API_KEY。可先使用离线演示。')
    body = {'model':os.getenv('DEEPSEEK_MODEL','deepseek-flash'), 'messages':[{'role':'system','content':PROMPT}]+[m.model_dump() for m in req.messages], 'response_format':{'type':'json_object'}, 'thinking':{'type':'disabled'}, 'max_tokens':4096,'stream':False}
    try:
        async with httpx.AsyncClient(timeout=90) as client:
            res = await client.post(os.getenv('DEEPSEEK_BASE_URL','https://api.deepseek.com').rstrip('/')+'/chat/completions',headers={'Authorization':f'Bearer {key}'},json=body)
            res.raise_for_status()
        choice=res.json()['choices'][0]
        if choice.get('finish_reason')!='stop': raise ValueError('incomplete output')
        raw=json.loads(choice['message']['content'])
        try: return Answer.model_validate(raw)
        except ValidationError:
            logging.warning('Invalid model UI; text-only fallback')
            if isinstance(raw,dict) and isinstance(raw.get('answer'),str) and raw['answer'].strip():
                return Answer(answer=raw['answer'][:15500]+'\n\n（交互组件未通过结构校验，已降级为纯文本。）')
            raise ValueError('invalid model answer')
    except httpx.HTTPStatusError as exc:
        raise HTTPException(502,f'模型服务返回 HTTP {exc.response.status_code}，请检查密钥、余额及模型配置。') from None
    except httpx.RequestError:
        raise HTTPException(502,'无法连接模型服务或请求超时。') from None
    except (ValueError,KeyError,IndexError,TypeError):
        raise HTTPException(502,'模型返回空白、不完整或无效 JSON，请重试。') from None
