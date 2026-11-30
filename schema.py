from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, model_validator
import math

class Strict(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True, allow_inf_nan=False)

class Option(Strict):
    label: str = Field(min_length=1, max_length=80)
    value: float = Field(ge=-1e15, le=1e15)

class Control(Strict):
    id: str = Field(pattern=r'^[a-zA-Z][a-zA-Z0-9_]{0,31}$')
    label: str = Field(min_length=1, max_length=80)
    type: Literal['slider','number','select']
    default: float = Field(ge=-1e15, le=1e15)
    min: float | None = None
    max: float | None = None
    step: float | None = None
    options: list[Option] = Field(default_factory=list, max_length=20)
    unit: str = Field(default='', max_length=16)
    @model_validator(mode='after')
    def valid(self):
        if self.type == 'select':
            vals = [o.value for o in self.options]
            if not vals or len(set(vals)) != len(vals) or self.default not in vals or any(x is not None for x in (self.min,self.max,self.step)):
                raise ValueError('invalid select options')
        else:
            if self.options or self.min is None or self.max is None or self.step is None or not (-1e15 <= self.min < self.max <= 1e15) or not (0 < self.step <= self.max-self.min) or not self.min <= self.default <= self.max:
                raise ValueError('invalid numeric bounds')
            n = (self.default-self.min)/self.step
            if not math.isclose(n, round(n), rel_tol=0, abs_tol=1e-7):
                raise ValueError('default must align to step')
        return self

class Metric(Strict):
    label: str = Field(min_length=1, max_length=80)
    expr: float | dict
    unit: str = Field(default='', max_length=16)
    decimals: int = Field(default=2, ge=0, le=6)
    highlight: bool = False

OPS = {'add','sub','mul','div','pow','min','max'}
def validate_expr(expr, ids, depth=0):
    if depth > 12: raise ValueError('formula too deep')
    if type(expr) in (float,int) and abs(expr)<=1e15 and math.isfinite(expr): return
    if isinstance(expr,dict):
        if set(expr)=={'ref'} and isinstance(expr['ref'],str) and expr['ref'] in ids: return
        if set(expr)=={'op','args'} and isinstance(expr['op'],str) and expr['op'] in OPS and isinstance(expr['args'],list) and len(expr['args'])==2:
            for arg in expr['args']: validate_expr(arg,ids,depth+1)
            return
    raise ValueError('invalid formula or reference')

class Widget(Strict):
    title: str = Field(min_length=1, max_length=100)
    controls: list[Control] = Field(min_length=1, max_length=8)
    metrics: list[Metric] = Field(min_length=1, max_length=8)
    note: str = Field(default='', max_length=1000)
    @model_validator(mode='after')
    def valid(self):
        ids = {c.id for c in self.controls}
        if len(ids)!=len(self.controls): raise ValueError('duplicate control ID')
        for m in self.metrics: validate_expr(m.expr,ids)
        return self

class Answer(Strict):
    answer: str = Field(min_length=1,max_length=16000)
    ui: Widget | None = None

class Message(Strict):
    role: Literal['user','assistant']
    content: str = Field(min_length=1,max_length=40000)

class ChatRequest(Strict):
    messages: list[Message] = Field(min_length=1,max_length=21)
    @model_validator(mode='after')
    def valid(self):
        if self.messages[-1].role!='user': raise ValueError('last message must be user')
        return self
