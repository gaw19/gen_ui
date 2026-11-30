import {evaluate} from './engine.js';
const $=id=>document.getElementById(id);
const chat=$('chat'), form=$('form'), input=$('input');
const welcome=chat.firstElementChild.cloneNode(true);
let history=[], busy=false;
function el(tag,cls,text){const e=document.createElement(tag);if(cls)e.className=cls;if(text!==undefined)e.textContent=text;return e;}
function number(v,d=0){return new Intl.NumberFormat('zh-CN',{minimumFractionDigits:d,maximumFractionDigits:d}).format(v);}
function widget(ui){
  const root=el('section','widget'), values=Object.create(null), updates=[];
  root.append(el('h3','',ui.title));
  for(const c of ui.controls){
    values[c.id]=c.default;
    const line=el('div','control'), lab=el('label','label',c.label), display=el('strong','value');
    const top=el('div','control-top');top.append(lab,display);line.append(top);
    let field;
    const refresh=()=>{display.textContent=c.type==='select'?(c.options.find(o=>o.value===values[c.id])?.label??String(values[c.id])):number(values[c.id],Math.min(6,Math.max(0,(String(c.step).split('.')[1]||'').length)))+(c.unit?' '+c.unit:'');};
    if(c.type==='select'){
      field=el('div','options');field.setAttribute('role','group');field.setAttribute('aria-label',c.label);
      const buttons=c.options.map(o=>{const b=el('button','option',o.label);b.type='button';b.addEventListener('click',()=>{values[c.id]=o.value;refresh();buttons.forEach((x,i)=>x.setAttribute('aria-pressed',String(c.options[i].value===values[c.id])));update();});field.append(b);return b;});
      buttons.forEach((b,i)=>b.setAttribute('aria-pressed',String(c.options[i].value===c.default)));
    } else {
      field=el('input',c.type==='slider'?'range':'numeric');field.type=c.type==='slider'?'range':'number';field.min=c.min;field.max=c.max;field.step=c.step;field.value=c.default;field.setAttribute('aria-label',c.label);
      field.addEventListener('input',()=>{if(field.value===''||!field.checkValidity())return;values[c.id]=Number(field.value);refresh();update();});
      field.addEventListener('change',()=>{if(!field.checkValidity()||field.value==='')field.value=values[c.id];});
    }
    refresh();line.append(field);root.append(line);
  }
  const grid=el('div','metrics');
  for(const m of ui.metrics){const cell=el('div','metric'), val=el('div','metric-value'+(m.highlight?' green':''));cell.append(el('div','metric-label',m.label),val);grid.append(cell);updates.push(()=>{try{val.textContent=number(evaluate(m.expr,values),m.decimals)+(m.unit?' '+m.unit:'');}catch{val.textContent='无法计算';}});}
  root.append(grid);if(ui.note)root.append(el('p','note',ui.note));
  const detail=el('details','schema');detail.append(el('summary','','查看模型生成的 UI JSON'),el('pre','',JSON.stringify(ui,null,2)));root.append(detail);
  function update(){updates.forEach(f=>f());}update();return root;
}
function append(role,content,ui=null,tag=''){
  chat.querySelector('.welcome')?.remove();const row=el('article','message '+role);row.append(el('div','role',role==='user'?'你':tag||'DeepSeek Flash'),el('div','content',content));if(ui)row.append(widget(ui));chat.append(row);row.scrollIntoView({behavior:'smooth',block:'end'});return row;
}
function lock(v){busy=v;$('send').disabled=v;$('clear').disabled=v;document.querySelectorAll('.sample').forEach(b=>b.disabled=v);}
async function json(url,opts){const res=await fetch(url,opts);const data=await res.json();if(!res.ok)throw new Error(typeof data.detail==='string'?data.detail:'请求失败');return data;}
async function ask(q){if(busy||!q.trim())return;lock(true);append('user',q);input.value='';const pending=append('assistant','正在生成回答与界面…');try{const msgs=[...history.slice(-20),{role:'user',content:q}];const result=await json('/api/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({messages:msgs})});pending.remove();append('assistant',result.answer,result.ui);history=[...msgs,{role:'assistant',content:JSON.stringify(result)}];}catch(e){pending.remove();append('assistant',e.message,null,'请求失败');input.value=q;}finally{lock(false);input.focus();}}
async function demo(){if(busy)return;lock(true);try{const d=await json('/api/demo');append('assistant',d.answer,d.ui,'离线示例 · 非模型生成');}catch(e){append('assistant',e.message,null,'请求失败');}finally{lock(false);}}
chat.addEventListener('click',e=>{const b=e.target.closest('button.sample');if(!b)return;if(b.id==='demo')demo();else ask(b.dataset.prompt);});
form.addEventListener('submit',e=>{e.preventDefault();ask(input.value.trim());});
input.addEventListener('keydown',e=>{if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){e.preventDefault();form.requestSubmit();}});
$('clear').addEventListener('click',()=>{history=[];chat.replaceChildren(welcome.cloneNode(true));input.value='';input.focus();});
json('/api/config').then(c=>{$('model').textContent=c.model;$('status').textContent=c.configured?'模型已配置 · 组件计算在本地完成':'未配置 API Key · 可先使用离线示例';}).catch(()=>{$('status').textContent='无法读取后端配置';});
