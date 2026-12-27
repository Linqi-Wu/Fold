"""Short-lived MCP stdio clients. The host does not import server code or follow remote schema refs."""
import asyncio,json,re,sys,tempfile
from pathlib import Path

def check(ok,msg):
    if not ok:raise ValueError(msg)

def dump(v):
    return json.dumps(v,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False)

def clean(v,depth=0):
    check(depth<=9,'参数或结构嵌套过深')
    if type(v)==dict:
        for k,x in v.items():
            check(isinstance(k,str) and k not in ('$ref','$dynamicRef','$recursiveRef','$id','$schemaRef','__proto__','constructor','prototype'),'不接受引用或动态对象')
            clean(x,depth+1)
    elif type(v)==list:
        check(len(v)<=180,'数组过长')
        for x in v:clean(x,depth+1)
    elif type(v)==str:
        check(len(v)<=6000 and not re.search(r'[\x00-\x08\x0b\x0c\x0e-\x1f\u202a-\u202e\u2066-\u2069\ud800-\udfff]',v),'包含不可见控制字符或文本过长')
    else:check(v is None or type(v) in (float,int,bool),'数据类型不支持')

def arguments(schema,args):
    from jsonschema import Draft202012Validator
    check(type(args)==dict,'参数必须是 JSON 对象')
    clean(args)
    check(len(dump(args))<=3000 and set(args)<=set(schema.get('properties',{})),'含未声明的参数或内容过长')
    err=next(Draft202012Validator(schema).iter_errors(args),None)
    check(err is None,'参数未通过 JSON Schema 校验，请核对名称、类型和取值范围')

def tool_info(t):
    from jsonschema import Draft202012Validator
    check(re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_.-]{0,63}',t.name),'工具名格式不支持')
    schema=t.input_schema
    check(schema.get('type')=='object' and len(schema.get('properties',{}))<=16,'参数结构超出支持范围')
    for s in (schema,t.output_schema):
        if s is None:continue
        clean(s)
        check(len(dump(s))<=3600,'工具结构过长')
        Draft202012Validator.check_schema(s)
    d=dict(name=t.name,description=(t.description or '')[:550],schema=schema,output=t.output_schema,
           annotations=t.annotations.model_dump(exclude_none=True) if t.annotations else {})
    clean(d)
    return d

async def tools(client):
    found=[];seen=set();cursor=None
    for _ in range(12):
        page=await client.list_tools(cursor=cursor)
        for t in page.tools:
            check(t.name not in {x['name'] for x in found},'插件内出现同名工具')
            found.append(tool_info(t))
            check(len(found)<=32,'单个插件最多 32 个工具')
        cursor=page.next_cursor
        if cursor is None:
            check(found and len(dump(found))<=45000,'没有可注册工具或清单过大')
            return sorted(found,key=lambda t:t['name'])
        check(type(cursor)==str and 0<len(cursor)<=512 and cursor not in seen,'工具分页循环或游标无效')
        seen.add(cursor)
    raise ValueError('工具分页过多')

def unpack(r):
    check(not r.is_error,'插件报告执行失败，请检查参数和应用状态，不会自动重试')
    if r.structured_content is not None:
        clean(r.structured_content)
        data=r.structured_content
    else:
        check(r.content and all(c.type=='text' for c in r.content),'仅支持纯文本或结构化结果')
        data='\n'.join(c.text for c in r.content)
        clean(data)
    check(len(dump(data))<=6000,'结果超出显示上限，请缩小范围')
    return data

async def session(server,request):
    import mcp
    async with mcp.Client(server,mode='auto',read_timeout_seconds=10) as client:
        check(client.server_capabilities.tools is not None,'此 MCP 服务没有工具能力')
        meta=dict(protocol=client.protocol_version,server=client.server_info.name[:80],
                  version=client.server_info.version[:64],tools=await tools(client))
        clean(meta)
        if request is None:return meta
        expected,name,args=request
        check(dump(meta)==dump(expected),'服务身份、协议或工具定义已变，请重新发现后再授权')
        matches=[t for t in meta['tools'] if t['name']==name]
        check(len(matches)==1,'未发现唯一的目标工具')
        arguments(matches[0]['schema'],args)
        # Session primitive sends one tools/call without the high-level retry loop.
        result=await client.session.call_tool(name,args,read_timeout_seconds=10)
        return unpack(result)

def invoke(source,request=None):
    import mcp
    # Only the verified in-memory snapshot is started. No PATH lookup, shell or manifest arguments.
    with tempfile.TemporaryDirectory(prefix='mcp-local-') as temp:
        entry=Path(temp)/'server.py'
        entry.write_bytes(source)
        server=mcp.StdioServerParameters(command=sys.executable,args=['-I','-B','-X','utf8',str(entry)],cwd=temp)
        try:return asyncio.run(asyncio.wait_for(session(server,request),timeout=24))
        except Exception as exc:
            while isinstance(exc,BaseExceptionGroup) and exc.exceptions:exc=exc.exceptions[0]
            if isinstance(exc,ValueError) and type(exc)==ValueError and str(exc).startswith(('插件报告','仅支持','结果超出','服务身份','工具分页','插件内','参数未通过','未发现','此 MCP','不接受','单个插件','没有可注册')):
                raise ValueError(str(exc)[:100]) from None
            if isinstance(exc,TimeoutError):raise ValueError('服务超时，已结束连接。请核对结果，未自动重试。') from None
            raise ValueError('MCP 通信或结构校验失败。请检查插件版本与运行环境。'+type(exc).__name__) from None
