"""Standalone, read-only MCP server. Run using the local MCP Python SDK."""
import math
from mcp.server import MCPServer
from mcp.types import ToolAnnotations
app=MCPServer("numbers",version="1.0.0",log_level="ERROR")
read=ToolAnnotations(read_only_hint=True,destructive_hint=False,open_world_hint=False)

@app.tool(annotations=read)
def pack_boxes(quantity:int,capacity:int)->dict:
    """按物品总件数 quantity 和每箱容量 capacity 计算所需箱数。"""
    if not (0<=quantity<=10**9 and 0<capacity<=10**7):raise ValueError('数量或容量超出范围')
    boxes=(quantity+capacity-1)//capacity
    return {"件数":quantity,"每箱":capacity,"箱数":boxes,"空余位置":boxes*capacity-quantity}

@app.tool(annotations=read)
def summarize_numbers(values:list[float])->dict:
    """对给出的数字列表 values 求和、均值、最小值和最大值。"""
    if not 1<=len(values)<=150 or not all(math.isfinite(x) and abs(x)<=10**10 for x in values):
        raise ValueError("数字范围无效")
    total=math.fsum(values)
    return {"个数":len(values),"合计":total,"平均":round(total/len(values),6),"最小":min(values),"最大":max(values)}

if __name__=="__main__":app.run(transport="stdio")
