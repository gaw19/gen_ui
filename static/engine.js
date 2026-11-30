// Safe arithmetic interpreter: no eval, Function, DOM, or network access.
export function evaluate(expr, values, depth=0) {
  if(depth>12) throw new Error('Formula too deep');
  if(typeof expr==='number' && Number.isFinite(expr)) return expr;
  if(!expr || typeof expr!=='object') throw new Error('Invalid expression');
  if(Object.hasOwn(expr,'ref')) {
    if(!Object.hasOwn(values,expr.ref)||!Number.isFinite(values[expr.ref])) throw new Error('Invalid reference');
    return values[expr.ref];
  }
  if(!Array.isArray(expr.args)||expr.args.length!==2) throw new Error('Invalid arguments');
  const [a,b]=expr.args.map(x=>evaluate(x,values,depth+1));
  let v;
  switch(expr.op){
    case 'add': v=a+b; break; case 'sub': v=a-b; break;
    case 'mul': v=a*b; break; case 'div': v=a/b; break;
    case 'pow': v=Math.pow(a,b); break; case 'min': v=Math.min(a,b); break;
    case 'max': v=Math.max(a,b); break; default: throw new Error('Unsupported operation');
  }
  if(!Number.isFinite(v)) throw new Error('Non-finite result');
  return v;
}
