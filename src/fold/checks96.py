"""Restricted single-function examples. Run exclusively in a bounded, disposable worker."""
import ast
import builtins
import json
import math
import sys

CALLS = {name:getattr(builtins,name) for name in
         'abs all any bool dict enumerate float int len list max min range reversed round sorted str sum tuple zip'.split()}
TYPES = {'int','bool','str','list','float','tuple','dict'}
NODES = (ast.Module,ast.FunctionDef,ast.arguments,ast.arg,ast.Name,ast.Load,ast.Store,
         ast.Return,ast.Assign,ast.AugAssign,ast.If,ast.IfExp,ast.For,ast.Break,ast.Continue,
         ast.Compare,ast.Eq,ast.NotEq,ast.Gt,ast.GtE,ast.Lt,ast.LtE,ast.In,ast.NotIn,ast.Is,ast.IsNot,
         ast.Constant,ast.Call,ast.Subscript,ast.Slice,ast.Tuple,ast.List,ast.Dict,
         ast.BinOp,ast.Add,ast.Sub,ast.Mult,ast.Div,ast.FloorDiv,ast.Mod,
         ast.UnaryOp,ast.USub,ast.UAdd,ast.Not,ast.BoolOp,ast.And,ast.Or,
         ast.ListComp,ast.GeneratorExp,ast.comprehension,ast.Expr,ast.Pass)


def require(ok):
    if not ok:
        raise ValueError('unsupported')


def value_ok(v,depth=0):
    if depth>6:
        return False
    if type(v) in (list,tuple):
        return len(v)<=80 and all(value_ok(i,depth+1) for i in v)
    if type(v) is dict:
        return len(v)<=50 and all(type(k) is str and value_ok(k) and value_ok(i,depth+1) for k,i in v.items())
    if type(v) is int:
        return v.bit_length()<=80
    if type(v) is float:
        return math.isfinite(v)
    if type(v) is str:
        return len(v)<=320
    return v is None or type(v) is bool


def examples(text):
    require(type(text) is str and 0<len(text)<=1600)
    items=[]
    name=None
    for line in text.strip().splitlines():
        line=line.strip()
        if not line:
            continue
        require(len(line)<=320 and len(items)<12)
        node=ast.parse(line,mode='eval').body
        require(isinstance(node,ast.Compare) and len(node.ops)==1 and isinstance(node.ops[0],ast.Eq))
        call=node.left
        require(isinstance(call,ast.Call) and isinstance(call.func,ast.Name) and not call.keywords)
        name=name or call.func.id
        require(name==call.func.id and not name.startswith('__'))
        args=[ast.literal_eval(a) for a in call.args]
        expected=ast.literal_eval(node.comparators[0])
        require(value_ok(args) and value_ok(expected))
        items.append((args,expected))
    require(items)
    return name,items


def function(code,name,deps=()):
    tree=ast.parse(code)
    require(len(tree.body)==1 and isinstance(tree.body[0],ast.FunctionDef))
    fn=tree.body[0]
    require(fn.name==name and not fn.decorator_list and not getattr(fn,'type_params',[]))
    require(not fn.args.vararg and not fn.args.kwarg and not fn.args.kwonlyargs)
    for arg in [*fn.args.args,*fn.args.posonlyargs]:
        require(not arg.arg.startswith('__') and arg.arg not in CALLS and arg.arg not in deps)
    used=set()
    for annotation in [fn.returns]+[a.annotation for a in [*fn.args.args,*fn.args.posonlyargs]]:
        require(annotation is None or isinstance(annotation,ast.Name) and annotation.id in TYPES)
    for default in fn.args.defaults:
        require(isinstance(default,ast.Constant) and value_ok(default.value))
    for i,n in enumerate(ast.walk(tree)):
        require(i<480 and type(n) in NODES)
        if isinstance(n,ast.FunctionDef):
            require(n is fn)
        if isinstance(n,ast.Constant):
            require(value_ok(n.value))
        if isinstance(n,ast.Name):
            require(not n.id.startswith('__') and (not isinstance(n.ctx,ast.Store) or (n.id not in CALLS and n.id not in deps)))
        if isinstance(n,ast.Call):
            require(isinstance(n.func,ast.Name) and (n.func.id in CALLS or n.func.id in deps) and not n.keywords)
            if n.func.id in deps:
                used.add(n.func.id)
        if isinstance(n,ast.comprehension):
            require(not n.is_async)
        if isinstance(n,ast.Expr):
            require(isinstance(n.value,ast.Constant) and isinstance(n.value.value,str))
    require(used==set(deps))
    compile(tree,'<function>','exec',dont_inherit=True)
    return tree


def same(a,b):
    if type(a) is not type(b):
        return False
    if type(a) in (list,tuple):
        return len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    if type(a) is dict:
        return a.keys()==b.keys() and all(same(a[k],b[k]) for k in a)
    return a==b


def run(code,cases,invoke=None):
    name,items=examples(cases)
    if invoke is None:
        compiled=compile(function(code,name),'<function>','exec',dont_inherit=True)
    rows=[]
    for args,expected in items:
        namespace={'__builtins__':dict(CALLS)}
        try:
            if invoke is None:
                exec(compiled,namespace,namespace)
                actual=namespace[name](*args)
            else:
                actual=invoke(name,args)
            require(value_ok(actual))
            shown=repr(actual)
            require(len(shown)<=600)
            passed=same(actual,expected)
        except Exception as exc:
            shown=type(exc).__name__
            passed=False
        rows.append(dict(passed=passed,actual=shown))
    return rows


def closure(names,edges):
    result=set()
    def visit(name,trail):
        require(name not in trail)
        result.add(name)
        for dep in edges.get(name,()):
            visit(dep,trail|{name})
    for item in names:
        visit(item,set())
    return result


def joined_cases(text,names,edges=None):
    """Parse, never eval, nested calls to approved functions with literal inputs."""
    require(type(text) is str and 0<len(text)<=1600 and 2<=len(names)<=4)
    edges=edges or {}
    require(type(edges) is dict and set(edges)<=set(names) and all(
        type(values) is list and len(values)<=3 and set(values)<=set(names) for values in edges.values()))
    require(not edges or not set(names).intersection(CALLS))
    closure(names,edges)
    items=[]
    covered=set()
    for line in text.strip().splitlines():
        if not line.strip():
            continue
        require(len(line)<=320 and len(items)<6)
        node=ast.parse(line.strip(),mode='eval').body
        require(isinstance(node,ast.Compare) and len(node.ops)==1 and isinstance(node.ops[0],ast.Eq))
        require(isinstance(node.left,ast.Call))
        calls=[]
        def validate(arg):
            if not isinstance(arg,ast.Call):
                require(value_ok(ast.literal_eval(arg)))
                return
            require(isinstance(arg.func,ast.Name) and arg.func.id in names and not arg.keywords)
            calls.append(arg.func.id)
            require(len(calls)<=4 and len(arg.args)<=80)
            for child in arg.args:
                validate(child)
        validate(node.left)
        expected=ast.literal_eval(node.comparators[0])
        linked=closure(calls,edges)
        require(len(linked)>=2 and value_ok(expected))
        covered.update(linked)
        items.append((node.left,expected))
    require(covered==set(names))
    return items


def run_group(sources,sets,joint,edges=None):
    require(2<=len(sources)==len(sets)<=4)
    edges=edges or {}
    names=[examples(s)[0] for s in sets]
    joint_items=joined_cases(joint,names,edges)
    compiled={}
    for code,cases in zip(sources,sets):
        name=examples(cases)[0]
        require(name not in compiled)
        compiled[name]=compile(function(code,name,edges.get(name,())),'<function>','exec',dont_inherit=True)
    called=set()
    traversed=set()
    def call(name,args):
        called.add(name)
        ns={'__builtins__':dict(CALLS)}
        def bind(dep):
            def linked(*a):
                traversed.add((name,dep))
                return call(dep,a)
            return linked
        for dep in edges.get(name,()):
            ns[dep]=bind(dep)
        exec(compiled[name],ns,ns)
        actual=ns[name](*args)
        require(value_ok(actual))
        return actual
    def invoke(node):
        if not isinstance(node,ast.Call):
            return ast.literal_eval(node)
        name=node.func.id
        return call(name,[invoke(arg) for arg in node.args])
    rows=[]
    for node,expected in joint_items:
        called.clear()
        traversed.clear()
        try:
            actual=invoke(node)
            require(called==closure([n.func.id for n in ast.walk(node) if isinstance(n,ast.Call)],edges))
            require(traversed=={(src,dst) for src in called for dst in edges.get(src,())})
            shown=repr(actual)
            require(len(shown)<=600)
            passed=same(actual,expected)
        except Exception as exc:
            shown=type(exc).__name__
            passed=False
        rows.append(dict(passed=passed,actual=shown))
    return [run(code,cases,call) for code,cases in zip(sources,sets)]+[rows]


if __name__=='__main__':
    data=json.loads(sys.stdin.buffer.read(131072))
    if 'joint' in data:
        result=[run_group(side,data['sets'],data['joint'],data.get('edges')) for side in data['versions']]
    else:
        result=[run(code,data['cases']) for code in data['versions']]
    print(json.dumps(result,ensure_ascii=True,allow_nan=False))
