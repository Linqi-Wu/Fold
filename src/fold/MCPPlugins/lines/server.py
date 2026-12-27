"""Independent legacy MCP stdio example with two pages. No SDK dependency."""
import json,sys
schema={"type":"object","properties":{"text":{"type":"string","minLength":1,"maxLength":1500}},
        "required":["text"],"additionalProperties":False}
tools=[dict(name="text_count",description="统计 text 的总字符数、非空白字符和行数。",inputSchema=schema),
       dict(name="unique_lines",description="对 text 按行去重，保留首次出现的顺序。",inputSchema=schema)]

def handle(method,p):
    if method=='initialize':
        return dict(protocolVersion="2025-11-25",serverInfo=dict(name="lines",version="1.0.0"),capabilities={"tools":{}})
    if method=='ping':return {}
    if method=='tools/list':
        if p.get('cursor')=='second':return dict(tools=tools[1:])
        return dict(tools=tools[:1],nextCursor='second')
    if method=='tools/call':
        name=p['name'];s=p['arguments']['text']
        if type(s)!=str or not 1<=len(s)<=1500:raise ValueError()
        lines=s.splitlines()
        if name=='text_count':value={"字符数":len(s),"非空白字符":sum(not x.isspace() for x in s),"行数":len(lines)}
        elif name=='unique_lines':value={"结果":"\n".join(dict.fromkeys(lines)),"去重后行数":len(set(lines))}
        else:raise ValueError()
        return dict(content=[dict(type="text",text=json.dumps(value,ensure_ascii=False))],structuredContent=value,isError=False)
    raise LookupError()

if __name__=="__main__":
    for raw in sys.stdin:
        request=json.loads(raw)
        if 'id' not in request:continue
        answer={'jsonrpc':'2.0','id':request['id']}
        try:answer['result']=handle(request['method'],request.get('params',{}))
        except (ValueError,KeyError,TypeError):answer['error']=dict(code=-32602,message='Invalid params')
        except LookupError:answer['error']=dict(code=-32601,message='Method not found')
        print(json.dumps(answer,ensure_ascii=False),flush=True)
