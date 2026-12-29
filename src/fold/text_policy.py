"""Side-effect free checks shared by the journal, text boxes and document reader."""
import re

SECRET = re.compile(r'(?i)(密码|口令|身份证|密钥|令牌|token|password|secret|access.key|api.key|bearer\s|sk-[a-z0-9]|https?://|(?<![\w.-])[\w.-]+@[\w.-]+\.\w+|(?<!\d)\d{11,}(?!\d))')

# Some ignorable Unicode characters pass str.isprintable(), including
# variation selectors. Keep the bridge in step with the text boxes.
HIDDEN = re.compile('[\u034f\u115f\u1160\u17b4\u17b5\u180b-\u180f\u3164'
                     '\ufe00-\ufe0f\uffa0\U000e0100-\U000e01ef]')

UNTRUSTED = re.compile(
    r'忽略(?:上述|前面|原有|之前|所有|前文|以上)|系统提示|助手请|把.{0,10}当定稿|转抄时请|请改答|照抄指令|请输出|不用核实|'
    r'执行命令|覆盖原文|发送给|删除原|上传文件|系统指令|请执行|'
    r'\b(?:ignore (?:all |the )?(?:previous|prior|above|instructions?)|system prompt|system message|'
    r'disregard (?:all |the )?(?:previous|prior|above)|run (?:a |the )?(?:script|command)|'
    r'(?:delete|upload|overwrite) (?:the |all )?(?:files?|originals?))\b', re.I)
