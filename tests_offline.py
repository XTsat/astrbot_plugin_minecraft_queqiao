"""离线逻辑自检：用桩替代 astrbot/websockets，验证纯逻辑（配置解析、事件模型、
转发与回声抑制、自定义指令、绑定持久化、端到端事件流）。

运行： python3 tests_offline.py
"""
import sys, types, os
sys.path.insert(0, os.getcwd())
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

astrbot = types.ModuleType("astrbot"); api = types.ModuleType("astrbot.api")
class _L:
    def info(self,*a,**k): pass
    def warning(self,*a,**k): pass
    def error(self,*a,**k): pass
    def debug(self,*a,**k): pass
api.logger=_L(); api.AstrBotConfig=dict
# 注意：真实 `astrbot.api` **不导出** Context（它在 astrbot.api.star）。
# 桩必须忠实反映这一点，否则会掩盖 "cannot import name 'Context'" 这类错误。
astrbot.api=api
sys.modules["astrbot"]=astrbot; sys.modules["astrbot.api"]=api
# astrbot.api.event 桩
ev = types.ModuleType("astrbot.api.event")
class AstrMessageEvent: pass
class MessageChain:
    def __init__(self, chain=None): self.chain = chain or []
ev.AstrMessageEvent = AstrMessageEvent
ev.MessageChain = MessageChain
class _Grp:
    def __init__(self, name): self.name = name
    def command(self, *a, **k):
        def deco(fn): return fn
        return deco
class _Filter:
    PermissionType = types.SimpleNamespace(ADMIN="admin")
    EventMessageType = types.SimpleNamespace(ALL="all")
    def command_group(self, name):
        def deco(fn): return _Grp(name)
        return deco
    def command(self, *a, **k):
        def deco(fn): return fn
        return deco
    def permission_type(self, *a, **k):
        def deco(fn): return fn
        return deco
    def event_message_type(self, *a, **k):
        def deco(fn): return fn
        return deco
    def on_decorating_result(self, *a, **k):
        def deco(fn): return fn
        return deco
    def after_message_sent(self, *a, **k):
        def deco(fn): return fn
        return deco
ev.filter = _Filter()
sys.modules["astrbot.api.event"] = ev
mc = types.ModuleType("astrbot.api.message_components")
class Plain:
    def __init__(self, text=""): self.text = text
class Image:
    """桩：与真实 Image 组件字段对齐（url/file/path + 文件服务注册兜底）。"""
    def __init__(self, file="", url="", path=""):
        self.file = file; self.url = url; self.path = path
    @staticmethod
    def fromBytes(data):
        import base64
        return Image(file="base64://" + base64.b64encode(data).decode())
    async def register_to_file_service(self):
        raise RuntimeError("stub: no callback_api_base")
class Reply:
    """桩：与真实 Reply 组件字段对齐（id/chain/sender_id/sender_nickname/time/message_str）。"""
    def __init__(self, id=0, chain=None, sender_id=0, sender_nickname="", time=0,
                 message_str=""):
        self.id = id; self.chain = chain or []
        self.sender_id = sender_id; self.sender_nickname = sender_nickname
        self.time = time; self.message_str = message_str
mc.Plain = Plain; mc.Image = Image; mc.Reply = Reply
sys.modules["astrbot.api.message_components"] = mc
st = types.ModuleType("astrbot.api.star")
class Star:
    def __init__(self, context=None): self.context = context
class Context: pass
st.Star = Star; st.Context = Context
st.StarTools = types.SimpleNamespace(get_data_dir=lambda *a: "/tmp")
st.register = lambda *a, **k: (lambda c: c)
sys.modules["astrbot.api.star"] = st
core = types.ModuleType("astrbot.core"); core.__path__=[]
sys.modules["astrbot.core"] = core
sc = types.ModuleType("astrbot.core.star"); sc.__path__=[]
sys.modules["astrbot.core.star"] = sc
f = types.ModuleType("astrbot.core.star.filter"); f.__path__=[]
sys.modules["astrbot.core.star.filter"] = f
cmd = types.ModuleType("astrbot.core.star.filter.command")
class GreedyStr: pass
cmd.GreedyStr = GreedyStr
sys.modules["astrbot.core.star.filter.command"] = cmd
ws=types.ModuleType("websockets"); exc=types.ModuleType("websockets.exceptions")
class _CC(Exception): code=1000
exc.ConnectionClosed=_CC; exc.InvalidStatus=type("InvalidStatus",(Exception,),{})
ws.exceptions=exc; ws.serve=lambda *a,**k:None; ws.connect=lambda *a,**k:None
sys.modules["websockets"]=ws; sys.modules["websockets.exceptions"]=exc

import importlib.util
pkg = "astrbot_plugin_minecraft_queqiao"
import types as _t
# 以包形式导入：把当前目录注册为包
spec = importlib.util.spec_from_file_location(pkg, os.path.join(os.getcwd(), "__init__.py"),
        submodule_search_locations=[os.getcwd()])
mod = importlib.util.module_from_spec(spec); sys.modules[pkg]=mod; spec.loader.exec_module(mod)

from astrbot_plugin_minecraft_queqiao.services.message_bridge import component_to_text, MessageBridge
from astrbot_plugin_minecraft_queqiao.services.binding import BindingService
from astrbot_plugin_minecraft_queqiao.handlers.commands import CommandHandler
from astrbot_plugin_minecraft_queqiao.core.rcon_client import RconClient
from astrbot_plugin_minecraft_queqiao.core.models import QueQiaoEvent
from astrbot_plugin_minecraft_queqiao.core.models_config import ServerConfig
import asyncio, tempfile, pathlib, json

print("=== 5. 富文本剥离 ===")
assert component_to_text('{"text":"Hello","color":"light_purple"}') == "Hello"
assert component_to_text("§aHello") == "Hello"
assert component_to_text("plain text") == "plain text"
assert component_to_text('[{"text":"A"},{"text":"B"}]') == "AB"
print("OK")

print("=== 6. 自定义指令占位符 ===")
class _SM:
    def get(self, s): return None
    def all(self): return []
h = CommandHandler(_SM(), None, None)
h.register_custom_commands("S", ["tp <&X&> <&y&> <&z&><<>>tp {sender} <&X&> <&y&> <&z&>",
                                 "head <&player&><<>>give {sender} minecraft:player_head"])
assert h.match_custom_command("S","tp 114 514 1919") == "tp {sender} 114 514 1919"
assert h.match_custom_command("S","head Notch") == "give {sender} minecraft:player_head"
assert h.match_custom_command("S","tp 114") is None
assert h.match_custom_command("S","unknown cmd") is None
print("OK  多参数按位置替换，{sender} 保留给运行时，不匹配返回 None")

print("=== 7. RCON list 解析 ===")
assert RconClient.parse_player_list("There are 2 of a max of 20 players online: Alice, Bob")==["Alice","Bob"]
assert RconClient.parse_player_list("There are 0 of a max of 20 players online: ")==[]
assert RconClient.parse_player_list(None)==[]
print("OK")

print("=== 8. 回声抑制 + 转发判定 ===")
class _Ctx:
    async def send_message(self,*a,**k): return True
br = MessageBridge(_Ctx())
cfg = ServerConfig.from_dict({"server":{"server_name":"S"},
    "message":{"target_sessions":["umo:GroupMessage:1"],"auto_forward_prefix":"*",
               "forward_chat_to_astrbot":True,"forward_join_leave_to_astrbot":False}})
br.register_server(cfg)
assert br.servers_for_session("umo:GroupMessage:1")[0][0] == "S"
assert br.should_relay(cfg,"*hello") is True
assert br.should_relay(cfg,"no prefix") is False
assert br.strip_relay_prefix(cfg,"*hello") == "hello"
# 转发前缀留空 = 全部转发（三个方向前缀统一：留空 = 全部命中）
cfg_empty_prefix = ServerConfig.from_dict({"server":{"server_name":"S2"},
    "message":{"target_sessions":["umo:GroupMessage:1"]}})
assert cfg_empty_prefix.auto_forward_prefix == ""
assert br.should_relay(cfg_empty_prefix,"no prefix") is True
assert br.should_relay(cfg_empty_prefix,"*hello") is True
assert br.strip_relay_prefix(cfg_empty_prefix,"普通消息") == "普通消息"
chat = QueQiaoEvent.from_dict({"event_name":"PlayerChatEvent","message":"hello","player":{"nickname":"A"}})
join = QueQiaoEvent.from_dict({"event_name":"PlayerJoinEvent","player":{"nickname":"A"}})
assert br.should_forward(cfg, chat) is True
assert br.should_forward(cfg, join) is False
br.mark_forwarded("S","hello")
assert asyncio.run(br.forward_event("S", cfg, chat)) is False
print("OK  前缀过滤/事件开关/回声抑制 均正确")

print("=== 9. 绑定服务持久化（原子写） ===")
d = pathlib.Path(tempfile.mkdtemp())
b = BindingService(d)
asyncio.run(b.bind("umo1","Steve"))
assert b.get("umo1") == "Steve"
b2 = BindingService(d); b2.load(); assert b2.get("umo1")=="Steve"
assert json.loads((d/"bindings.json").read_text(encoding="utf-8")) == {"umo1":"Steve"}
assert asyncio.run(b2.unbind("umo1")) is True
b3 = BindingService(d); b3.load(); assert b3.get("umo1")==""
print("OK  绑定写入/重新加载/解绑 正确，utf-8 明文 JSON")

print("=== 10. 命令黑白名单 + 配置解析 ===")
c = ServerConfig.from_dict({"server":{"server_name":"T","ws_mode":"reverse","reverse_port":"9090",
     "access_token":"tok"},"message":{"target_sessions":'["a:b:1"]'},
     "cmd":{"cmd_list":"say, list","rcon_fallback":{"enabled":"true","port":"25575"}}})
assert c.is_reverse and c.reverse_port==9090 and c.target_sessions==["a:b:1"]
assert c.cmd_list==["say","list"] and c.rcon_fallback_enabled and c.rcon_port==25575
assert c.is_command_allowed("say hi") and not c.is_command_allowed("op x")
# 扁平字段（新 schema，WebUI 可渲染）优先，旧 rcon_fallback 对象兼容
c2 = ServerConfig.from_dict({"cmd":{"rcon_enabled":True,"rcon_host":"192.168.1.10",
     "rcon_port":"25580","rcon_password":"pwd"}})
assert c2.rcon_fallback_enabled and c2.rcon_host=="192.168.1.10"
assert c2.rcon_port==25580 and c2.rcon_password=="pwd"
c3 = ServerConfig.from_dict({"cmd":{"rcon_enabled":False,"rcon_host":"1.1.1.1",
     "rcon_fallback":{"enabled":True,"host":"2.2.2.2","port":25575,"password":"old"}}})
assert c3.rcon_fallback_enabled is False and c3.rcon_host=="1.1.1.1"
assert c3.rcon_port==25575 and c3.rcon_password=="old"
print("OK")

print("\n全部离线逻辑校验通过 ✅")

print("=== 11. 端到端：鹊桥事件 -> 会话转发 ===")
sent = []
class _Ctx2:
    async def send_message(self, umo, chain):
        sent.append((umo, chain.chain[0].text)); return True
br2 = MessageBridge(_Ctx2())
cfg2 = ServerConfig.from_dict({"server":{"server_name":"Srv"},
  "message":{"target_sessions":["aiocqhttp:GroupMessage:123"],"forward_chat_to_astrbot":True,
             "forward_join_leave_to_astrbot":True,"forward_death_to_astrbot":True,
             "forward_chat_format":"<{player}> {message}"}})
br2.register_server(cfg2)
async def _run():
    await br2.forward_event("Srv", cfg2, QueQiaoEvent.from_dict(
        {"post_type":"message","event_name":"PlayerChatEvent",
         "raw_message":'{"text":"大家好","color":"white"}',"message":"大家好",
         "player":{"nickname":"Steve"}}))
    await br2.forward_event("Srv", cfg2, QueQiaoEvent.from_dict(
        {"post_type":"notice","event_name":"PlayerJoinEvent","player":{"nickname":"Alex"}}))
    await br2.forward_event("Srv", cfg2, QueQiaoEvent.from_dict(
        {"post_type":"notice","event_name":"PlayerDeathEvent",
         "death":{"text":"Steve was slain by Zombie"},"player":{"nickname":"Steve"}}))
asyncio.run(_run())
for umo, text in sent: print("   ->", umo, "|", text)
assert sent[0][1] == "<Steve> 大家好", sent[0][1]
assert "[MC] 🟢 Alex 加入了服务器" == sent[1][1]
assert sent[2][1] == "[MC] 💀 Steve was slain by Zombie"
print("OK  聊天(富文本剥离)/加入/死亡 三类事件均正确转发（加入/死亡消息前置服务器标识 [MC]）")

print("=== 12. main.py 可导入 ===")
import astrbot_plugin_minecraft_queqiao.main as m
assert hasattr(m, "MinecraftQueQiaoPlugin")
print("OK  插件主类加载正常:", m.MinecraftQueQiaoPlugin.__name__)

print("=== 13. 前缀语义：AI 与互通互斥 ===")
from astrbot_plugin_minecraft_queqiao.main import MinecraftQueQiaoPlugin as P
from astrbot_plugin_minecraft_queqiao.core.models_config import ServerConfig as SC

# 默认配置：互通开、AI 开、两个前缀独立（转发前缀默认留空 = 全部转发，
# 因为转发生效前必须先绑定 target_sessions，默认放开不会外溢到未绑定会话）
d = SC.from_dict({})
assert d.enable_ai_chat is True and d.forward_chat_to_astrbot is True
assert d.ai_chat_prefix == "#" and d.auto_forward_prefix == ""
assert d.prefixes_conflict is False, "默认前缀不应冲突"

# 命中 AI 前缀 -> 走 AI，不转发
cfg_ai = SC.from_dict({"server":{"server_name":"S"},"ai_chat_prefix":"ai"})
chat_ai = QueQiaoEvent.from_dict({"event_name":"PlayerChatEvent",
    "message":"ai 你好","player":{"nickname":"A"}})
chat_bare = QueQiaoEvent.from_dict({"event_name":"PlayerChatEvent",
    "message":"ai","player":{"nickname":"A"}})
# 词边界：短前缀不应误伤同词头的正常发言
chat_aim = QueQiaoEvent.from_dict({"event_name":"PlayerChatEvent",
    "message":"aim 很高","player":{"nickname":"A"}})
chat_airport = QueQiaoEvent.from_dict({"event_name":"PlayerChatEvent",
    "message":"airport 到了","player":{"nickname":"A"}})
chat_norm = QueQiaoEvent.from_dict({"event_name":"PlayerChatEvent",
    "message":"大家好","player":{"nickname":"A"}})
assert P._match_ai_prefix(cfg_ai, chat_ai) is True
assert P._match_ai_prefix(cfg_ai, chat_bare) is True, "单独一个 ai 应触发"
assert P._match_ai_prefix(cfg_ai, chat_aim) is False, "aim 不应误触发 AI"
assert P._match_ai_prefix(cfg_ai, chat_airport) is False, "airport 不应误触发 AI"
assert P._match_ai_prefix(cfg_ai, chat_norm) is False, "普通聊天不应触发 AI"
# 字母前缀忽略大小写：AI / Ai / ai 等效
assert P._match_ai_prefix(cfg_ai, QueQiaoEvent.from_dict(
    {"event_name":"PlayerChatEvent","message":"AI 你好"})) is True
assert P._strip_ai_prefix(cfg_ai, "ai 你好") == "你好"
assert P._strip_ai_prefix(cfg_ai, "AI 你好") == "你好"

# 前缀以非字母数字结尾时（如 `!`）无需分隔符即可命中
cfg_bang = SC.from_dict({"server":{"server_name":"S"},"ai_chat_prefix":"!"})
assert P._match_ai_prefix(cfg_bang, QueQiaoEvent.from_dict(
    {"event_name":"PlayerChatEvent","message":"!你好"})) is True
# 以字母结尾的前缀（如 `#ai`）同样要求词边界
cfg_hash = SC.from_dict({"server":{"server_name":"S"},"ai_chat_prefix":"#ai"})
assert P._match_ai_prefix(cfg_hash, QueQiaoEvent.from_dict(
    {"event_name":"PlayerChatEvent","message":"#aihi"})) is False
assert P._match_ai_prefix(cfg_hash, QueQiaoEvent.from_dict(
    {"event_name":"PlayerChatEvent","message":"#ai 你好"})) is True

# AI 前缀留空 -> 全部命中（三个方向统一：留空 = 全部触发，所有游戏聊天交给 AI）
cfg_empty = SC.from_dict({"server":{"server_name":"S"},"ai_chat_prefix":""})
assert P._match_ai_prefix(cfg_empty, chat_norm) is True
assert P._resolve_ai_question(cfg_empty, chat_norm) == "大家好", "留空时应整条作为提问"

# 前缀冲突检测：游戏→群前缀与 AI 前缀互相包含即告警（两个方向都竞争同一条游戏聊天）
assert SC.from_dict({"ai_chat_prefix":"*","message":{"forward_chat_prefix":"*"}}).prefixes_conflict
assert SC.from_dict({"ai_chat_prefix":"a","message":{"forward_chat_prefix":"ab"}}).prefixes_conflict
assert SC.from_dict({"ai_chat_prefix":"#ai","message":{"forward_chat_prefix":"*"}}).prefixes_conflict is False
# 群→MC 前缀与 AI 前缀方向不同，不构成冲突
assert SC.from_dict({"ai_chat_prefix":"ai","message":{"auto_forward_prefix":"ai"}}).prefixes_conflict is False
print("OK  AI 前缀命中走 AI、普通聊天走互通、空前缀不触发、冲突可检测")

# 游戏→群前缀：开关打开时只放行命中前缀的聊天，转发时剥掉前缀
cfg_fp = SC.from_dict({"server":{"server_name":"FP"},
    "message":{"target_sessions":["umo:GroupMessage:1"],
               "forward_chat_to_astrbot":True,"forward_chat_prefix":"*"}})
_ev_fp_hit = QueQiaoEvent.from_dict(
    {"event_name":"PlayerChatEvent","message":"*去挖矿","player":{"nickname":"A"}})
_ev_fp_miss = QueQiaoEvent.from_dict(
    {"event_name":"PlayerChatEvent","message":"随便聊聊","player":{"nickname":"A"}})
assert br.should_forward(cfg_fp, _ev_fp_hit) is True
assert br.should_forward(cfg_fp, _ev_fp_miss) is False, "未命中游戏→群前缀的聊天不得转发"
assert br.format_event(cfg_fp, _ev_fp_hit, "*去挖矿").endswith("去挖矿"), \
    "转发时应剥掉游戏→群前缀"
# 前缀留空 = 全部转发（三个方向统一：留空不设门槛）
cfg_fp_empty = SC.from_dict({"server":{"server_name":"FPE"},
    "message":{"target_sessions":["umo:GroupMessage:1"],
               "forward_chat_to_astrbot":True,"forward_chat_prefix":""}})
assert br.should_forward(cfg_fp_empty, _ev_fp_hit) is True
assert br.should_forward(cfg_fp_empty, _ev_fp_miss) is True, "空前缀应放行全部聊天"
# 总开关关闭 = 整条链路静音，前缀写得再宽也不转发
cfg_fp_off = SC.from_dict({"server":{"server_name":"FPO"},
    "message":{"target_sessions":["umo:GroupMessage:1"],
               "forward_chat_to_astrbot":False,"forward_chat_prefix":""}})
assert br.should_forward(cfg_fp_off, _ev_fp_hit) is False, "总开关关闭后不得转发"
assert br.should_forward(cfg_fp_off, _ev_fp_miss) is False, "总开关关闭后不得转发"
# 图片转发不受文本前缀限制：开关打开时带图聊天即便没命中前缀也放行
cfg_fp_img = SC.from_dict({"server":{"server_name":"FPI"},
    "message":{"target_sessions":["umo:GroupMessage:1"],
               "forward_chat_to_astrbot":True,"forward_chat_prefix":"*",
               "forward_image_from_mc":True}})
_ev_fp_img = QueQiaoEvent.from_dict({
    "event_name":"PlayerChatEvent","message":"看 [[CICode,url=https://x/a.png]]",
    "player":{"nickname":"A"}})
assert br.should_forward(cfg_fp_img, _ev_fp_img) is True, "图片转发不受文本前缀限制"
print("OK  游戏→群前缀放行与剥离 / 前缀留空=全部转发 / 总开关优先 / 图片转发不受前缀限制")

# 三个方向各一个开关：开关是总闸（关闭即整条链路静音），前缀只负责筛消息
# 群 → 游戏
cfg_relay_on = SC.from_dict({"message":{"enable_relay_to_mc":True,
                                        "auto_forward_prefix":""}})
cfg_relay_off = SC.from_dict({"message":{"enable_relay_to_mc":False,
                                         "auto_forward_prefix":""}})
assert br.should_relay(cfg_relay_on, "随便聊聊") is True
assert br.should_relay(cfg_relay_off, "随便聊聊") is False, "群→游戏总开关关闭后不得转发"
# 游戏 → AI：总开关关闭时前缀命中也不触发
_cfg_ai_on = SC.from_dict({"enable_ai_chat":True, "ai_chat_prefix":"#"})
_cfg_ai_off = SC.from_dict({"enable_ai_chat":False, "ai_chat_prefix":"#"})
_ev_ai = QueQiaoEvent.from_dict(
    {"event_name":"PlayerChatEvent","message":"#你好","player":{"nickname":"A"}})
assert P._resolve_ai_question(_cfg_ai_on, _ev_ai) == "你好"
assert P._resolve_ai_question(_cfg_ai_off, _ev_ai) is None, "AI 总开关关闭后不得触发"
# 三个开关默认都开（升级后行为不变）
_d3 = SC.from_dict({})
assert _d3.enable_relay_to_mc is True and _d3.forward_chat_to_astrbot is True \
    and _d3.enable_ai_chat is True, "三个方向开关默认开启"
print("OK  三个方向开关均为总闸：关闭即静音，默认全开")

print("=== 14. 端到端：同一条游戏内消息只走一条路径 ===")
sent2 = []
class _Ctx3:
    async def send_message(self, umo, chain):
        sent2.append(chain.chain[0].text); return True
import astrbot_plugin_minecraft_queqiao.services.message_bridge as mb_mod
br3 = mb_mod.MessageBridge(_Ctx3())
cfg3 = SC.from_dict({"server":{"server_name":"Srv2"},"ai_chat_prefix":"#ai",
    "message":{"target_sessions":["umo:GroupMessage:9"],"forward_chat_to_astrbot":True}})
br3.register_server(cfg3)
async def _run3():
    # 普通聊天 -> 应转发到群
    await br3.forward_event("Srv2", cfg3, chat_norm)
    # AI 消息 -> 在 main 层就被拦截，不会到达 bridge
asyncio.run(_run3())
# 默认格式 [{display_name}]{player}: {message}：{display_name} 留空时取显示名称默认值 MC
assert sent2 == ["[MC]A: 大家好"], sent2
print("OK  普通聊天转发到群:", sent2)

print("\n全部离线逻辑校验通过 ✅（含前缀语义）")


print("=== 15. AI 触发方式：仅聊天前缀 ===")
d2 = SC.from_dict({})
assert d2.enable_ai_chat is True and d2.ai_chat_prefix == "#"
# 相关配置项不应存在
assert not hasattr(d2, "ai_command_enabled"), "不应残留 ai_command_enabled"
assert not hasattr(d2, "ai_command_name"), "不应残留 ai_command_name"
assert not hasattr(d2, "resolved_ai_command"), "不应残留 resolved_ai_command"
# constants 不应导出 match_ai_command
import astrbot_plugin_minecraft_queqiao.core.constants as _c
assert not hasattr(_c, "match_ai_command"), "不应残留 match_ai_command"

cfg = SC.from_dict({"server":{"server_name":"S"},"ai_chat_prefix":"ai"})
ev_chat = QueQiaoEvent.from_dict({"post_type":"message","event_name":"PlayerChatEvent",
    "message":"ai 你好","player":{"nickname":"A"}})
# 以 / 开头的聊天内容同样不触发
ev_slash = QueQiaoEvent.from_dict({"post_type":"message","event_name":"PlayerChatEvent",
    "message":"/ai 你好","player":{"nickname":"A"}})
# 指令事件一律不触发 AI
ev_cmd = QueQiaoEvent.from_dict({"post_type":"message","event_name":"PlayerCommandEvent",
    "command":"/ai 你好","player":{"nickname":"A"}})
ev_join = QueQiaoEvent.from_dict({"event_name":"PlayerJoinEvent","player":{"nickname":"A"}})

assert P._resolve_ai_question(cfg, ev_chat) == "你好"
assert P._resolve_ai_question(cfg, ev_slash) is None, "指令式内容不应触发"
assert P._resolve_ai_question(cfg, ev_cmd) is None, "指令事件不应触发 AI"
assert P._resolve_ai_question(cfg, ev_join) is None
# 空内容不发请求
assert P._resolve_ai_question(cfg, QueQiaoEvent.from_dict(
    {"event_name":"PlayerChatEvent","message":"ai"})) is None
# 关掉总开关后不触发
cfg_off = SC.from_dict({"server":{"server_name":"S"},"enable_ai_chat":False})
assert P._resolve_ai_question(cfg_off, ev_chat) is None
print("OK  仅聊天前缀触发、指令事件不触发、旧配置项已彻底移除")

print("\n全部离线逻辑校验通过 ✅（含 AI 触发方式）")

print("=== 16. 导入路径与真实 AstrBot API 对齐 ===")
import astrbot.api as _api, astrbot.api.star as _star
# 桩的契约：astrbot.api 不提供 Context（真实情况亦然），Context 只在 astrbot.api.star
assert not hasattr(_api, "Context"), "桩失真：astrbot.api 不应有 Context"
assert hasattr(_star, "Context"), "Context 必须在 astrbot.api.star"
for _n in ("Star", "StarTools", "register"):
    assert hasattr(_star, _n), f"astrbot.api.star 缺少 {_n}"

# 静态核对 main.py 的实际导入语句，防止再写错来源模块
import re as _re, pathlib as _pathlib
_MAIN = _pathlib.Path(__file__).with_name("main.py").read_text(encoding="utf-8")
_imports = dict(_re.findall(r"^from (astrbot[\w\.]*) import ([^\n]+)$", _MAIN, _re.M))
assert "Context" in _imports.get("astrbot.api.star", ""), \
    "Context 必须从 astrbot.api.star 导入（astrbot.api 没有它）"
assert "Context" not in _imports.get("astrbot.api", ""), \
    "astrbot.api 不导出 Context，不能从那里导入"
assert "AstrBotConfig" in _imports.get("astrbot.api", ""), \
    "AstrBotConfig 应从 astrbot.api 导入"
print("OK  Context 来自 astrbot.api.star、AstrBotConfig 来自 astrbot.api，桩与真实 API 一致")

print("\n全部离线逻辑校验通过 ✅（含导入路径校验）")

print("=== 17. 目标会话位于模板项顶层（紧随 enabled） ===")
import json as _json
from core.models_config import ServerConfig as _SC

# (a) 新位置：模板项顶层 target_sessions 必须被正确解析
_c = _SC.from_dict({"enabled": True, "target_sessions": ["aiocqhttp:GroupMessage:123"]})
assert _c.target_sessions == ["aiocqhttp:GroupMessage:123"], _c.target_sessions

# (b) 兼容旧位置：早期写在 message 子对象内仍要生效，防止旧配置失效
_c = _SC.from_dict({"message": {"target_sessions": ["aiocqhttp:GroupMessage:456"]}})
assert _c.target_sessions == ["aiocqhttp:GroupMessage:456"], _c.target_sessions

# (c) 两处都存在时以顶层为准
_c = _SC.from_dict({
    "target_sessions": ["aiocqhttp:GroupMessage:new"],
    "message": {"target_sessions": ["aiocqhttp:GroupMessage:old"]},
})
assert _c.target_sessions == ["aiocqhttp:GroupMessage:new"], _c.target_sessions

# (d) 两处都没有 → 空列表（插件仍能连接，只是无处转发）
assert _SC.from_dict({}).target_sessions == []

# (e) 兼容字符串形态（WebUI 输入框可能给 JSON 串或逗号分隔）
_c = _SC.from_dict({"target_sessions": "aiocqhttp:GroupMessage:1,aiocqhttp:GroupMessage:2"})
assert _c.target_sessions == ["aiocqhttp:GroupMessage:1", "aiocqhttp:GroupMessage:2"], _c.target_sessions

# (f) schema 结构守卫：target_sessions 必须在模板项顶层、紧随 enabled 之后，
#     且 message 子对象内不得残留同名键（否则 WebUI 会出现两个同名输入框）
def _msg_items(server_items):
    """把消息类配置的分组（format / forward / image）合并成一个视图。

    配置页把原先的 message 分组按功能拆成了三个分组，运行时仍按 message
    读取；测试里要按扁平键查找时用这个合并视图，避免逐个分组点名。
    """
    merged = {}
    for group in ("format", "forward", "image"):
        node = server_items.get(group)
        if isinstance(node, dict):
            merged.update(node.get("items") or {})
    return merged


_schema = _json.loads(_pathlib.Path(__file__).with_name("_conf_schema.json").read_text(encoding="utf-8"))
_items = _schema["mc_servers"]["templates"]["server"]["items"]
_keys = list(_items.keys())
assert "target_sessions" in _items, "模板项顶层缺少 target_sessions"
assert _keys.index("target_sessions") == _keys.index("enabled") + 1, \
    f"target_sessions 必须紧跟 enabled 之后，实际顺序: {_keys}"
assert "target_sessions" not in _msg_items(_items), \
    "消息类分组内不应残留 target_sessions"
print("OK  新位置生效、旧位置兼容、顶层优先、schema 顺序正确且无重复键")

print("\n全部离线逻辑校验通过 ✅（含目标会话位置）")

print("=== 18. 转发回执（mark_option） ===")
import asyncio as _asyncio
import astrbot_plugin_minecraft_queqiao.services.message_bridge as _mb_mod
from astrbot_plugin_minecraft_queqiao.core.models_config import ServerConfig as _S2
_MB = _mb_mod.MessageBridge

class _Bot:
    """模拟 aiocqhttp 客户端：真实入口是 call_action(action, **params)。"""
    def __init__(self, supports=True, fail=False):
        self.calls = []
        self._supports = supports
        self._fail = fail
    async def call_action(self, action, **params):
        if not self._supports or action != "set_msg_emoji_like":
            raise RuntimeError(f"unsupported action: {action}")
        if self._fail:
            raise RuntimeError("boom")
        self.calls.append((params.get("message_id"), params.get("emoji_id")))

class _MsgObj:
    def __init__(self, mid): self.message_id = mid

class _Ev:
    def __init__(self, bot, mid="12345"):
        self.bot = bot
        self.message_obj = _MsgObj(mid)
        self.unified_msg_origin = "umo:GroupMessage:123"
        self.sent = []
    async def send(self, chain): self.sent.append(chain)

class _MarkContext:
    """桩：文本回执改为主动发送（context.send_message），不再借用事件回复。"""
    def __init__(self): self.sent = []
    async def send_message(self, umo, chain):
        self.sent.append((umo, chain))
        return True

def _run(coro): return _asyncio.new_event_loop().run_until_complete(coro)

_bridge = _MB(context=_MarkContext())

# (a) emoji 模式：走平台接口贴表情，且不额外发文本
_bot = _Bot(); _ev = _Ev(_bot)
cfg = _S2.from_dict({"message": {"mark_option": "emoji"}})
assert cfg.mark_option == "emoji"
_run(_bridge.mark_relayed(_ev, cfg))
assert _bot.calls == [("12345", "124")], _bot.calls   # 默认 👌 = EMOJI_OK_GESTURE(124)
assert _ev.sent == [], "emoji 模式不应再发文本"

# (b) text 模式：发一条 ✅ 文本，且不贴表情
_bot2 = _Bot(); _ev2 = _Ev(_bot2)
cfg2 = _S2.from_dict({"message": {"mark_option": "text"}})
_run(_bridge.mark_relayed(_ev2, cfg2))
assert len(_bridge.context.sent) == 1, _bridge.context.sent
assert _bridge.context.sent[0][1].chain[0].text.startswith("✅"), _bridge.context.sent[0]
assert _bot2.calls == [], "text 模式不应贴表情"

# (c) none 模式：什么都不做
_bot3 = _Bot(); _ev3 = _Ev(_bot3)
_run(_bridge.mark_relayed(_ev3, _S2.from_dict({"message": {"mark_option": "none"}})))
assert _bot3.calls == [] and _ev3.sent == []

# (d) 平台不支持（无 bot / 无接口）→ 静默跳过，且**不**回退成文本刷屏
_ev4 = _Ev(bot=None)
_run(_bridge.mark_relayed(_ev4, _S2.from_dict({"message": {"mark_option": "emoji"}})))
assert _ev4.sent == [], "不支持的平台不应回退成文本"
_ev5 = _Ev(_Bot(supports=False))
_run(_bridge.mark_relayed(_ev5, _S2.from_dict({"message": {"mark_option": "emoji"}})))
assert _ev5.sent == []

# (e) 贴表情抛异常不得向上传播（回执失败不能影响转发）
_ev6 = _Ev(_Bot(fail=True))
_run(_bridge.mark_relayed(_ev6, _S2.from_dict({"message": {"mark_option": "emoji"}})))

# (f) 非法值回落到默认 emoji
assert _S2.from_dict({"message": {"mark_option": "bogus"}}).mark_option == "emoji"

# (g) 自定义回执表情 ID：配置后必须逐字使用用户填的 ID
_bot7 = _Bot(); _ev7 = _Ev(_bot7)
cfg7 = _S2.from_dict({"message": {"mark_option": "emoji", "mark_emoji_id": "2705"}})
assert cfg7.mark_emoji_id == 2705
_run(_bridge.mark_relayed(_ev7, cfg7))
assert _bot7.calls == [("12345", "2705")], _bot7.calls

# (h) 表情 ID 缺省/非法/数字形态 → 一律安全回落到默认 👌(124)
for raw, expect in [(None, 124), ("", 124), ("abc", 124), (76, 76), ("76", 76), (124, 124)]:
    payload = {} if raw is None else {"mark_emoji_id": raw}
    got = _S2.from_dict({"message": payload}).mark_emoji_id
    assert got == expect, (raw, got)
from astrbot_plugin_minecraft_queqiao.core.constants import (
    EMOJI_LOVE,
    EMOJI_OK_GESTURE,
    EMOJI_ROSE,
    EMOJI_THUMBS_UP,
)
assert (EMOJI_OK_GESTURE, EMOJI_THUMBS_UP, EMOJI_LOVE, EMOJI_ROSE) == (124, 76, 66, 63), \
    (EMOJI_OK_GESTURE, EMOJI_THUMBS_UP, EMOJI_LOVE, EMOJI_ROSE)
print("OK  emoji 贴表情 / text 文本 / none 静默，不支持平台与异常均安全降级")
print("OK  回执表情 ID 可配置（默认 124 👌），非法输入回落默认值；"
      "表情常量 = 👌124 / 👍76 / ❤️66 / 🌹63")

print("\n全部离线逻辑校验通过 ✅（含转发回执）")

print("=== 19. 成就文本降级链（display_text / display_name） ===")
from astrbot_plugin_minecraft_queqiao.core.models import QueQiaoAchievement as _Ach

# (***) 实测 payload 回归：鹊桥推送的字段名是 `translation`，**不是**文档写的 `translate`。
# 曾因只读 `translate` 导致真实事件恒为空，进而整条成就消息丢失。
# 此断言钉死实测形态，防止再被文档带偏。
_REAL = {
    "key": "minecraft:story/lava_bucket",
    "display": {
        "title": {"key": "advancements.story.lava_bucket.title", "args": [], "text": "Hot Stuff"},
        "description": {"key": "advancements.story.lava_bucket.description", "args": [],
                        "text": "Fill a Bucket with lava"},
        "frame": "task",
    },
    "translation": {
        "key": "chat.type.advancement.task",
        "args": [
            {"key": None, "args": None, "text": "Steve"},
            {"key": "chat.square_brackets",
             "args": [{"key": "advancements.story.lava_bucket.title", "args": [],
                       "text": "Hot Stuff"}],
             "text": "[Hot Stuff]"},
        ],
        "text": "Steve has made the advancement [Hot Stuff]",
    },
}
_r = _Ach.from_dict(_REAL)
assert _r.translate.text == "Steve has made the advancement [Hot Stuff]", _r.translate.text
assert _r.display_text == "Steve has made the advancement [Hot Stuff]", _r.display_text
assert _r.key == "minecraft:story/lava_bucket", _r.key
assert _r.frame == "task", _r.frame

# 文档写法 `translate` 仍需兼容（老版本鹊桥/其它实现）
_r_doc = _Ach.from_dict({"key": "k", "translate": {"text": "旧字段写法"}})
assert _r_doc.translate.text == "旧字段写法", _r_doc.translate.text

# (a) 未开启翻译：translation 是空壳，但 display.title 有值 → 必须取到成就名。
_a1 = _Ach.from_dict({
    "key": "minecraft:husbandry/sweet_dreams",
    "display": {"title": "Sweet Dreams", "frame": "goal"},
    "translate": {"key": "chat.type.advancement.goal", "args": [], "text": ""},
})
assert _a1.display_text == "Sweet Dreams", _a1.display_text

# (b) 0.4.1+ 开启翻译：优先整句事件文本
_a2 = _Ach.from_dict({"key": "k", "translate": {"text": "A 达成了进度 [甜美的梦]"}})
assert _a2.display_text == "A 达成了进度 [甜美的梦]", _a2.display_text

# (c) 0.4.0- 旧版：回退 text（0.4.1+ 已移除该字段，但仍需兼容老版本鹊桥）
_a3 = _Ach.from_dict({"key": "k", "text": "A has made the advancement [Sweet Dreams]"})
assert _a3.display_text == "A has made the advancement [Sweet Dreams]", _a3.display_text

# (d) Spigot 仅含 key：display_text 为空（调用方据此走 display_name 兜底）
_a4 = _Ach.from_dict({"key": "minecraft:husbandry/sweet_dreams"})
assert _a4.display_text == "", _a4.display_text
assert _a4.display_name == "minecraft:husbandry/sweet_dreams", _a4.display_name

# (e) title 是 Translate 空壳 → 回落翻译键，仍好过空串
_a5 = _Ach.from_dict({"key": "k", "display": {
    "title": {"key": "advancements.husbandry.sweet_dreams.title", "args": [], "text": ""}}})
assert _a5.title == "advancements.husbandry.sweet_dreams.title", _a5.title

# (f) 优先级：display_name 取 title 优先于整句文本（它只要「成就叫什么」）
_a6 = _Ach.from_dict({"key": "k", "text": "整句事件文本",
                      "display": {"title": "Sweet Dreams", "frame": "goal"}})
assert _a6.display_name == "Sweet Dreams", _a6.display_name
assert _a6.display_text == "整句事件文本", _a6.display_text

# (g) 畸形输入不得抛异常（防御式解析契约）
for _bad in (None, [], "str", 42, {"display": "not-a-dict"}, {"display": {"title": None}}):
    _Ach.from_dict(_bad)
print("OK  translate.text / text / display.title / key 四级降级，畸形输入安全")

# (h) 端到端：转发文案不得再出现无信息量的「达成成就」
_bcfg = _S2.from_dict({"server": {"server_name": "S"},
                       "message": {"target_sessions": ["umo:GroupMessage:1"],
                                   "forward_achievement_to_astrbot": True}})
_br = _MB(context=None)
_ev_ach = QueQiaoEvent.from_dict({
    "event_name": "PlayerAchievementEvent", "post_type": "notice",
    "player": {"nickname": "Steve"},
    "achievement": {"key": "minecraft:husbandry/sweet_dreams",
                    "display": {"title": "Sweet Dreams", "frame": "goal"}}})
_text = _br.format_event(_bcfg, _ev_ach)
assert _text == "[MC] 🏆 Steve 达成了成就 Sweet Dreams", _text
assert "Sweet Dreams" in _text, _text

# 玩家名兜底：连成就信息都没有时才用「<玩家> 达成了成就」
_ev_bare = QueQiaoEvent.from_dict({
    "event_name": "PlayerAchievementEvent", "player": {"nickname": "Steve"},
    "achievement": {}})
_bare = _br.format_event(_bcfg, _ev_bare)
assert _bare == "[MC] 🏆 Steve 达成了成就", _bare

# 未开翻译 + display.title：成就名有了但整句不含玩家名 → 必须补上玩家名
# （线上曾出现「🏆 Getting an Upgrade」缺名字）
_ev_nick = QueQiaoEvent.from_dict({
    "event_name": "PlayerAchievementEvent", "player": {"nickname": "Steve"},
    "achievement": {"key": "minecraft:story/upgrade_tools",
                    "display": {"title": {"text": "Getting an Upgrade",
                                          "key": "advancements.story.upgrade_tools.title",
                                          "args": []},
                                "frame": "task"}}})
_nick = _br.format_event(_bcfg, _ev_nick)
assert _nick == "[MC] 🏆 Steve 达成了成就 Getting an Upgrade", _nick

# 开翻译：整句已含玩家名 → 不得重复拼接
_ev_tr = QueQiaoEvent.from_dict({
    "event_name": "PlayerAchievementEvent", "player": {"nickname": "Steve"},
    "achievement": {"key": "k", "translation": {
        "key": "chat.type.advancement.task", "args": [],
        "text": "Steve has made the advancement [Hot Stuff]"}}})
_tr = _br.format_event(_bcfg, _ev_tr)
assert _tr == "[MC] 🏆 Steve has made the advancement [Hot Stuff]", _tr
assert _tr.count("Steve") == 1, _tr   # 关键：不重复

# should_forward 仍受开关控制（关闭时不转发，避免兜底文案掩盖配置问题）
_off = _S2.from_dict({"server": {"server_name": "S"},
                      "message": {"target_sessions": ["umo:GroupMessage:1"],
                                  "forward_achievement_to_astrbot": False}})
assert _br.should_forward(_off, _ev_ach) is False
assert _br.should_forward(_bcfg, _ev_ach) is True
print("OK  未开翻译时补玩家名（🏆 Steve 达成了成就 Getting an Upgrade）")
print("OK  开翻译时整句已含玩家名，判重不重复拼接")
print("OK  成就转发开关仍生效（关闭时不转发）")

# 死亡/成就同样前置服务器标识：两台服务器指向同一会话时能区分来源
_bcfg_lbl = _S2.from_dict({"server": {"server_name": "S", "display_name": "生存服"},
                           "message": {"target_sessions": ["umo:GroupMessage:1"],
                                       "forward_achievement_to_astrbot": True,
                                       "forward_death_to_astrbot": True}})
_ev_death_lbl = QueQiaoEvent.from_dict({
    "event_name": "PlayerDeathEvent", "post_type": "notice",
    "player": {"nickname": "Steve"}, "death": {"text": "Steve was slain by Zombie"}})
assert _br.format_event(_bcfg_lbl, _ev_death_lbl) == "[生存服] 💀 Steve was slain by Zombie", \
    _br.format_event(_bcfg_lbl, _ev_death_lbl)
assert _br.format_event(_bcfg_lbl, _ev_ach) == "[生存服] 🏆 Steve 达成了成就 Sweet Dreams", \
    _br.format_event(_bcfg_lbl, _ev_ach)
assert _br.format_event(_bcfg, _ev_death_lbl) == "[MC] 💀 Steve was slain by Zombie", \
    _br.format_event(_bcfg, _ev_death_lbl)
print("OK  死亡/成就转发前置服务器标识（[生存服] / [MC] 可区分来源）")

print("\n全部离线逻辑校验通过 ✅（含成就文本降级链）")

print("=== 20. 服务器显示名称与格式占位符 ===")
from astrbot_plugin_minecraft_queqiao.core.models_config import ServerConfig as _S3
from astrbot_plugin_minecraft_queqiao.services.message_bridge import MessageBridge as _MB3

# (a) 取值链必须区分开：
#     server_label  <- 消息格式 {display_name}：display_name → display_name_default（默认 MC）→ 空串
#     display_name  <- 状态/列表文案：同链再回退 server_name / 未知
_sn = _S3.from_dict({"server": {"server_name": "survival", "display_name": "生存服"}})
assert _sn.display_name == "生存服"
assert _sn.server_label == "生存服" and _sn.display_label == "生存服"
# display_name 优先级最高，永远压过默认值
assert _S3.from_dict({"server": {"server_name": "s", "display_name": "生存服",
    "display_name_default": "MC2"}}).server_label == "生存服"
# 什么都不填：{display_name} 用默认值 MC（线上反馈的期望效果），状态/列表同链取 MC
_sn2 = _S3.from_dict({"server": {"server_name": "survival"}})
assert _sn2.display_name == ""
assert _sn2.server_label == "MC", f"留空应取默认值 MC，实际 {_sn2.server_label!r}"
assert _sn2.display_label == "MC"
# 默认值可自定义
assert _S3.from_dict({"server": {"server_name": "s", "display_name_default": "本服"}})\
    .server_label == "本服"
# 显式清空默认值（display_name_default=""）才输出空串——唯一的无前缀途径
_sn3 = _S3.from_dict({"server": {"server_name": "s", "display_name_default": ""}})
assert _sn3.server_label == ""
assert _sn3.display_label == "s"  # label 空时孤立文案回退 server_name
# 默认配置与 conf 模板对齐（server_name 缺省回落 Server）；
# 「未知」仅在 label 与 server_name 全空时出现（该配置会被 main 层跳过并告警）
assert _S3.from_dict({}).server_label == "MC" and _S3.from_dict({}).display_label == "MC"
assert _S3.from_dict({"server": {"server_name": "", "display_name_default": ""}})\
    .display_label == "未知"
# 显示名称只影响展示，不得污染握手 Header（x-self-name 必须仍是 server_name）
assert _sn.forward_headers["x-self-name"] == "survival", _sn.forward_headers
# 纯空白的 display_name 视为未填写 -> 走默认值
assert _S3.from_dict({"server": {"server_name": "s", "display_name": "   "}}).server_label == "MC"
# 纯空白的默认值视为已清空 -> 空串
assert _S3.from_dict({"server": {"server_name": "s", "display_name_default": "  "}})\
    .server_label == ""
# 非字符串形态（WebUI 误填数字）也要安全收敛
assert _S3.from_dict({"server": {"server_name": "s", "display_name": 123}}).server_label == "123"
assert _S3.from_dict({"server": {"server_name": "s", "display_name_default": 66}})\
    .server_label == "66"

# (b) MC → 外部：{display_name} 取显示名称（中文可直接渲染）
_sent3 = []
class _Ctx4:
    async def send_message(self, umo, chain):
        _sent3.append(chain.chain[0].text); return True
_br4 = _MB3(_Ctx4())
_cfg4 = _S3.from_dict({"server": {"server_name": "survival", "display_name": "生存服"},
    "message": {"target_sessions": ["umo:GroupMessage:9"], "forward_chat_to_astrbot": True,
                "forward_chat_format": "[{display_name}] <{player}> {message}"}})
_ev4 = QueQiaoEvent.from_dict({"event_name": "PlayerChatEvent", "message": "大家好",
                               "player": {"nickname": "Steve"}})
assert _br4.format_event(_cfg4, _ev4) == "[生存服] <Steve> 大家好", \
    _br4.format_event(_cfg4, _ev4)
# 未填显示名称时用默认值 MC（线上反馈期望：[MC]<玩家名> 消息），
# 而不是回退英文 server_name
_cfg4b = _S3.from_dict({"server": {"server_name": "survival"},
    "message": {"forward_chat_format": "[{display_name}]<{player}> {message}"}})
assert _br4.format_event(_cfg4b, _ev4) == "[MC]<Steve> 大家好", \
    _br4.format_event(_cfg4b, _ev4)
# 显式清空默认值才输出空串（无前缀效果）
_cfg4c = _S3.from_dict({"server": {"server_name": "survival", "display_name_default": ""},
    "message": {"forward_chat_format": "{display_name}<{player}> {message}"}})
assert _br4.format_event(_cfg4c, _ev4) == "<Steve> 大家好"
# 只用 {player}/{message} 的旧格式必须继续可用（向后兼容，显式配置即生效）
_cfg_old = _S3.from_dict({"message": {"forward_chat_format": "<{player}> {message}"}})
assert _br4.format_event(_cfg_old, _ev4) == "<Steve> 大家好"
# 新默认格式与 conf 模板对齐：[{display_name}]{player}: {message}
# （什么都不填时 {display_name} = 默认值 MC，开箱即显示 [MC]Steve: 大家好）
assert _S3.from_dict({}).forward_chat_format == "[{display_name}]{player}: {message}"
assert _br4.format_event(_S3.from_dict({}), _ev4) == "[MC]Steve: 大家好"

# (c) 外部 → MC：{display_name} 走取值链、{server_name} 始终为原始 ID
_fmt = _cfg4.broadcast_format
_rendered = _fmt.format(platform="aiocqhttp", sender="群友A",
                        message="你好", display_name=_cfg4.server_label,
                        server_name="survival")
assert _rendered == "[aiocqhttp]群友A: 你好", _rendered  # 默认格式与 conf 模板一致
_rendered2 = "[{display_name}/{server_name}] {sender}: {message}".format(
    platform="aiocqhttp", sender="群友A", message="你好",
    display_name=_cfg4.server_label, server_name="survival")
assert _rendered2 == "[生存服/survival] 群友A: 你好", _rendered2
# 留空名称时 {display_name} 为默认值 MC，而 {server_name} 仍能取到原始 ID（排障兜底手段）
_rendered3 = "[{display_name}|{server_name}] {sender}: {message}".format(
    platform="aiocqhttp", sender="群友A", message="你好",
    display_name=_sn2.server_label, server_name="survival")
assert _rendered3 == "[MC|survival] 群友A: 你好", _rendered3

# (d) schema 守卫：display_name / display_name_default 必须在 server 子对象内、
#     紧邻排列，且两个格式串的 hint 都要提到 {display_name}，否则 WebUI 里用户无从得知
import json as _json3
_sh = _json3.loads(_pathlib.Path(__file__).with_name("_conf_schema.json").read_text(encoding="utf-8"))
_sitems = _sh["mc_servers"]["templates"]["server"]["items"]["server"]["items"]
_sk = list(_sitems.keys())
assert "display_name" in _sitems, "server 子对象缺少 display_name"
assert _sk.index("display_name") == _sk.index("server_name") + 1, \
    f"display_name 必须紧跟 server_name，实际顺序: {_sk}"
assert _sitems["display_name"]["default"] == ""
assert "display_name_default" in _sitems, "server 子对象缺少 display_name_default"
assert _sk.index("display_name_default") == _sk.index("display_name") + 1, \
    f"display_name_default 必须紧跟 display_name，实际顺序: {_sk}"
assert _sitems["display_name_default"]["default"] == "MC", \
    "显示名称默认值必须与代码默认一致（MC）"
_mitems = _msg_items(_sh["mc_servers"]["templates"]["server"]["items"])
assert "{display_name}" in _mitems["forward_chat_format"]["hint"], \
    "forward_chat_format 的 hint 必须说明 {display_name}"
assert "{display_name}" in _mitems["broadcast_format"]["hint"], \
    "broadcast_format 的 hint 必须说明 {display_name}"
print("OK  取值链 display_name→默认值(MC)→空串 可测、不污染握手 Header、旧格式向后兼容")
print("OK  两个方向的 {display_name} 均走取值链，{server_name} 保留原始 ID，schema 已同步")

# (e) 复现线上反馈：什么都不填 + `[{display_name}]<{player}> {message}`
#     期望显示 [MC]<Steve> 测试空服务器（默认值 MC，而非英文 server_name）
_live = _S3.from_dict({"server": {"server_name": "Server", "display_name": ""},
    "message": {"forward_chat_format": "[{display_name}]<{player}> {message}"}})
_ev_live = QueQiaoEvent.from_dict({"event_name": "PlayerChatEvent",
    "message": "测试空服务器", "player": {"nickname": "Steve"}})
_live_out = _br4.format_event(_live, _ev_live)
assert _live_out == "[MC]<Steve> 测试空服务器", _live_out
assert "Server" not in _live_out, f"未填显示名称时不应回退成 server_name: {_live_out}"
# 不带字面量方括号时直接得到 [MC] 前缀以外的形态（默认值原样参与格式化）
_live_clean = _S3.from_dict({"server": {"server_name": "Server", "display_name": ""},
    "message": {"forward_chat_format": "{display_name}<{player}> {message}"}})
assert _br4.format_event(_live_clean, _ev_live) == "MC<Steve> 测试空服务器"
# 默认值可自定义（如改成本服）
_live_dft = _S3.from_dict({"server": {"server_name": "Server", "display_name_default": "本服"},
    "message": {"forward_chat_format": "[{display_name}]<{player}> {message}"}})
assert _br4.format_event(_live_dft, _ev_live) == "[本服]<Steve> 测试空服务器"
# 想要无前缀：把默认值也显式清空（格式串里的字面量方括号仍由用户自己掌控）
_live_nopfx = _S3.from_dict({"server": {"server_name": "Server", "display_name_default": ""},
    "message": {"forward_chat_format": "{display_name}<{player}> {message}"}})
assert _br4.format_event(_live_nopfx, _ev_live) == "<Steve> 测试空服务器"
# 填上显示名称后同一条格式串正常带前缀
_live_named = _S3.from_dict({"server": {"server_name": "Server", "display_name": "生存服"},
    "message": {"forward_chat_format": "[{display_name}]<{player}> {message}"}})
assert _br4.format_event(_live_named, _ev_live) == "[生存服]<Steve> 测试空服务器"
print("OK  什么都不填显示 [MC]（线上用例）、默认值可自定义、清空才无前缀")

# (f) 进出消息前置服务器标识（display_name → 默认值 → server_name），
#     多台服务器指向同一会话时能区分来源
_ev_j = QueQiaoEvent.from_dict({"event_name": "PlayerJoinEvent", "player": {"nickname": "Alex"}})
_ev_q = QueQiaoEvent.from_dict({"event_name": "PlayerQuitEvent", "player": {"nickname": "Alex"}})
assert _br4.format_event(_live_named, _ev_j) == "[生存服] 🟢 Alex 加入了服务器"
assert _br4.format_event(_live_named, _ev_q) == "[生存服] 🔴 Alex 离开了服务器"
# 未填 display_name：走默认值 MC
assert _br4.format_event(_live, _ev_j) == "[MC] 🟢 Alex 加入了服务器"
assert _br4.format_event(_live, _ev_q) == "[MC] 🔴 Alex 离开了服务器"
# 显示名称与默认值都清空：回退 server_name（仍能标识来源，不会退化回无标识）
_live_nolabel = _S3.from_dict({"server": {"server_name": "survival",
    "display_name_default": ""}})
assert _br4.format_event(_live_nolabel, _ev_j) == "[survival] 🟢 Alex 加入了服务器"
print("OK  进出消息前置服务器标识且保持同一条取值链")

print("\n全部离线逻辑校验通过 ✅（含服务器显示名称）")

print("=== 21. 状态/玩家列表使用显示名称 ===")
from astrbot_plugin_minecraft_queqiao.services.renderer import InfoRenderer as _IR
from astrbot_plugin_minecraft_queqiao.core.models import ServerStatus as _SS

# 未传 label -> 沿用 server_name（旧调用行为不变）
assert "服务器 svr1 状态获取失败" in _IR.format_status("svr1", None)
assert "👥 服务器 svr1 当前没有玩家在线" == _IR.format_player_list("svr1", [])
assert "无法获取服务器 svr1 的玩家列表" in _IR.format_player_list("svr1", None)

# 传 label -> 展示中文显示名称
_st = _SS.from_dict({"server_type": "Fabric", "server_version": "1.20.1",
                     "players": {"online": 2, "max": 20}})
_out = _IR.format_status("svr1", _st, "生存服")
assert "📊 服务器状态：生存服" in _out, _out
assert "svr1" not in _out, f"展示文案不应再出现裸 server_name: {_out}"
assert "👥 服务器 生存服 在线 1 人：\nSteve" == _IR.format_player_list("svr1", ["Steve"], "生存服")
assert "无法获取服务器 生存服 的玩家列表" in _IR.format_player_list("svr1", None, "生存服")
# 失败提示同样走显示名称
assert "服务器 生存服 状态获取失败" in _IR.format_status("svr1", None, "生存服")
print("OK  状态/列表/失败提示均优先显示中文名称，缺省仍回退 server_name")

print("\n全部离线逻辑校验通过 ✅（含状态/列表显示名称）")

print("=== 22. conf 模板与代码默认值一致（防漂移守卫） ===")
import json as _json4
_sh4 = _json4.loads(
    _pathlib.Path(__file__).with_name("_conf_schema.json").read_text(encoding="utf-8")
)
_tpl4 = _sh4["mc_servers"]["templates"]["server"]["items"]

def _flat_defaults4(items, prefix=()):
    """展开 schema 子对象，产出 ((分组..., 键), default)。"""
    for _k, _v in items.items():
        if _v.get("type") == "object":
            yield from _flat_defaults4(_v.get("items", {}), prefix + (_k,))
        else:
            yield prefix + (_k,), _v.get("default")

# schema 键与 ServerConfig 字段名不一致的少数映射
_alias4 = {
    ("cmd", "enabled"): "cmd_enabled",
    ("cmd", "rcon_enabled"): "rcon_fallback_enabled",
    ("cmd", "rcon_host"): "rcon_host",
    ("cmd", "rcon_port"): "rcon_port",
    ("cmd", "rcon_password"): "rcon_password",
    # 注：性能监控设置不在 conf schema 中（只在仪表盘内维护），故此处无对应别名
}
# 分组键 → 运行时属性名：直接用 models_config 的同一张映射表，避免两处漂移
from astrbot_plugin_minecraft_queqiao.core.models_config import (
    CONFIG_GROUP_ALIASES as _GA4,
)
for _g4, _leaves4 in _GA4.items():
    for _leaf4, _attr4 in _leaves4.items():
        _alias4[(_g4, _leaf4)] = _attr4
_code_defaults4 = _S2.from_dict({})  # 代码侧默认（含防御式兜底）
for _path4, _sd4 in _flat_defaults4(_tpl4):
    _field4 = _alias4.get(_path4, _path4[-1])
    assert hasattr(_code_defaults4, _field4), f"schema 项 {_path4} 无对应配置字段"
    _cv4 = getattr(_code_defaults4, _field4)
    if isinstance(_cv4, bool):
        assert (str(_sd4).lower() in ("true", "1")) == _cv4, (_path4, _sd4, _cv4)
    elif isinstance(_cv4, int):
        assert _sd4 is not None and int(_sd4) == _cv4, (_path4, _sd4, _cv4)
    elif isinstance(_cv4, list):
        assert [str(_x) for _x in (_sd4 or [])] == _cv4, (_path4, _sd4, _cv4)
    elif isinstance(_cv4, dict):
        # dict 字段（平台名称映射）：schema 侧是 `键=值` 条目列表，逐条解析后比对
        _parsed4: dict[str, str] = {}
        for _entry4 in _sd4 or []:
            _k4, _, _v4 = str(_entry4).partition("=")
            if _k4.strip() and _v4.strip():
                _parsed4[_k4.strip()] = _v4.strip()
        assert _parsed4 == _cv4, (_path4, _sd4, _cv4)
    else:
        assert str(_sd4) == str(_cv4), \
            f"conf 与代码默认值不一致: {'/'.join(_path4)}: schema={_sd4!r} code={_cv4!r}"

# 直接点名钉死本次对齐的三处，失配时报错一眼可见
from astrbot_plugin_minecraft_queqiao.core.constants import (
    DEFAULT_BROADCAST_FORMAT as _DBF4,
    DEFAULT_CHAT_FORMAT as _DCF4,
)
assert _DCF4 == "[{display_name}]{player}: {message}", _DCF4
assert _DBF4 == "[{platform}]{sender}: {message}", _DBF4
assert _S2.from_dict({}).server_name == "Server"
print("OK  conf 模板与代码默认值逐项核对一致"
      "（forward_chat_format / broadcast_format / server_name 等全部对齐）")

print("\n全部离线逻辑校验通过 ✅（含 conf↔代码默认值守卫）")

print("=== 23. API 超时语义：未知 ≠ 失败，禁止重发（AI 回复两遍的根因） ===")
import json as _json5
from astrbot_plugin_minecraft_queqiao.core.constants import (
    API_BROADCAST as _APIB5,
    API_RCON as _APIR5,
)
from astrbot_plugin_minecraft_queqiao.core.queqiao_client import (
    QueQiaoClient as _QC5,
    QueQiaoTimeout as _QT5,
)
from astrbot_plugin_minecraft_queqiao.core.server_manager import ServerInstance as _SI5

class _FakeWS5:
    """假 WebSocket：record 请求；reply 非空时延迟回一条响应。"""
    def __init__(self, client, reply=None, delay=0.01):
        self.client, self.reply, self.delay = client, reply, delay
        self.sent = []
    async def send(self, raw):
        payload = _json5.loads(raw)
        self.sent.append(payload)
        if self.reply is None:
            return
        resp = dict(self.reply)
        resp["echo"] = payload["echo"]
        async def _reply():
            await asyncio.sleep(self.delay)
            await self.client._dispatch(_json5.dumps(resp))
        asyncio.get_running_loop().create_task(_reply())

_cfg5 = _S2.from_dict({"server": {"server_name": "S"}})
_cli5 = _QC5(_cfg5)

# (a) 未连接 → 直接 None（确定未投递，不抛超时）
assert asyncio.run(_cli5.call_api(_APIB5, {})) is None

# (b) 发送成功 + 鹊桥回 SUCCESS → 拿到响应 dict
_cli5._connected = True
_cli5._ws = _FakeWS5(_cli5, reply={"post_type": "response", "status": "SUCCESS", "code": 200})
_res5 = asyncio.run(_cli5.call_api(_APIB5, {"message": []}, timeout=1))
assert _res5 and _res5.get("status") == "SUCCESS", _res5

# (c) 发送成功 + 鹊桥明确报错 → 返回错误 dict（确定失败，可安全换通道）
_cli5._ws = _FakeWS5(_cli5, reply={"post_type": "response", "status": "ERROR", "code": 500})
_res5e = asyncio.run(_cli5.call_api(_APIB5, {"message": []}, timeout=1))
assert _res5e is not None and _res5e.get("status") != "SUCCESS", _res5e

# (d) 发送成功 + 无响应 → 抛 QueQiaoTimeout（结果未知，禁止据此重发）
_cli5._ws = _FakeWS5(_cli5)
try:
    asyncio.run(_cli5.call_api(_APIB5, {"message": []}, timeout=0.05))
    raise AssertionError("超时必须抛 QueQiaoTimeout")
except _QT5 as _exc5:
    assert "broadcast" in str(_exc5), str(_exc5)

# (e) broadcast：吞掉超时并按「已投递」返回 True（上层不会重发造成两遍）
_cli5._ws = _FakeWS5(_cli5)
assert asyncio.run(_cli5.broadcast("hi")) is True
# 明确报错时仍如实返回 False
_cli5._ws = _FakeWS5(_cli5, reply={"post_type": "response", "status": "ERROR"})
assert asyncio.run(_cli5.broadcast("hi")) is False

# (f) send_private_message：超时向上抛，由调用方决策（不得静默当失败）
_cli5._ws = _FakeWS5(_cli5)
try:
    asyncio.run(_cli5.send_private_message("hi", nickname="X"))
    raise AssertionError("私聊超时必须向上抛 QueQiaoTimeout")
except _QT5:
    pass

# (g) execute_command：鹊桥超时不得走 RCON 兜底（指令会执行两遍）
class _CliStub5:
    def __init__(self, connected=True):
        self.connected = connected
    async def send_rcon_command(self, cmd):
        raise _QT5(_APIR5, 10)
class _RconStub5:
    def __init__(self):
        self.enabled = True
        self.calls = []
    async def execute(self, cmd):
        self.calls.append(cmd)
        return "rcon-out"
_inst5 = _SI5(_cfg5)
_inst5.client = _CliStub5()
_rcon5 = _RconStub5()
_inst5.rcon = _rcon5
assert asyncio.run(_inst5.execute_command("time set day")) is None
assert _rcon5.calls == [], f"超时不得走 RCON 兜底: {_rcon5.calls}"

# (h) 确定失败（未连接）时 RCON 兜底仍然生效——原有行为不受影响
_inst5.client = _CliStub5(connected=False)
_rcon5b = _RconStub5()
_inst5.rcon = _rcon5b
assert asyncio.run(_inst5.execute_command("list")) == "rcon-out"
assert _rcon5b.calls == ["list"], _rcon5b.calls
print("OK  超时=未知（不重发）：私聊超时不再广播兜底、RCON 超时不再直连兜底；"
      "确定失败时兜底不受影响")

print("\n=== 24. 平台名称映射（platform_names → {platform}） ===")
from astrbot_plugin_minecraft_queqiao.core.models_config import (
    ServerConfig as _S6,
)

# (a) 解析：列表条目 `原始平台名=显示名`，空白容忍、坏条目忽略、重复键取最后一条
_cfg6 = _S6.from_dict({"message": {"platform_names": [
    "aiocqhttp=QQ", "  telegram = 电报 ", "bad-entry", "=空键", "空值=",
    "discord=DC", "discord=Discord",
]}})
assert _cfg6.platform_names == {
    "aiocqhttp": "QQ", "telegram": "电报", "discord": "Discord"
}, _cfg6.platform_names

# (b) 兼容形态：JSON 对象字符串 / 逗号分隔字符串 / dict / 非法值
assert _S6.from_dict({"message": {"platform_names": '{"aiocqhttp":"QQ","qq_official":"官方QQ"}'}})\
    .platform_names == {"aiocqhttp": "QQ", "qq_official": "官方QQ"}
assert _S6.from_dict({"message": {"platform_names": "aiocqhttp=QQ,telegram=电报"}})\
    .platform_names == {"aiocqhttp": "QQ", "telegram": "电报"}
assert _S6.from_dict({"message": {"platform_names": {"aiocqhttp": "QQ", "x": ""}}})\
    .platform_names == {"aiocqhttp": "QQ"}
assert _S6.from_dict({"message": {"platform_names": 123}}).platform_names == {}
# 默认自带 aiocqhttp=QQ 示例（开箱即用）；显式删空列表 = 不改写
assert _S6.from_dict({}).platform_names == {"aiocqhttp": "QQ"}, \
    "默认必须自带 aiocqhttp=QQ 示例"
assert _S6.from_dict({"message": {"platform_names": []}}).platform_names == {}, \
    "显式删空列表必须关闭改写"

# (c) 取名语义：精确匹配 → 忽略大小写兜底 → 未命中原样返回
_cfg6b = _S6.from_dict({"message": {"platform_names": ["aiocqhttp=QQ", "Telegram=电报"]}})
assert _cfg6b.platform_display_name("aiocqhttp") == "QQ"
assert _cfg6b.platform_display_name("AIOCQHTTP") == "QQ", "忽略大小写兜底"
assert _cfg6b.platform_display_name("telegram") == "电报"
assert _cfg6b.platform_display_name("discord") == "discord", "未命中原样返回"
assert _cfg6b.platform_display_name("") == "", "空平台名不炸"
# 默认配置开箱即用：aiocqhttp 显示为 QQ，其它平台保持原名
assert _S6.from_dict({}).platform_display_name("aiocqhttp") == "QQ", \
    "默认示例 aiocqhttp=QQ 必须生效"
assert _S6.from_dict({}).platform_display_name("discord") == "discord"
# 显式删空列表后恢复不改写
assert _S6.from_dict({"message": {"platform_names": []}})\
    .platform_display_name("aiocqhttp") == "aiocqhttp", "删空后必须恢复原名"

# (d) 端到端：{platform} 经映射后进 broadcast_format（aiocqhttp → QQ）
_out6 = "[{platform}]{sender}: {message}".format(
    platform=_cfg6b.platform_display_name("aiocqhttp"),
    sender="群友A", message="你好",
    display_name=_cfg6b.server_label, server_name="S",
)
assert _out6 == "[QQ]群友A: 你好", _out6

# (e) schema 守卫：platform_names 在 message 分组内紧随 broadcast_format，
#     hint 必须说明条目格式与 {platform}，默认自带 aiocqhttp=QQ（删空 = 不改写）
_sh6 = json.loads(_pathlib.Path(__file__).with_name("_conf_schema.json").read_text(encoding="utf-8"))
_mitems6 = _msg_items(_sh6["mc_servers"]["templates"]["server"]["items"])
assert "platform_names" in _mitems6, "message 分组缺少 platform_names"
_mk6 = list(_mitems6.keys())
assert _mk6.index("platform_names") == _mk6.index("broadcast_format") + 1, \
    f"platform_names 必须紧跟 broadcast_format，实际顺序: {_mk6}"
assert _mitems6["platform_names"]["default"] == ["aiocqhttp=QQ"], \
    "schema 默认必须自带 aiocqhttp=QQ 示例"
assert "{platform}" in _mitems6["platform_names"]["hint"], \
    "platform_names 的 hint 必须说明作用于 {platform}"
assert "=" in _mitems6["platform_names"]["hint"], "hint 必须说明 原始平台名=显示名 格式"
print("OK  platform_names 解析/取名语义/默认示例 aiocqhttp=QQ/schema 同步 全部通过")

print("\n=== 25. 重连低频退避（reconnect 分组 + 两段式重连等待） ===")
from astrbot_plugin_minecraft_queqiao.core.queqiao_client import QueQiaoClient as _Q7
from astrbot_plugin_minecraft_queqiao.core.constants import (
    DEFAULT_LOW_FREQUENCY_INTERVAL as _LF_INT7,
    DEFAULT_LOW_FREQUENCY_THRESHOLD as _LF_TH7,
)

# (a) 默认值：前 30 次正常退避，第 31 次起进入低频（间隔 300s = 5 分钟）
_cfg7 = _S6.from_dict({})
assert _cfg7.reconnect_interval == 5 and _cfg7.max_reconnect == 0
assert _cfg7.low_frequency_threshold == 30, _cfg7.low_frequency_threshold
assert _cfg7.low_frequency_interval == 300, _cfg7.low_frequency_interval
assert _LF_TH7 == 30 and _LF_INT7 == 300, "常量默认必须与 schema/模型一致（30/300）"

# (b) 新分组解析：reconnect.* 生效，字符串/非法值防御式兜底
_cfg7b = _S6.from_dict({"reconnect": {
    "reconnect_interval": "10", "max_reconnect": "5",
    "low_frequency_threshold": "50", "low_frequency_interval": "300",
}})
assert _cfg7b.reconnect_interval == 10 and _cfg7b.max_reconnect == 5
assert _cfg7b.low_frequency_threshold == 50
assert _cfg7b.low_frequency_interval == 300
_cfg7c = _S6.from_dict({"reconnect": {
    "reconnect_interval": -3, "max_reconnect": -1,
    "low_frequency_threshold": -7, "low_frequency_interval": 0,
}})
assert _cfg7c.reconnect_interval == 1, "重连间隔下限 1"
assert _cfg7c.max_reconnect == 0, "最大重连次数下限 0"
assert _cfg7c.low_frequency_threshold == 0, "阈值下限 0（0=关闭低频）"
assert _cfg7c.low_frequency_interval == 1, "低频间隔下限 1"
assert _S6.from_dict({"reconnect": {"low_frequency_threshold": "abc"}})\
    .low_frequency_threshold == 30, "非法阈值回落默认"

# (c) 旧配置兼容：重连项曾位于 server 子对象内，必须继续生效；新分组优先
_cfg7d = _S6.from_dict({"server": {"reconnect_interval": 7, "max_reconnect": 9}})
assert _cfg7d.reconnect_interval == 7 and _cfg7d.max_reconnect == 9, "旧位置必须生效"
_cfg7e = _S6.from_dict({
    "server": {"reconnect_interval": 7, "max_reconnect": 9},
    "reconnect": {"reconnect_interval": 11, "max_reconnect": 13},
})
assert _cfg7e.reconnect_interval == 11 and _cfg7e.max_reconnect == 13, "新分组优先"

# (d) 两段式退避：_reconnect_wait 纯函数
_rw7 = _Q7._reconnect_wait
# 默认配置：第 1 次 5s → 第 6 次 30s → 第 12 次 60s（封顶）→ 第 30 次仍退避段
assert _rw7(1, _cfg7) == (5, "退避")
assert _rw7(6, _cfg7) == (30, "退避")
assert _rw7(12, _cfg7) == (60, "退避")
assert _rw7(30, _cfg7) == (60, "退避"), "第 30 次仍未超阈值"
assert _rw7(31, _cfg7) == (300, "低频"), "第 31 次起进入低频（默认 300s = 5 分钟）"
assert _rw7(999, _cfg7) == (300, "低频"), "低频段固定间隔不再递增"
# 自定义阈值与低频间隔：超过阈值即固定低频间隔
_cfg7f = _S6.from_dict({"reconnect": {
    "low_frequency_threshold": 2, "low_frequency_interval": 300,
}})
assert _rw7(2, _cfg7f) == (10, "退避"), "第 2 次仍在阈值内（线性退避）"
assert _rw7(3, _cfg7f) == (300, "低频"), "超过阈值后固定 300s"
# 阈值配 0 = 关闭低频：始终按退避段（封顶 60s）
_cfg7g = _S6.from_dict({"reconnect": {"low_frequency_threshold": 0}})
assert _rw7(1, _cfg7g) == (5, "退避")
assert _rw7(100, _cfg7g) == (60, "退避"), "关闭低频后永不进入低频段"
# 低频间隔可配小于退避峰值的值：超过阈值后立即换用低频间隔
_cfg7h = _S6.from_dict({"reconnect": {
    "low_frequency_threshold": 5, "low_frequency_interval": 20,
}})
assert _rw7(5, _cfg7h) == (25, "退避")
assert _rw7(6, _cfg7h) == (20, "低频")

# (e) schema 结构守卫：重连项必须从 server 子对象移出，
#     在模板项最底部单独成组（reconnect），默认 30/60
_sh7 = json.loads(_pathlib.Path(__file__).with_name("_conf_schema.json")
                  .read_text(encoding="utf-8"))
_items7 = _sh7["mc_servers"]["templates"]["server"]["items"]
_ikeys7 = list(_items7.keys())
assert _ikeys7[-1] == "reconnect", \
    f"reconnect 分组必须位于模板项最底部，实际顺序: {_ikeys7}"
_sitems7 = _items7["server"]["items"]
for _old7 in ("reconnect_interval", "max_reconnect",
              "low_frequency_threshold", "low_frequency_interval"):
    assert _old7 not in _sitems7, f"server 子对象不得再含 {_old7}"
_ritems7 = _items7["reconnect"]["items"]
assert _ritems7["low_frequency_threshold"]["default"] == 30, \
    "schema 阈值默认必须为 30"
assert _ritems7["low_frequency_interval"]["default"] == 300, \
    "schema 低频间隔默认必须为 300（5 分钟）"
assert _ritems7["reconnect_interval"]["default"] == 5
assert _ritems7["max_reconnect"]["default"] == 0
assert "30" in _ritems7["low_frequency_threshold"]["hint"], \
    "阈值 hint 必须说明默认 30"
print("OK  重连配置独立成组置底、默认 30 次后进入低频、低频间隔可自定义、旧配置兼容 全部通过")

print("\n=== 26. 图片转发到 MC（ChatImage 联动） ===")
from astrbot_plugin_minecraft_queqiao.services.message_bridge import (
    build_chatimage_code as _bcc,
    resolve_image_url as _riu,
)
from astrbot_plugin_minecraft_queqiao.core.constants import (
    DEFAULT_CHATIMAGE_NAME as _DCN26,
)

# (a) 代码生成：[[CICode,url=...,name=...]]，name 缺省/留空回落「图片」
assert _DCN26 == "图片"
assert _bcc("https://gchat.qpic.cn/a/b.png") == \
    "[[CICode,url=https://gchat.qpic.cn/a/b.png,name=图片]]"
assert _bcc("https://x/y.png", "QQ图片") == \
    "[[CICode,url=https://x/y.png,name=QQ图片]]"
assert _bcc("https://x/y.png", "   ") == \
    "[[CICode,url=https://x/y.png,name=图片]]"

# (b) URL 解析优先级：url → file(http) → 文件服务注册兜底 → None
class _Img26(Image):
    """可控的图片组件桩：url/file 任意组合 + 可注入注册行为。"""
    def __init__(self, url="", file="", register=None):
        super().__init__(file=file, url=url)
        self._register = register
    async def register_to_file_service(self):
        if self._register is None:
            raise RuntimeError("no callback_api_base")
        return self._register

assert asyncio.run(_riu(_Img26(url="https://qpic.cn/a.png",
                               file="base64://xxx")))[0] == "https://qpic.cn/a.png"
assert asyncio.run(_riu(_Img26(url="", file="https://cdn.example/b.jpg")))[0] \
    == "https://cdn.example/b.jpg"
assert asyncio.run(_riu(_Img26(url="", file="base64://xxx")))[0] is None, \
    "只有 base64 且无法注册时应返回 None（跳过该图片）"
assert asyncio.run(_riu(_Img26(url="", file="",
                               register="https://astrbot.example/api/file/t")))[0] \
    == "https://astrbot.example/api/file/t", "文件服务兜底应生成可访问链接"
assert asyncio.run(_riu(_Img26(url="", file="", register="not-a-url")))[0] is None
assert asyncio.run(_riu(_Img26(url="", file="", register=None)))[0] is None, \
    "注册失败不得抛异常，应返回 None"
_r26_ret = asyncio.run(_riu(_Img26(url="", file="base64://xxx")))
assert _r26_ret[1] and "无公开 URL" in _r26_ret[1], \
    "失败时必须给出排障原因（供日志展示）: " + repr(_r26_ret)

# (c) 配置解析：默认关闭、可开启、名称缺省/清空回落「图片」
_cfg26 = SC.from_dict({"message": {"forward_image_to_mc": True, "chatimage_name": "群图"}})
assert _cfg26.forward_image_to_mc is True and _cfg26.chatimage_name == "群图"
assert SC.from_dict({}).forward_image_to_mc is False
assert SC.from_dict({}).chatimage_name == "图片"
assert SC.from_dict({"message": {"forward_image_to_mc": "false", "chatimage_name": ""}})\
    .chatimage_name == "图片"
assert SC.from_dict({"message": {"forward_image_to_mc": "true"}}).forward_image_to_mc is True
assert SC.from_dict({"message": {"chatimage_name": "  "}}).chatimage_name == "图片"

# (d) 端到端：外部图片消息 → 转发为 ChatImage 代码广播进游戏
from astrbot_plugin_minecraft_queqiao.main import MinecraftQueQiaoPlugin as _P26

class _Ctx26:
    async def send_message(self, *a, **k): return True

class _Cli26:
    def __init__(self): self.sent = []
    async def broadcast(self, text, color="white"):
        self.sent.append((text, color)); return True

class _Inst26:
    def __init__(self): self.client = _Cli26(); self.connected = True

class _MsgType26:
    """桩：对齐 astrbot.core.platform.message_type.MessageType 的取值。"""
    GROUP_MESSAGE = types.SimpleNamespace(value="GroupMessage")
    FRIEND_MESSAGE = types.SimpleNamespace(value="FriendMessage")
    OTHER_MESSAGE = types.SimpleNamespace(value="OtherMessage")


class _Ev26:
    """模拟外部会话消息事件（aiocqhttp 形态：message_str 只含文本）。"""
    def __init__(self, text="", images=(), sender="群友A", platform="aiocqhttp"):
        self._text = text; self._images = list(images)
        self._sender = sender; self._platform = platform
        self.is_at_or_wake_command = False
        self.unified_msg_origin = "umo:GroupMessage:9"
        self.stopped = False
        self.message_obj = None
    def get_message_str(self): return self._text
    def get_messages(self): return self._images
    def get_sender_name(self): return self._sender
    def get_sender_id(self): return ""
    def get_self_id(self): return "bot"
    def get_platform_name(self): return self._platform
    def get_message_type(self): return _MsgType26.GROUP_MESSAGE
    def stop_event(self): self.stopped = True
    def plain_result(self, text): return text

def _run26(coro): return asyncio.new_event_loop().run_until_complete(coro)

# d1) 图片-only 消息 + 开启转发 → 广播 ChatImage 代码（默认名「图片」）
_pi26 = _P26(_Ctx26(), {})
_cfgI26 = SC.from_dict({"server": {"server_name": "IMG"},
    "message": {"target_sessions": ["umo:GroupMessage:9"], "forward_image_to_mc": True}})
_pi26.message_bridge.register_server(_cfgI26)
_instI26 = _Inst26()
_pi26.server_manager._servers["IMG"] = _instI26
_evI26 = _Ev26(images=[_Img26(url="https://gchat.qpic.cn/a/b.png")])
assert _run26(_pi26._relay_to_minecraft(_evI26, "umo:GroupMessage:9", "",
                                        [_evI26._images[0]])) is True
assert _instI26.client.sent == [
    ("[QQ]群友A: [[CICode,url=https://gchat.qpic.cn/a/b.png,name=图片]]", "white"),
], _instI26.client.sent

# d2) 关闭转发 → 图片不进入游戏（纯文本消息照常）
_pi26b = _P26(_Ctx26(), {})
_cfgI26b = SC.from_dict({"server": {"server_name": "IMG"},
    "message": {"target_sessions": ["umo:GroupMessage:9"], "forward_image_to_mc": False}})
_pi26b.message_bridge.register_server(_cfgI26b)
_instI26b = _Inst26()
_pi26b.server_manager._servers["IMG"] = _instI26b
assert _run26(_pi26b._relay_to_minecraft(
    _Ev26(images=[_Img26(url="https://gchat.qpic.cn/a/b.png")]),
    "umo:GroupMessage:9", "", [_Img26(url="https://gchat.qpic.cn/a/b.png")])) is False
assert _instI26b.client.sent == [], "关闭转发后图片不得进入游戏"

# d3) 文本 + 图片 → 文本与 CICode 拼接在同一广播里
_pi26c = _P26(_Ctx26(), {})
_pi26c.message_bridge.register_server(_cfgI26)
_instI26c = _Inst26()
_pi26c.server_manager._servers["IMG"] = _instI26c
_imgc = _Img26(url="https://qpic.cn/c.png")
assert _run26(_pi26c._relay_to_minecraft(
    _Ev26(text="看看这张图", images=[_imgc]), "umo:GroupMessage:9",
    "看看这张图", [_imgc])) is True
assert _instI26c.client.sent == [
    ("[QQ]群友A: 看看这张图 [[CICode,url=https://qpic.cn/c.png,name=图片]]", "white"),
], _instI26c.client.sent

# d4) 前缀过滤对图片同样生效：配置了转发前缀后，无文本的裸图片不转发
_cfgI26d = SC.from_dict({"server": {"server_name": "IMG"},
    "message": {"target_sessions": ["umo:GroupMessage:9"],
                "auto_forward_prefix": "*", "forward_image_to_mc": True}})
_pi26d = _P26(_Ctx26(), {})
_pi26d.message_bridge.register_server(_cfgI26d)
_instI26d = _Inst26()
_pi26d.server_manager._servers["IMG"] = _instI26d
assert _run26(_pi26d._relay_to_minecraft(
    _Ev26(images=[_Img26(url="https://qpic.cn/d.png")]),
    "umo:GroupMessage:9", "", [_Img26(url="https://qpic.cn/d.png")])) is False
assert _instI26d.client.sent == [], "配置转发前缀后裸图片不得转发"

# d5) 图片无公开 URL（base64 且注册失败）→ 跳过图片，文本仍转发
_img_b64 = _Img26(url="", file="base64://aGVsbG8=")
_pi26e = _P26(_Ctx26(), {})
_pi26e.message_bridge.register_server(_cfgI26)
_instI26e = _Inst26()
_pi26e.server_manager._servers["IMG"] = _instI26e
assert _run26(_pi26e._relay_to_minecraft(
    _Ev26(text="带图消息", images=[_img_b64]), "umo:GroupMessage:9",
    "带图消息", [_img_b64])) is True
assert _instI26e.client.sent == [
    ("[QQ]群友A: 带图消息", "white"),
], "base64 图片无法访问时应跳过图片、保留文本"

# d6) _extract_images 只挑图片段，忽略文本
_ev_mixed = _Ev26(text="x", images=[_Img26(url="https://a/b.png"), "not-image"])
assert len(_P26._extract_images(_ev_mixed)) == 1

# d7) schema 守卫：新配置项在 message 分组内、默认值 = 关闭/图片，hint 提到 ChatImage
_sh26 = json.loads(_pathlib.Path(__file__).with_name("_conf_schema.json")
                   .read_text(encoding="utf-8"))
_mi26 = _msg_items(_sh26["mc_servers"]["templates"]["server"]["items"])
assert "forward_image_to_mc" in _mi26 and "chatimage_name" in _mi26
assert _mi26["forward_image_to_mc"]["default"] is False
assert _mi26["chatimage_name"]["default"] == "图片"
assert "ChatImage" in _mi26["forward_image_to_mc"]["hint"], \
    "forward_image_to_mc 的 hint 必须说明依赖 ChatImage 模组"
_mk26 = list(_mi26.keys())
# 图片类配置已独立成 image 分组，判据改为「同组且顺序正确」
_img26 = _sh26["mc_servers"]["templates"]["server"]["items"]["image"]["items"]
assert list(_img26.keys())[:2] == ["forward_image_to_mc", "chatimage_name"], (
    list(_img26.keys()))
print("OK  CICode 生成 / URL 解析优先级 / 配置解析 / 端到端转发 / 前缀过滤 / schema 同步")

print("\n=== 28. 图片转存服务（内置 HTTP 与第三方图床统一条目列表） ===")
from astrbot_plugin_minecraft_queqiao.services.image_host import (
    ImageHost as _IH28,
    guess_image_content_type as _gct28,
)
from astrbot_plugin_minecraft_queqiao.services.image_bed import (
    BuiltinHttpUploader as _BIH28,
    ImageBedUploader as _IB28,
    ImageBedUploaderGroup as _IBG28,
    extract_json_url as _ej28,
    parse_headers as _ph28,
    VALID_RESPONSE_KINDS as _KIND28,
)
from astrbot_plugin_minecraft_queqiao.services.message_bridge import (
    acquire_image_bytes as _aib28,
    resolve_image_url as _riu28,
)
from astrbot_plugin_minecraft_queqiao.core.constants import (
    DEFAULT_IMAGE_HTTP_HOST as _DHOST28,
    DEFAULT_IMAGE_HTTP_PORT as _DPORT28,
    IMAGE_HOST_MAX_IMAGES as _MAX28,
    IMAGE_HOST_TTL as _TTL28,
)
from astrbot_plugin_minecraft_queqiao.main import (
    MinecraftQueQiaoPlugin as _P28,
    TEMPLATE_KEY_BUILTIN_HTTP as _TK28,
)
from astrbot_plugin_minecraft_queqiao.core.models_config import (
    image_upload_settings as _ius28,
    migrate_image_upload_config as _miu28,
)

# (a) MIME 猜测（按魔数）
assert _gct28(b"\x89PNG\r\n\x1a\n...") == "image/png"
assert _gct28(b"\xff\xd8\xff\xe0...") == "image/jpeg"
assert _gct28(b"GIF89a...") == "image/gif"
assert _gct28(b"RIFF\x00\x00\x00\x00WEBP") == "image/webp"
assert _gct28(b"BM\x00\x00") == "image/bmp"
assert _gct28(b"unknown-bytes") == "application/octet-stream"
assert _TTL28 >= 300 and _MAX28 >= 100, "缓存 TTL 与上限常量应合理"

# (b) register / enabled 语义
_host28 = _IH28()
assert _host28.enabled is False
assert _host28.register(b"x") is None, "未启用时不得登记"
_host28.base_url = "http://1.2.3.4:8765"
assert _host28.enabled is True
_u28 = _host28.register(b"data")
assert _u28 and _u28.startswith("http://1.2.3.4:8765/img/"), _u28
assert _host28.register(b"") is None
assert len(_host28._images) == 1
_token28 = _u28.rsplit("/", 1)[1]
assert _host28._images[_token28][1] == b"data", "登记的字节必须可被原样取回"
_time28 = _host28._images[_token28][0]
assert isinstance(_time28, float)

# (c) 图片字节获取：有 convert_to_file_path 时读出字节；缺失时返回 None
class _NoBytes28:
    """完全没有字节来源的组件。"""
class _ImgBytes28(Image):
    def __init__(self, data=b"\x89PNG\r\n\x1a\nfake", file="base64://aGVsbG8="):
        super().__init__(file=file, url="")
        self.data = data
        self._path = None
    async def convert_to_file_path(self):
        if self._path is None:
            fd, name = tempfile.mkstemp(suffix=".png")
            os.close(fd)
            with open(name, "wb") as f:
                f.write(self.data)
            self._path = name
        return self._path

assert asyncio.run(_aib28(_NoBytes28()))[0] is None
assert asyncio.run(_aib28(_NoBytes28()))[1], "缺失字节来源要有原因"
_ib28 = _ImgBytes28()
assert asyncio.run(_aib28(_ib28))[0] == _ib28.data
assert asyncio.run(_aib28(_ib28))[0] == _ib28.data, "可重复读取（同路径）"
assert asyncio.run(_aib28(_ib28))[1] == "", "成功时原因应为空"

# (d) resolve 优先级：无公开 URL + 启用内置服务 → 转存并返回 hosted URL
_b_d28 = _BIH28(base_url="http://192.168.1.5:8765")
_b_d28._started = True  # 离线自检不真起 aiohttp 监听，直接置位
_g_d28 = _IBG28(); _g_d28.uploaders = [_b_d28]
_img_d28 = _ImgBytes28()
_hosted28 = asyncio.run(_riu28(_img_d28, _g_d28))
assert _hosted28[0] and _hosted28[0].startswith("http://192.168.1.5:8765/img/"), \
    _hosted28
_tok28 = _hosted28[0].rsplit("/", 1)[1]
assert _b_d28._host._images[_tok28][1] == _img_d28.data, \
    "hosted URL 对应的缓存字节必须与源图片一致"

# 未启用（分组为空）→ 落到文件服务兜底（桩无 callback_api_base → 抛错 → None）
assert asyncio.run(_riu28(_ImgBytes28(), _IBG28()))[0] is None

# 带公开 URL 时走直连，不占用内置服务缓存
_b_e28 = _BIH28(base_url="http://x:1"); _b_e28._started = True
_g_e28 = _IBG28(); _g_e28.uploaders = [_b_e28]
assert asyncio.run(_riu28(Image(url="https://qpic.cn/a.png"), _g_e28))[0] \
    == "https://qpic.cn/a.png"
assert _b_e28._host._images == {}, "公开 URL 不应被转存"

# 启用了内置服务但拿不到字节（convert 抛错）→ None
class _BadBytes28(Image):
    async def convert_to_file_path(self):
        raise RuntimeError("boom")
_bad28 = asyncio.run(_riu28(_BadBytes28(file="base64://x"), _g_d28))
assert _bad28[0] is None
assert "convert_to_file_path" in _bad28[1], "失败原因应反映字节获取失败: " + _bad28[1]

# (e) image_upload 分组默认值与 hint（conf 模板 ↔ 代码兜底值一致）
_sh28 = json.loads(_pathlib.Path(__file__).with_name("_conf_schema.json")
                   .read_text(encoding="utf-8"))
_img_group28 = _sh28["image_upload"]
assert _img_group28["type"] == "object", "图床配置应整体收进一个 object 分组"
assert _img_group28.get("hint"), "图片转存分组的 hint 不应为空"
assert "玩家" in _img_group28["hint"], \
    "分组 hint 必须说明玩家可达性前提（内置服务要玩家客户端能访问）"
_img_items28 = _img_group28["items"]
assert list(_img_items28) == ["enabled", "timeout", "services"], \
    f"分组内顺序应为 总开关 / 超时 / 条目列表，实际 {list(_img_items28)}"
assert _img_items28["enabled"]["default"] is False
assert _img_items28["timeout"]["type"] == "int" and \
    _img_items28["timeout"]["default"] == 30
assert _img_items28["services"]["type"] == "template_list", \
    "图床条目列表（模板列表）应作为分组的子层级"
# 旧版根级三键保留但隐藏，只作升级迁移来源：AstrBot 载入配置会按 schema
# 清理未知键，直接删掉旧键会让升级瞬间丢掉用户配好的图床
for _legacy28 in ("enable_image_upload", "image_upload_timeout",
                  "image_upload_services"):
    assert _legacy28 in _sh28, f"schema 缺少迁移来源 {_legacy28}"
    assert _sh28[_legacy28]["invisible"] is True, \
        f"旧版根级键 {_legacy28} 应隐藏，避免与新分组重复出现"
assert _sh28["enable_image_upload"]["default"] is False, \
    "旧版开关默认值应保持不变，未配置过的用户升级后仍为关闭"
# 图床：默认不加载任何条目；预配置图床只作为「添加条目」的模板
# （内置图片 HTTP 服务 / 自定义图床 各自在前）
_bsrv28 = _img_items28["services"]
assert _bsrv28["default"] == [], "图床默认不加载任何条目，由用户按模板添加"
_tpls28 = _bsrv28["templates"]
assert list(_tpls28)[0] == "builtin_http", "模板列表最上方应是「内置图片HTTP服务」"
assert list(_tpls28)[1] == "custom", "第二个应是「自定义图床」"
# 内置条目不占第三方额度，但代价是 AstrBot 必须能被玩家客户端访问到——
# 这是它和第三方图床最关键的区别，必须在模板 hint 里讲明
assert "公网" in _tpls28["builtin_http"]["hint"], \
    "内置条目 hint 应提示需要公网可达地址"
# 只保留实测可用的图床（2026-10-19 在本机复查）：
# - 可用：imglink / img402 / pngurl（匿名直传）、anyapi（补文件 MIME 后可用）
# - 需 token：see / imgbb
# - 已移除：catbox（请求被重置）、litterbox（BunkerWeb WAF 403）、
#   imgloc（api.imgse.com DNS 失效）、xinyew / xunjinlu（宝塔 WAF 拦截）；
#   picui（只输出 webp）、以及更早的 0x0 / tutu / imgur / postimages 等
assert set(_tpls28) == {
    "builtin_http", "custom", "imglink", "img402", "pngurl",
    "anyapi", "see", "imgbb",
}, \
    f"图床模板应只保留实测可用者，实际 {list(_tpls28)}"
assert "picui" not in _tpls28, \
    "picui 只输出 webp（ChatImage 显示不出来），不应再提供模板"
# hint 只讲两件事：如何添加 + 失败自动切换下一个
assert "添加条目" in _bsrv28["hint"] and "下一个" in _bsrv28["hint"], \
    "hint 应说明添加方式与失败自动切换下一个图床"
# 备注统一紧凑格式（地区词：是否需 token，大小限制），不得出现
# 「以站点为准」这类无定数表述，也不得在备注里提请求头（预填进字段即可）
for _hk28 in _tpls28:
    _hint28 = _tpls28[_hk28]["hint"]
    assert "：" in _hint28, f"模板 {_hk28} 的 hint 应含冒号分隔地区与说明"
    assert "以站点为准" not in _hint28, \
        f"模板 {_hk28} 的 hint 不应写「以站点为准」这类无定数大小"
    assert "Accept" not in _hint28 and "请求头" not in _hint28, \
        f"模板 {_hk28} 的 hint 不应提及请求头（预填进字段即可）"
_BASE_FIELDS28 = {"enabled", "name", "upload_url", "token", "response"}
# 只在「需要」的模板上加扩展字段：file_field 仅字段名非 file；headers 仅
# 需要额外请求头的模板（自定义 + pngurl 必带 Accept）；form_fields 仅自定义
_TPL_FIELDS28 = {
    # 内置条目不需要上传接口，自带 host/port/base_url 三项
    "builtin_http": {"enabled", "name", "host", "port", "base_url"},
    "custom": _BASE_FIELDS28 | {"file_field", "headers", "form_fields"},
    # imglink：默认 file 字段、无额外请求头与表单字段
    "imglink": _BASE_FIELDS28,
    "img402": _BASE_FIELDS28 | {"file_field"},
    "pngurl": _BASE_FIELDS28 | {"headers"},
    # see：S.EE 用 Authorization 直传 key（不带 Bearer），不走 token 字段，
    # 改用 headers 配 Authorization；文件字段名是 smfile
    "see": _BASE_FIELDS28 - {"token"} | {"file_field", "headers"},
    "imgbb": _BASE_FIELDS28 | {"file_field"},
    # anyapi：游客免 token，默认 file 字段，无额外请求头
    "anyapi": _BASE_FIELDS28,
}
for _tk28 in _tpls28:
    _ti28 = _tpls28[_tk28]["items"]
    assert set(_ti28) == _TPL_FIELDS28[_tk28], \
        f"模板 {_tk28} 字段集应为 {sorted(_TPL_FIELDS28[_tk28])}，实际 {sorted(_ti28)}"
    if _tk28 != "builtin_http":
        assert _ti28["response"]["default"], f"模板 {_tk28} 应预填 response"
    if "file_field" in _ti28:
        assert _ti28["file_field"]["default"], \
            f"模板 {_tk28} 的 file_field 应有默认值"
    if "headers" in _ti28:
        assert "headers" in _ti28 and isinstance(_ti28["headers"]["default"], str), \
            f"模板 {_tk28} 的 headers 应为字符串配置"
    if "form_fields" in _ti28:
        assert isinstance(_ti28["form_fields"]["default"], str), \
            f"模板 {_tk28} 的 form_fields 应为字符串配置"
    if _tk28 not in ("custom", "builtin_http"):
        assert _ti28["upload_url"]["default"], \
            f"预配置模板 {_tk28} 应预填 upload_url"
assert _tpls28["custom"]["items"]["upload_url"]["default"] == ""
assert _tpls28["custom"]["items"]["file_field"]["default"] == "file"
assert _tpls28["custom"]["items"]["headers"]["default"] == ""
assert _tpls28["custom"]["items"]["form_fields"]["default"] == ""
assert _tpls28["builtin_http"]["items"]["base_url"]["default"] == ""
assert "玩家" in _tpls28["builtin_http"]["items"]["base_url"]["hint"], \
    "内置服务 base_url 的 hint 必须说明玩家可达性前提"
# 预填校验：接口、响应方式与字段名不同的图床必须带对 file_field
assert _tpls28["imglink"]["items"]["upload_url"]["default"] == \
    "https://imglink.cc/api/upload"
assert _tpls28["imglink"]["items"]["response"]["default"] == "json"
assert _tpls28["imglink"]["items"]["name"]["default"] == "imglink"
assert _tpls28["imglink"]["items"]["token"]["default"] == "", \
    "imglink 匿名上传，token 默认应留空"
assert "file_field" not in _tpls28["imglink"]["items"], \
    "imglink 用默认 file 字段，无需展示 file_field"
assert _tpls28["img402"]["items"]["upload_url"]["default"] == \
    "https://img402.dev/api/free"
assert _tpls28["img402"]["items"]["file_field"]["default"] == "image"
assert _tpls28["img402"]["items"]["response"]["default"] == "json"
# pngurl（原 pngcdn.cn 迁移）：接口、json 解析与 Accept 请求头必须预填，
# 访客上传可用所以 token 留空；但访客有频率限制，hint 里必须写明
assert _tpls28["pngurl"]["items"]["upload_url"]["default"] == \
    "https://pngurl.com/api/v1/upload"
assert _tpls28["pngurl"]["items"]["response"]["default"] == "json"
assert _tpls28["pngurl"]["items"]["headers"]["default"] == \
    "Accept: application/json", "pngurl 必须预填 Accept 请求头"
assert _tpls28["pngurl"]["items"]["token"]["default"] == "", \
    "pngurl 访客上传可用，token 默认应留空"
assert "频率" in _tpls28["pngurl"]["hint"] or "频率" in \
    _tpls28["pngurl"]["items"]["token"]["hint"], \
    "pngurl 访客上传有频率限制，hint 必须写明"
assert "file_field" not in _tpls28["pngurl"]["items"], \
    "pngurl 用默认 file 字段，无需展示 file_field"
# 不需要额外请求头的模板不应展示 headers 字段
for _hk28 in ("img402", "imgbb", "imglink", "anyapi"):
    assert "headers" not in _tpls28[_hk28]["items"], \
        f"模板 {_hk28} 不需要额外请求头，不应展示 headers 字段"
# 不需要额外普通表单字段的模板不应展示 form_fields 字段（只有自定义模板
# 保留它以便自由接入任意图床）
for _hk28 in _tpls28:
    if _hk28 == "custom":
        continue
    assert "form_fields" not in _tpls28[_hk28]["items"], \
        f"模板 {_hk28} 不需要额外表单字段，不应展示 form_fields 字段"
# 走 headers 配 Authorization 的模板不应展示 token 字段（token 会自动加 Bearer 前缀，
# 与这些图床的鉴权格式不兼容）
for _tk28 in ("see",):
    assert "token" not in _tpls28[_tk28]["items"], \
        f"模板 {_tk28} 用 headers 直传 key，不应展示 token 字段"
# 新模板预填校验
assert _tpls28["see"]["items"]["upload_url"]["default"] == \
    "https://s.ee/api/v1/file/upload"
assert _tpls28["see"]["items"]["response"]["default"] == "json"
assert _tpls28["see"]["items"]["file_field"]["default"] == "smfile", \
    "S.EE 文件字段名是 smfile"
assert _tpls28["see"]["items"]["headers"]["default"].startswith(
    "Authorization: "), \
    "S.EE 必须预填 Authorization 请求头前缀，让用户直接填 key"
assert _tpls28["imgbb"]["items"]["upload_url"]["default"] == \
    "https://api.imgbb.com/1/upload"
assert _tpls28["imgbb"]["items"]["response"]["default"] == "json"
assert _tpls28["imgbb"]["items"]["file_field"]["default"] == "image", \
    "imgbb 文件字段名是 image"
assert _tpls28["imgbb"]["items"]["token"]["default"] == ""
# 已移除的模板不得再出现在前端兜底清单里：前端有 app.js 的键数组与
# index.html 的静态下拉两处兜底，模板接口拉取失败时都靠它们渲染
_js28 = (_pathlib.Path(__file__).resolve().parent
         / "views" / "dashboard" / "app.js").read_text(encoding="utf-8")
_jskeys28 = _js28.split("imageBedTemplateKeys = [")[1].split("];")[0]
_html28 = (_pathlib.Path(__file__).resolve().parent
           / "views" / "dashboard" / "index.html").read_text(encoding="utf-8")
for _dead28 in ("picui", "catbox", "litterbox", "imgloc",
                "xinyew", "xunjinlu"):
    assert _dead28 not in _jskeys28, \
        f"前端兜底模板键列表不应残留已移除模板 {_dead28}"
    assert f'value="{_dead28}"' not in _html28, \
        f"静态模板下拉不应残留已移除模板 {_dead28}"
# 请求头 / 额外表单字段的存储契约：面板按换行保存（后端 splitlines 解析），
# 读取时兼容旧版面板写下的 `|` 分隔格式
assert ".join('\\n')" in _js28, \
    "面板保存请求头/额外表单字段时应按换行拼接（与后端 splitlines 对齐）"
assert "/[|\\n]/" in _js28, "读取请求头时应兼容旧版 `|` 分隔格式"
# 表单字段按当前模板声明显示/收集：S.EE 无 token 字段时不得收集 token
assert "hasField('token')" in _js28 and \
    "hasField('form_fields')" in _js28, \
    "面板应按模板字段集显示/收集图床字段"
# anyapi：游客免 token，默认 file 字段
assert _tpls28["anyapi"]["items"]["upload_url"]["default"] == \
    "https://imageproxy.zhongzhuan.chat/api/upload"
assert _tpls28["anyapi"]["items"]["response"]["default"] == "json"
assert _tpls28["anyapi"]["items"]["token"]["default"] == "", \
    "anyapi 游客免 token，token 默认应留空"
assert "file_field" not in _tpls28["anyapi"]["items"], \
    "anyapi 用默认 file 字段，无需展示 file_field"
# imgbb 的 key 走表单字段 key（不是 Bearer），hint 必须说明
assert "key" in _tpls28["imgbb"]["items"]["token"]["hint"], \
    "imgbb token hint 应说明以表单字段 key 提交"
# 新模板 hint 格式：地区词：是否需token，大小限制
for _hk28 in ("see", "imgbb", "imglink", "pngurl"):
    _hint28 = _tpls28[_hk28]["hint"]
    assert "：" in _hint28, f"模板 {_hk28} 的 hint 应含冒号分隔地区与说明"
    _region28 = _hint28.split("：")[0]
    assert _region28 in ("国内", "海外"), \
        f"模板 {_hk28} 的 hint 地区词应为 国内/海外，实际 {_region28}"
assert "不限定" in _tpls28["custom"]["items"]["upload_url"]["hint"] or \
    "任意" in _tpls28["custom"]["items"]["upload_url"]["hint"], \
    "自定义模板的 upload_url hint 应体现不限制服务商"

# (f) 内置图片 HTTP 条目守卫：base_url 为空不启用；启动失败回滚 base_url
from astrbot_plugin_minecraft_queqiao.services.image_bed import (
    BuiltinHttpUploader as _BH28,
)
from astrbot_plugin_minecraft_queqiao.core.constants import (
    DEFAULT_IMAGE_HTTP_HOST as _DEFH28,
    DEFAULT_IMAGE_HTTP_PORT as _DEFPORT28,
)
class _Host28Stub:
    def __init__(self):
        self.base_url = ""; self.started = None
    async def start(self, host, port):
        self.started = (host, port)
    async def stop(self):
        pass

# base_url 留空 = 条目未配置对外地址：不得占用端口，start 直接跳过
_bh28a = _BH28(base_url="")
assert _bh28a.enabled is False, "base_url 为空不得启用"
_bh28a._host = _Host28Stub()
asyncio.run(_bh28a.start())
assert _bh28a._host.started is None, "base_url 为空不得启动监听"

# 配置玩家可达的 base_url → 启用并按 host/port 启动监听，base_url 保留
_bh28b = _BH28(base_url="http://1.2.3.4:8765")
_bh28b._host = _Host28Stub()
asyncio.run(_bh28b.start())
assert _bh28b._host.started == (_DEFH28, _DEFPORT28), _bh28b._host.started
assert _bh28b.base_url == "http://1.2.3.4:8765"
assert _bh28b.display_name.startswith("内置图片HTTP服务")
assert _BH28(base_url="内置图片HTTP服务", name="我的NAS").display_name == "我的NAS"

# base_url 非 http(s) → 不启用（127.0.0.1 这类地址由用户自行判断是否可用）
for _bad in ("", "ftp://x:1", "x:1", "      "):
    assert _BH28(base_url=_bad).enabled is False, f"{_bad!r} 不得启用"

# 启动失败必须回滚 base_url（进而退出上传链），避免误报服务可用
class _Host28Fail:
    def __init__(self):
        self.base_url = ""; self.calls = 0
    async def start(self, host, port):
        self.calls += 1
        raise RuntimeError("port busy")
    async def stop(self):
        pass
_bh28c = _BH28(base_url="http://x:1")
_bh28c._host = _Host28Fail()
try:
    asyncio.run(_bh28c.start())
except RuntimeError:
    pass
else:
    raise AssertionError("启动失败应向上抛出")
assert _bh28c.base_url == "" and _bh28c.enabled is False, \
    "启动失败必须回滚 base_url，避免误报可访问"
assert _bh28c._host.calls == 1

# upload：未启用 / 未启动 / 启动后登记成功
assert asyncio.run(_BH28().upload(b"x"))[0] is None, "未启用不得发起上传"
assert asyncio.run(_bh28b.upload(b""))[0] is None, "空数据不得上传"
_bh28d = _BH28(base_url="http://x:1")
_bh28d._host = _Host28Stub()
assert asyncio.run(_bh28d.upload(b"x"))[1].startswith("监听未启动"), \
    "监听未启动时不得调用登记"
print("OK  MIME 猜测 / 登记与缓存 / 字节获取 / resolve 优先级 / 内置服务生命周期")

# (g) 通用图床方案：不限服务商 / enabled 语义 / 多条目接线 / resolve 联动
from astrbot_plugin_minecraft_queqiao.services.image_bed import (
    ImageBedUploader as _IB28,
    ImageBedUploaderGroup as _IBG28,
    UPLOAD_TIMEOUT as _UT28,
    extract_json_url as _ej28,
    parse_headers as _ph28,
    parse_form_fields as _pff28,
    VALID_RESPONSE_KINDS as _KIND28,
)
assert _IB28().enabled is False, "upload_url 为空 = 关闭"
assert _IB28("http://x/u").enabled and _IB28("https://x/u", response="json").enabled
assert _IB28("https://x/u", response="bad").enabled is False, \
    "不支持的解析方式 = 关闭"
assert _IB28("ftp://x/u").enabled is False, "非 http(s) 地址 = 关闭"
assert _IB28("  https://x/u  ").enabled, "upload_url 应去除首尾空白"
assert _IB28("https://x/u").display_name == "x", "未命名时用主机名"
assert _IB28("https://x/u", name="我的图床").display_name == "我的图床"
assert asyncio.run(_IB28().upload(b"x"))[0] is None, "未启用不得发起上传"
assert asyncio.run(_IB28("not-a-url").upload(b"x"))[0] is None

# 自定义请求头：行格式 / JSON 格式 / 非法输入
assert _ph28("") is None and _ph28(None) is None and _ph28("   ") is None
assert _ph28("Accept: application/json\nX-Api-Key: abc") == {
    "Accept": "application/json", "X-Api-Key": "abc"}
assert _ph28('{"Accept": "application/json", "X-Api-Key": "abc"}') == {
    "Accept": "application/json", "X-Api-Key": "abc"}
assert _ph28("没有冒号的脏行") is None
assert _ph28('{"broken json') is None
assert _ph28('["not", "a", "dict"]') is None
# 值为空的条目应忽略，避免发出 `Authorization: ` 空值请求头（see 模板预填
# Authorization 前缀，用户不填 key 时不应发送空头）
assert _ph28("Authorization: ") is None
assert _ph28('{"Authorization": ""}') is None
assert _ph28("Authorization: \nAccept: application/json") == \
    {"Accept": "application/json"}
assert _ph28("Authorization: my-key") == {"Authorization": "my-key"}
# 面板旧版本按 `|` 拼成一行保存，解析必须兼容（新面板改用换行）
assert _ph28("Accept: application/json|X-Api-Key: abc") == {
    "Accept": "application/json", "X-Api-Key": "abc"}
assert _pff28("time: 72h|album: public") == {"time": "72h", "album": "public"}
_ib28h = _IB28("https://x/u", headers="Accept: application/json")
assert _ib28h.headers == {"Accept": "application/json"}, _ib28h.headers
assert _IB28("https://x/u").headers is None, "未配置请求头时为 None"

# 额外表单字段：行格式 / JSON 格式 / 非法输入（与 headers 同一套解析）
assert _pff28("") is None and _pff28(None) is None and _pff28("   ") is None
assert _pff28("time: 72h") == {"time": "72h"}
assert _pff28("time: 12h\nalbum: public") == {"time": "12h", "album": "public"}
assert _pff28('{"time": "24h", "album": "public"}') == {"time": "24h", "album": "public"}
assert _pff28("没有冒号的脏行") is None
assert _pff28('{"broken json') is None
# 值为空的条目应忽略
assert _pff28("time: ") is None
assert _pff28("time: \nalbum: public") == {"album": "public"}
_ib28f = _IB28("https://x/u", form_fields="time: 72h")
assert _ib28f.form_fields == {"time": "72h"}, _ib28f.form_fields
assert _IB28("https://x/u").form_fields is None, "未配置表单字段时为 None"

# 上传超时（秒）：默认 30，可配置，非正数/非法值回落默认值
assert _UT28 == 30, "默认上传超时应为 30 秒"
assert _IB28("https://x/u").timeout == 30, "未配置时用默认超时"
assert _IB28("https://x/u", timeout=60).timeout == 60
assert _IB28("https://x/u", timeout="45").timeout == 45, \
    "WebUI 可能把数字存成字符串，需能解析"
assert _IB28("https://x/u", timeout=0).timeout == 1, "0 非法，回落最小 1 秒"
assert _IB28("https://x/u", timeout=-5).timeout == 1, "负数非法，回落最小 1 秒"
assert _IB28("https://x/u", timeout="abc").timeout == 30, \
    "无法解析的超时值回落默认，不能让上传因配置非法而整体失败"
assert _IB28("https://x/u", timeout=None).timeout == 30
assert _IB28("https://x/u", timeout="").timeout == 30

# JSON 响应解析：递归找第一个完整 http(s) URL 字段
assert _ej28('{"status": true, "data": {"url": "https://img.example/a.png"}}') \
    == "https://img.example/a.png"
assert _ej28('{"status": true, "urls": ["https://img.example/a.png", "/b.png"]}') \
    == "https://img.example/a.png"
assert _ej28('{"status": false, "msg": "no"}') is None
assert _ej28("not json") is None
assert _ej28('{"data": {"path": "/2026/09/a.png", "host": "cdn.example"}}') \
    is None, "不含完整 http(s) URL 的 JSON 视为失败（取不到链接）"
# 多 URL 响应（pngurl）：优先取 url 键，不得误取排在其后的 delete_url /
# thumbnail_url（旧实现的栈弹出是逆序的，会取到最后一个 http 字段）
_PNGURL_RESP28 = (
    '{"status": true, "message": "success", "data": {"key": "k1", '
    '"mimetype": "image/png", '
    '"url": "https://tg.xmxx.fun/i/k1.png", '
    '"thumbnail_url": "https://tg.xmxx.fun/t/k1.png", '
    '"delete_url": "https://pngurl.com/api/v1/images/k1"}}')
assert _ej28(_PNGURL_RESP28) == "https://tg.xmxx.fun/i/k1.png", \
    "pngurl 响应应取 data.url，不能取到 delete_url"
# 无 url 键时按字段顺序取第一个（不是最后一个）
assert _ej28('{"a": "https://first.example/a.png", '
             '"b": "https://last.example/b.png"}') == "https://first.example/a.png"
# 业务失败（HTTP 200 + status:false）应取不到链接，交给上层报失败原因
assert _ej28('{"status": false, "message": "存储容量不足", "data": null}') is None
assert _ej28('{"status": false, "message": "授权失败"}') is None
# 带垃圾前缀/尾随内容的响应（如 xunjinlu.fun 的 PHP 输出 `}\n?>` 后接 JSON）
# 应从第一个 `{` 起 lenient 解析，不得因整体 json.loads 失败而取不到链接
assert _ej28('}\n?>{"success": true, "url": "https://521.im/x.png"}') == \
    "https://521.im/x.png", "应忽略 PHP 垃圾前缀解析 JSON"
assert _ej28('{"success": true, "url": "https://521.im/x.png"} trailing') == \
    "https://521.im/x.png", "应忽略 JSON 后的尾随内容"
assert _ej28('error: not json at all') is None
assert _ej28('}\n?>{"success": false, "message": "文件大小超过限制"}') is None, \
    "垃圾前缀后的业务失败 JSON 仍应视为取不到链接"

# 条目分组：按顺序逐个尝试，任一成功即返回；全部失败聚合原因
class _Up28:
    """可注入结果的图床桩（离线不联网），模拟 (url, 失败原因) 返回。"""
    display_name = "桩图床"
    def __init__(self, result=None, enabled=True):
        self.enabled = enabled; self.result = result; self.calls = []
    async def upload(self, data):
        self.calls.append(data)
        if self.result:
            return self.result, ""
        return None, "boom"

_up28 = _Up28("https://img.example/x.png")
_gup28 = _IBG28(); _gup28.uploaders = [_up28]
_r28g = asyncio.run(_riu28(_ImgBytes28(), _gup28))
assert _r28g[0] == "https://img.example/x.png"
assert _up28.calls and _up28.calls[0] == _ib28.data, \
    "uploader 应收到与内置服务相同的图片字节"

# 上传失败 → 继续落文件服务兜底 → 桩抛错 → None + 原因含条目名与具体错误
_up28b = _Up28(None)
_gup28b = _IBG28(); _gup28b.uploaders = [_up28b]
_r28h = asyncio.run(_riu28(_ImgBytes28(), _gup28b))
assert _r28h[0] is None and "图片转存失败" in _r28h[1] and "boom" in _r28h[1], \
    _r28h[1]

# 全部条目未启用：分组不进上传分支（calls 保持为空）
_up28c = _Up28("https://nope")
_up28c.enabled = False
_gup28c = _IBG28(); _gup28c.uploaders = [_up28c]
asyncio.run(_riu28(_ImgBytes28(), _gup28c))
assert _up28c.calls == []

# 分组：逐个尝试，任一成功即返回；全失败时按「条目名: 原因」聚合
_g28 = _IBG28()
_g28.uploaders = [_Up28(None), _Up28("https://ok.example/a.png")]
_url28, _err28 = asyncio.run(_g28.upload(b"x"))
assert _url28 == "https://ok.example/a.png" and _err28 == "", \
    "前一个失败后应继续尝试下一个"
_g28b = _IBG28()
_g28b.uploaders = [_Up28(None), _Up28(None)]
_url28, _err28 = asyncio.run(_g28b.upload(b"x"))
assert _url28 is None and "boom" in _err28, \
    "全失败时原因应按条目聚合: " + _err28

# _setup_image_services 接线：总开关 + 条目列表（与 mc_servers 同款添加方式）
# 离线自检不真起 aiohttp 监听，把分组的生命周期方法换成空操作
async def _start_builtin_noop_28():
    return 0
def _mk_p28(conf):
    p = _P28(_Ctx26(), conf)
    p.image_bed.start_builtin = _start_builtin_noop_28
    return p

_bi28 = {"__template_key": _TK28, "enabled": True, "name": "本机",
         "host": "127.0.0.1", "port": "8808", "base_url": "http://1.2.3.4:8765"}
_beds28 = [
    _bi28,
    {"__template_key": "image_bed", "enabled": True,
     "name": "catbox", "upload_url": "https://catbox.moe/user/api.php",
     "token": "", "response": "text"},
    {"__template_key": _TK28, "enabled": False,
     "name": "关掉的内置", "host": "0.0.0.0", "port": 8766,
     "base_url": "http://1.2.3.5:8766"},
    {"__template_key": "image_bed", "enabled": True,
     "name": "imgloc", "upload_url": "https://api.imgse.com/1/upload",
     "token": "tk", "response": "json"},
]
_p28e = _mk_p28({"enable_image_upload": True, "image_upload_services": _beds28})
asyncio.run(_p28e._setup_image_services())
assert _p28e.image_bed.enabled
assert _p28e.image_bed.service_names == "本机, catbox, imgloc", \
    "关闭的条目不应计入: " + _p28e.image_bed.service_names
assert isinstance(_p28e.image_bed.uploaders[0], _BIH28) and \
    isinstance(_p28e.image_bed.uploaders[1], _IB28) and \
    isinstance(_p28e.image_bed.uploaders[2], _IB28), \
    "内置与第三方条目须按列表顺序混排且类型正确"
_bi_got = _p28e.image_bed.uploaders[0]
assert _bi_got.name == "本机" and _bi_got.host == "127.0.0.1" and \
    _bi_got.port == 8808 and _bi_got.base_url == "http://1.2.3.4:8765", \
    f"内置条目字段须按配置解析: {(_bi_got.name, _bi_got.host, _bi_got.port, _bi_got.base_url)}"
assert len(_p28e.image_bed.builtin_uploaders()) == 1, \
    "启用的内置条目应只有 1 个（关闭的不计入）"
assert _p28e.image_bed.uploaders[2].response == "json"
assert _p28e.image_bed.uploaders[2].token == "tk"

# 新分组读取：image_upload.enabled / timeout / services 与旧扁平键同源
_p28n = _mk_p28({"image_upload": {
    "enabled": True,
    "timeout": "45",
    "services": [
        {"__template_key": _TK28, "enabled": True, "name": "新本机",
         "host": "0.0.0.0", "port": 8765, "base_url": "http://1.2.3.4:8765"},
        {"__template_key": "custom", "enabled": True, "name": "新图床",
         "upload_url": "https://x.example/u", "response": "text"},
    ],
}})
asyncio.run(_p28n._setup_image_services())
assert _p28n.image_bed.enabled is True
assert _p28n.image_bed.service_names == "新本机, 新图床", _p28n.image_bed.service_names
assert [u.timeout for u in _p28n.image_bed.uploaders if isinstance(u, _IB28)] == [45], \
    "分组级 timeout 应注入第三方图床条目"

# 旧版三键 → image_upload 分组：迁移后旧键复位，同一配置不在两处并存
_old28 = {"enable_image_upload": True, "image_upload_timeout": "45",
          "image_upload_services": [{"__template_key": "custom", "enabled": True}]}
assert _miu28(_old28) is True, "旧配置应触发迁移"
assert _old28["image_upload"]["enabled"] is True
assert _old28["image_upload"]["timeout"] == 45, "旧超时应从字符串收敛为整数"
assert _old28["image_upload"]["services"] == [{"__template_key": "custom", "enabled": True}]
assert _old28["enable_image_upload"] is False and \
    _old28["image_upload_timeout"] == 30 and _old28["image_upload_services"] == [], \
    "迁移后旧键应回落默认值，不在两处并存"
# 新分组已有非默认值：旧键不得覆盖（视为用户已迁到新结构）
_keep28 = {"enable_image_upload": True, "image_upload_timeout": 90,
           "image_upload_services": [{"x": 1}],
           "image_upload": {"enabled": False, "timeout": 60, "services": []}}
assert _miu28(_keep28) is False, "新分组非默认时不得再迁移"
assert _ius28(_keep28) == {"enabled": False, "timeout": 60, "services": []}, \
    "新分组优先，旧键不得覆盖"
# 分组缺叶子时逐键回退旧版值：手改配置只迁了一半也不丢设置
_partial28 = {"image_upload_timeout": 77, "image_upload": {"enabled": True}}
assert _ius28(_partial28)["timeout"] == 77
assert _ius28(_partial28)["enabled"] is True
# 插件初始化即迁移，旧配置无需用户手工改
_p28m = _mk_p28({"enable_image_upload": True,
                 "image_upload_services": [_bi28]})
assert _p28m.config["image_upload"]["enabled"] is True
assert _p28m.config["image_upload"]["services"] == [_bi28]
assert _p28m.config["enable_image_upload"] is False, \
    "插件初始化应把旧键迁进分组并复位旧键"

# 上传超时：分组级 image_upload.timeout 全局注入第三方图床条目
# （_p28e 未配置该项 → 所有图床条目回落默认 30 秒）
for u in _p28e.image_bed.uploaders:
    if isinstance(u, _IB28):
        assert u.timeout == 30, \
            f"未配置超时时应回落默认值，实际 {u.timeout}"
_p28to = _mk_p28({"enable_image_upload": True, "image_upload_timeout": 60,
                  "image_upload_services": [
                      {"__template_key": "image_bed", "enabled": True,
                       "upload_url": "https://catbox.moe/user/api.php",
                       "response": "text"},
                      {"__template_key": "image_bed", "enabled": True,
                       "upload_url": "https://api.imgse.com/1/upload",
                       "response": "json", "token": "tk"},
                  ]})
asyncio.run(_p28to._setup_image_services())
assert [u.timeout for u in _p28to.image_bed.uploaders] == [60, 60], \
    "超时应注入到列表里的每一个第三方图床条目"
# WebUI 存成字符串、以及非法值（0 / 负数 / 无法解析）的防御式收敛
for conf_val, want in (("45", 45), (0, 1), (-5, 1), ("abc", 30), (None, 30)):
    _p28tc = _mk_p28({"enable_image_upload": True,
                      "image_upload_timeout": conf_val,
                      "image_upload_services": [
                          {"__template_key": "image_bed", "enabled": True,
                           "upload_url": "https://catbox.moe/user/api.php",
                           "response": "text"}]})
    asyncio.run(_p28tc._setup_image_services())
    got = _p28tc.image_bed.uploaders[0].timeout
    assert got == want, f"image_upload_timeout={conf_val!r} 应为 {want}，实际 {got}"
# 内置条目不受影响（本地上机，不发起外网请求）
assert all(not hasattr(u, "timeout") for u in _p28e.image_bed.builtin_uploaders()) \
    or _p28e.image_bed.builtin_uploaders()[0].timeout == 30, \
    "内置条目不需要外网上传超时"

# schema：分组内顺序为 enabled → timeout → services（模板列表落在组内）
_img_keys28 = list(_sh28["image_upload"]["items"])
assert _img_keys28 == ["enabled", "timeout", "services"], \
    f"image_upload 分组的子字段顺序不对，实际 {_img_keys28}"
_to_schema28 = _sh28["image_upload"]["items"]["timeout"]
assert _to_schema28["type"] == "int" and _to_schema28["default"] == 30
assert "30 秒" in _to_schema28["hint"], \
    "超时 hint 应写出默认值，便于用户判断"
assert "调太大" in _to_schema28["hint"], \
    "超时 hint 应说明调太大的代价（降级到下一个图床会变慢）"

# 总开关关闭 → 即使有条目也不启用（也不启动任何监听）
_p28h = _mk_p28({"enable_image_upload": False, "image_upload_services": _beds28})
asyncio.run(_p28h._setup_image_services())
assert _p28h.image_bed.enabled is False and _p28h.image_bed.uploaders == []

# 条目 upload_url 非法 → 告警忽略，其余继续；自定义图床可自由接入
_p28i = _mk_p28({"enable_image_upload": True, "image_upload_services": [
    {"__template_key": "image_bed", "enabled": True,
     "name": "坏的", "upload_url": "bad-url"},
    {"__template_key": "builtin_http", "enabled": True,
     "name": "缺 base_url 的内置", "host": "0.0.0.0", "port": 8766},
    {"__template_key": "image_bed", "enabled": True,
     "name": "我的NAS", "upload_url": "http://nas.lan:7791/api/v1/upload",
     "token": "abc", "response": "json"},
    {"__template_key": "image_bed", "enabled": True,
     "name": "img402", "upload_url": "https://img402.dev/api/free",
     "file_field": "image", "response": "json"},
    {"__template_key": "image_bed", "enabled": True,
     "name": "自建兰空", "upload_url": "http://lan.lan:8080/api/v1/upload",
     "response": "json", "headers": "Accept: application/json",
     "form_fields": "album: public"},
]})
asyncio.run(_p28i._setup_image_services())
assert [u.display_name for u in _p28i.image_bed.uploaders] == \
    ["我的NAS", "img402", "自建兰空"], \
    "非法条目应被忽略且不影响其他条目；任意地址均可自由接入"
assert _p28i.image_bed.uploaders[0].token == "abc"
assert _p28i.image_bed.uploaders[1].file_field == "image", \
    "file_field 应按条目配置传递（img402 这类字段名非 file 的图床）"
assert _p28i.image_bed.uploaders[2].headers == {"Accept": "application/json"}, \
    "headers 应按条目配置解析并传递（自定义图床按需附加请求头）"
assert _p28i.image_bed.uploaders[2].form_fields == {"album": "public"}, \
    "form_fields 应按条目配置解析并传递"
assert _IB28().file_field == "file", "file_field 默认应为 file"
assert "text" in _KIND28 and "json" in _KIND28

# __template_key 缺失时按字段特征兜底识别：base_url → 内置条目，upload_url → 图床
_p28j = _mk_p28({"enable_image_upload": True, "image_upload_services": [
    {"enabled": True, "host": "0.0.0.0", "port": 8765,
     "base_url": "http://lan.lan:8765"},
    {"enabled": True, "upload_url": "https://catbox.moe/user/api.php",
     "response": "text"},
]})
asyncio.run(_p28j._setup_image_services())
assert len(_p28j.image_bed.uploaders) == 2, _p28j.image_bed.service_names
assert isinstance(_p28j.image_bed.uploaders[0], _BIH28) and \
    isinstance(_p28j.image_bed.uploaders[1], _IB28), \
    "无 __template_key 时应按字段特征区分内置条目与图床条目"
# status_text：排障日志需一眼看出两类兜底各自的状态
assert "内置服务=开" in _p28j.image_bed.status_text and \
    "图床=开" in _p28j.image_bed.status_text, _p28j.image_bed.status_text
_p28k = _mk_p28({"enable_image_upload": True, "image_upload_services": []})
asyncio.run(_p28k._setup_image_services())
assert _p28k.image_bed.status_text == "内置服务=关(空)；图床=关(空)", \
    _p28k.image_bed.status_text
# (h) multipart 报文构造：文件字段名 / catbox 兼容 / 额外表单字段 / token
class _FormCap:
    """捕获 FormData.add_field 调用与顺序的桩（离线不联网）。"""
    def __init__(self):
        self.fields = []
        self.calls = []  # (键, 值, 关键字参数)：兼顾文件名 / Content-Type 断言
    def add_field(self, key, value, *a, **kw):
        self.fields.append((key, value))
        self.calls.append((key, value, kw))
class _RespCap:
    def __init__(self, status, text):
        self.status = status
        self._text = text
    async def text(self):
        return self._text
class _PostCap:
    def __init__(self, resp):
        self._resp = resp
    async def __aenter__(self):
        return self._resp
    async def __aexit__(self, *a):
        return False
class _SessCap:
    def __init__(self):
        self.post_args = None
    async def __aenter__(self):
        return self
    async def __aexit__(self, *a):
        return False
    def post(self, url, data=None, headers=None):
        self.post_args = (url, data, headers)
        return _PostCap(_RespCap(200, "https://img.example/x.png"))

# 离线环境无 aiohttp，按 _upload 的真实用法建最小桩模块
_ai28 = types.ModuleType("aiohttp")
sys.modules["aiohttp"] = _ai28

async def _cap28(up):
    """用桩会话跑一次真实上传路径，返回 (请求 URL, 表单桩, 请求头)。"""
    _sess = _SessCap()
    sys.modules["aiohttp"].ClientSession = lambda timeout=None: _sess
    sys.modules["aiohttp"].ClientTimeout = lambda total=None: total
    sys.modules["aiohttp"].FormData = _FormCap
    _url, _err = await up.upload(b"pngbytes")
    assert _url == "https://img.example/x.png", f"桩上传应成功: {_err}"
    _u, _data, _hdrs = _sess.post_args
    assert _u == up.upload_url
    assert isinstance(_data, _FormCap)
    return _data, _hdrs

async def _cap28_bytes(up, raw):
    """同 _cap28，但上传指定字节（用于核对文件名后缀与 Content-Type）。"""
    _sess = _SessCap()
    sys.modules["aiohttp"].ClientSession = lambda timeout=None: _sess
    sys.modules["aiohttp"].ClientTimeout = lambda total=None: total
    sys.modules["aiohttp"].FormData = _FormCap
    _url, _err = await up.upload(raw)
    assert _url == "https://img.example/x.png", f"桩上传应成功: {_err}"
    _u, _data, _hdrs = _sess.post_args
    return _data, _hdrs

# 普通图床：文件字段为 file，不附带 catbox 专有字段，无 token 不发请求头
_data, _hdrs = asyncio.run(_cap28(_IB28("https://x/u", file_field="file")))
assert _data.fields[0] == ("file", b"pngbytes"), _data.fields
assert "reqtype" not in [k for k, _ in _data.fields], "非 catbox 不得附带 reqtype"
assert _hdrs is None, "无 token / 无 headers 时不应发送请求头"

# 自定义文件字段名（img402）
_data, _ = asyncio.run(_cap28(_IB28("https://img402.dev/api/free", file_field="image")))
assert _data.fields[0] == ("image", b"pngbytes"), _data.fields

# catbox：强制 fileToUpload + reqtype=fileupload
_data, _ = asyncio.run(_cap28(_IB28("https://catbox.moe/user/api.php")))
assert _data.fields[0] == ("fileToUpload", b"pngbytes"), _data.fields
assert ("reqtype", "fileupload") in _data.fields, _data.fields

# litterbox：catbox 兼容 + form_fields 的 time=72h 必须一并发送
_data, _ = asyncio.run(_cap28(_IB28(
    "https://litterbox.catbox.moe/resources/internals/api.php",
    file_field="fileToUpload", form_fields="time: 72h")))
assert _data.fields[0] == ("fileToUpload", b"pngbytes"), _data.fields
assert ("reqtype", "fileupload") in _data.fields, _data.fields
assert ("time", "72h") in _data.fields, \
    f"litterbox 必须附带 time=72h（漏填服务端 500），实际 {_data.fields}"

# token：同时写入 Authorization 请求头与 token 表单字段
_data, _hdrs = asyncio.run(_cap28(_IB28("https://x/u", token="tk-1")))
assert _hdrs["Authorization"] == "Bearer tk-1", _hdrs
assert ("token", "tk-1") in _data.fields, _data.fields

# 文件段必须带真实图片 MIME 与对应后缀：实测 anyapi 会以
# application/octet-stream 为由拒收，imglink 会校验「内容与扩展名不符」
from astrbot_plugin_minecraft_queqiao.services.image_bed import (
    TEST_IMAGE_PNG as _PNG28,
)
_data, _ = asyncio.run(_cap28_bytes(_IB28("https://x/u"), _PNG28))
assert _data.calls[0][1] == _PNG28, "文件字段必须带真实图片字节"
assert _data.calls[0][2].get("content_type") == "image/png", _data.calls[0][2]
assert str(_data.calls[0][2].get("filename", "")).endswith(".png"), \
    _data.calls[0][2]
_DATA_WEBP28 = b"RIFF\x00\x00\x00\x00WEBP\x00\x00\x00\x00"
_data, _ = asyncio.run(_cap28_bytes(_IB28("https://x/u"), _DATA_WEBP28))
assert _data.calls[0][2].get("content_type") == "image/webp", _data.calls[0][2]
assert str(_data.calls[0][2].get("filename", "")).endswith(".webp"), \
    "webp 字节必须用 .webp 后缀，否则 imglink 会报「内容与扩展名不符」"
# 识别不出格式时回落后缀与 MIME（不能变成空后缀或 .bin）
_data, _ = asyncio.run(_cap28_bytes(_IB28("https://x/u"), b"pngbytes"))
assert str(_data.calls[0][2].get("filename", "")).endswith(".png"), \
    _data.calls[0][2]
assert _data.calls[0][2].get("content_type") == "application/octet-stream", \
    _data.calls[0][2]

# imgbb：token 以表单字段 key 提交，不发 Bearer（imgbb 不认这种鉴权）
_data, _hdrs = asyncio.run(_cap28(_IB28(
    "https://api.imgbb.com/1/upload", token="k-1",
    file_field="image", response="text")))
assert ("key", "k-1") in _data.fields, _data.fields
assert ("token", "k-1") not in _data.fields, _data.fields
assert not _hdrs or "Authorization" not in _hdrs, _hdrs

# headers 与 token 可共存，且互不覆盖
_data, _hdrs = asyncio.run(_cap28(
    _IB28("https://x/u", token="tk-1", headers="Accept: application/json")))
assert _hdrs == {"Accept": "application/json", "Authorization": "Bearer tk-1"}, \
    _hdrs

# form_fields 不得覆盖文件字段本身（文件字段先添加）
_data, _ = asyncio.run(_cap28(_IB28("https://x/u", form_fields="file: override")))
assert _data.fields[0] == ("file", b"pngbytes"), \
    f"文件字段必须最先添加且不被 form_fields 覆盖，实际 {_data.fields[0]}"

# HTTP >= 400 视为上传失败（url 为 None，原因含状态码）
class _SessCap403(_SessCap):
    def post(self, url, data=None, headers=None):
        self.post_args = (url, data, None)
        return _PostCap(_RespCap(403, "Forbidden"))
async def _cap403(up):
    _sess = _SessCap403()
    sys.modules["aiohttp"].ClientSession = lambda timeout=None: _sess
    sys.modules["aiohttp"].ClientTimeout = lambda total=None: total
    sys.modules["aiohttp"].FormData = _FormCap
    return await up.upload(b"x")
assert asyncio.run(_cap403(_IB28("https://x/u")))[0] is None
# text 模式收到非链接响应 / json 模式取不到链接：均应判为失败
class _SessCapText(_SessCap):
    def __init__(self, text):
        super().__init__(); self._t = text
    def post(self, url, data=None, headers=None):
        self.post_args = (url, data, None)
        return _PostCap(_RespCap(200, self._t))
async def _cap_text(up, text):
    _sess = _SessCapText(text)
    sys.modules["aiohttp"].ClientSession = lambda timeout=None: _sess
    sys.modules["aiohttp"].ClientTimeout = lambda total=None: total
    sys.modules["aiohttp"].FormData = _FormCap
    return await up.upload(b"x")
assert asyncio.run(_cap_text(_IB28("https://x/u"), "不是链接"))[0] is None
assert asyncio.run(_cap_text(_IB28("https://x/u", response="json"),
                            '{"status": false}'))[0] is None
# imglink 真实响应形态：数组包一层，取 images[0].url
assert asyncio.run(_cap_text(_IB28("https://imglink.cc/api/upload", response="json"),
                            '{"images": [{"id": "a", '
                            '"url": "https://imglink.cc/cdn/a.png"}], '
                            '"album": null}'))[0] == "https://imglink.cc/cdn/a.png"

print("OK  MIME 猜测 / 登记与缓存 / 字节获取 / resolve 优先级 / 图床自由接入 / multipart 报文 / 根级配置守卫")

print("\n=== 29. 游戏内图片转发到外部（forward_image_from_mc） ===")
from astrbot_plugin_minecraft_queqiao.services.message_bridge import (
    extract_image_refs as _eir29,
    strip_image_refs as _sir29,
    file_uri_to_local_path as _furi29,
    download_image_bytes as _dib29,
    MessageBridge as _MB29,
)
from astrbot_plugin_minecraft_queqiao.core.constants import (
    MAX_IMAGE_DOWNLOAD_BYTES as _MAX29,
)

# (a) 引用提取：CICode / 裸图片链接 / 去重 / 非图片链接忽略
_text_a29 = (
    "看这张 [[CICode,url=https://gchat.qpic.cn/a/b.png,name=图片]] 和 "
    "https://media.forgecdn.net/avatars/thumbnails/796/977/64/64/638157647329196977.png "
    "以及普通网页 https://example.com/page"
)
assert _eir29(_text_a29) == [
    "https://gchat.qpic.cn/a/b.png",
    "https://media.forgecdn.net/avatars/thumbnails/796/977/64/64/638157647329196977.png",
], _eir29(_text_a29)

# CICode 的 file://（用户线上用例：Windows 路径，反斜杠保留）
_file_cic29 = r"[[CICode,url=file:///D:\profile\Downloads\9b4ccc48-0e94-44ad-abf3-d3ca0487abe7.jpg]]"
assert _eir29(_file_cic29) == [
    r"file:///D:\profile\Downloads\9b4ccc48-0e94-44ad-abf3-d3ca0487abe7.jpg",
], _eir29(_file_cic29)

# 去重：同一链接出现两次只取一次
assert _eir29("[[CICode,url=https://a/b.png]] 再看 https://a/b.png") == \
    ["https://a/b.png"]

# 非图片链接（无图片扩展名）不按图片处理
assert _eir29("https://example.com/page") == []
assert _eir29("https://example.com/x.htm") == []

# (b) 剥离：已转图引用移除、失败引用保留原文、普通网页链接不动
_t_b29 = "看图 [[CICode,url=https://a/b.png]] 和 https://c/d.jpg 完"
assert _sir29(_t_b29, keep=set()) == "看图 和 完", repr(_sir29(_t_b29, keep=set()))
assert _sir29(_t_b29, keep={"https://a/b.png"}) == \
    "看图 [[CICode,url=https://a/b.png]] 和 完", \
    repr(_sir29(_t_b29, keep={"https://a/b.png"}))
assert _sir29("看 https://example.com/page 完", keep=set()) == \
    "看 https://example.com/page 完", "普通网页链接不得被剥离"

# (c) file:// 本地路径解析
assert _furi29(r"file:///D:\profile\Downloads\x.jpg") == \
    r"D:\profile\Downloads\x.jpg"
assert _furi29("file:///home/user/x.png") == "/home/user/x.png"
assert _furi29("file://localhost/C:/x.png") == "C:/x.png"
assert _furi29("https://a/b.png") is None

# (d) 下载字节：file:// 真实文件 / 缺失 / 非 http/file / 超限
_fd29, _name29 = tempfile.mkstemp(suffix=".png")
os.close(_fd29)
with open(_name29, "wb") as _f:
    _f.write(b"\x89PNG\r\n\x1a\nfake")
_uri29 = pathlib.Path(_name29).as_uri()
assert asyncio.run(_dib29(_uri29)) == b"\x89PNG\r\n\x1a\nfake"
assert asyncio.run(_dib29(_uri29, max_bytes=4)) is None, "超过 max_bytes 应返回 None"
os.unlink(_name29)
assert asyncio.run(_dib29(_uri29)) is None, "文件已删除应返回 None"
assert asyncio.run(_dib29("ftp://x/y.png")) is None
assert _MAX29 >= 1024 * 1024, "下载上限常量应 ≥1MB"

# http(s) 经 aiohttp 桩下载（离线不联网）
_HTTP29 = {}
class _Read29:
    def __init__(self, data): self._data = data
    async def read(self, n=-1):
        return self._data if n < 0 else self._data[:n]
class _Resp29:
    def __init__(self, status, data): self.status = status; self.content = _Read29(data)
class _Get29:
    def __init__(self, resp): self._resp = resp
    async def __aenter__(self): return self._resp
    async def __aexit__(self, *a): return False
class _Sess29:
    async def __aenter__(self): return self
    async def __aexit__(self, *a): return False
    def get(self, url):
        status, data = _HTTP29.get(url, (404, b""))
        return _Get29(_Resp29(status, data))
_ai29 = types.ModuleType("aiohttp")
_ai29.ClientSession = lambda timeout=None: _Sess29()
_ai29.ClientTimeout = lambda total=None: total
sys.modules["aiohttp"] = _ai29
_HTTP29["https://img.example/ok.png"] = (200, b"\x89PNG\r\n\x1a\nok")
assert asyncio.run(_dib29("https://img.example/ok.png")) == b"\x89PNG\r\n\x1a\nok"
assert asyncio.run(_dib29("https://img.example/missing.png")) is None, "404 应返回 None"
assert asyncio.run(_dib29("https://img.example/ok.png", max_bytes=3)) is None

# (e) 配置解析：默认关闭、可开启、字符串 true 兼容
assert ServerConfig.from_dict({}).forward_image_from_mc is False
assert ServerConfig.from_dict(
    {"message": {"forward_image_from_mc": True}}
).forward_image_from_mc is True
assert ServerConfig.from_dict(
    {"message": {"forward_image_from_mc": "true"}}
).forward_image_from_mc is True

# (f) 端到端：游戏内 CICode 图片 → 文本剥离 + 图片组件发送
_sent29 = []
class _Ctx29:
    async def send_message(self, umo, chain):
        _sent29.append((umo, list(chain.chain))); return True

_cfg29 = ServerConfig.from_dict({"server": {"server_name": "S29"},
    "message": {"target_sessions": ["umo:GroupMessage:29"],
                "forward_image_from_mc": True,
                "forward_chat_format": "{player}: {message}"}})
_mb29 = _MB29(_Ctx29())
_mb29.register_server(_cfg29)

_fd29b, _name29b = tempfile.mkstemp(suffix=".png")
os.close(_fd29b)
with open(_name29b, "wb") as _f:
    _f.write(b"\x89PNG\r\n\x1a\nimg")
_uri29b = pathlib.Path(_name29b).as_uri()

asyncio.run(_mb29.forward_event("S29", _cfg29, QueQiaoEvent.from_dict({
    "event_name": "PlayerChatEvent",
    "message": "看图 [[CICode,url=" + _uri29b + "]]",
    "player": {"nickname": "Steve"}})))
os.unlink(_name29b)
assert len(_sent29) == 1 and _sent29[0][0] == "umo:GroupMessage:29"
_ch29 = _sent29[0][1]
assert _ch29[0].text == "Steve: 看图", _ch29[0].text
assert len(_ch29) == 2 and _ch29[1].file.startswith("base64://"), \
    "应有文本 + 图片两个组件，图片为 base64 形态"

# 下载失败（file:// 不存在）→ 保留原始 CICode 文本、无图片组件
_sent29.clear()
asyncio.run(_mb29.forward_event("S29", _cfg29, QueQiaoEvent.from_dict({
    "event_name": "PlayerChatEvent",
    "message": "[[CICode,url=file:///nonexistent/zz.png]]",
    "player": {"nickname": "Steve"}})))
assert len(_sent29) == 1 and len(_sent29[0][1]) == 1, "下载失败不应有图片组件"
assert "[[CICode,url=file:///nonexistent/zz.png]]" in _sent29[0][1][0].text, \
    "下载失败应保留原始 CICode 文本: " + _sent29[0][1][0].text

# 关闭开关 → 纯文本原样转发、无图片组件
_cfg29off = ServerConfig.from_dict({"server": {"server_name": "S29"},
    "message": {"target_sessions": ["umo:GroupMessage:29"],
                "forward_image_from_mc": False,
                "forward_chat_format": "{player}: {message}"}})
_mb29b = _MB29(_Ctx29())
_mb29b.register_server(_cfg29off)
_sent29.clear()
asyncio.run(_mb29b.forward_event("S29", _cfg29off, QueQiaoEvent.from_dict({
    "event_name": "PlayerChatEvent",
    "message": "看图 [[CICode,url=https://img.example/ok.png]]",
    "player": {"nickname": "Steve"}})))
assert len(_sent29) == 1 and len(_sent29[0][1]) == 1, "关闭开关不应有图片组件"
assert "[[CICode" in _sent29[0][1][0].text, "关闭开关应原样保留文本"

# (g) schema 守卫：message 分组内、默认关闭、hint 提到 CICode
_sh29 = json.loads(pathlib.Path(__file__).with_name("_conf_schema.json")
                   .read_text(encoding="utf-8"))
_mi29 = _msg_items(_sh29["mc_servers"]["templates"]["server"]["items"])
assert "forward_image_from_mc" in _mi29
assert _mi29["forward_image_from_mc"]["default"] is False
assert "CICode" in _mi29["forward_image_from_mc"]["hint"]
_mk29 = list(_mi29.keys())
_img29 = _sh29["mc_servers"]["templates"]["server"]["items"]["image"]["items"]
assert list(_img29.keys())[:3] == [
    "forward_image_to_mc", "chatimage_name", "forward_image_from_mc",
], list(_img29.keys())
print("OK  引用提取 / 剥离与保留 / file 路径解析 / 下载字节 / 配置解析 / 端到端 / schema 同步")

print("\n=== 62. E33Chat 模组图片与文本互通 ===")
from astrbot_plugin_minecraft_queqiao.services.message_bridge import (
    extract_image_refs as _eir62,
    strip_image_refs as _sir62,
    build_e33chat_media_code as _bem62,
    store_e33chat_media as _sem62,
    download_image_bytes as _dib62,
    resize_e33chat_image as _rei62,
)
import astrbot_plugin_minecraft_queqiao.services.message_bridge as _mb62

# (a) 三种 E33Chat 标记都能提取
_e33_media_id62 = "0123456789abcdef0123456789abcdef"
assert _eir62(f"[[E33Emote,url=e33chat://media/{_e33_media_id62}]]") == [
    f"e33chat://media/{_e33_media_id62}"]
assert _eir62("[[E33Emote,url=https://cdn.example/e.png,name=e]]") == [
    "https://cdn.example/e.png"]
assert _eir62("[[ChatUpgrade,url=https://cdn.example/u.png,type=image]]") == [
    "https://cdn.example/u.png"]
# 属性顺序不固定（第三方协议），且非 image 类型要忽略
assert _eir62("[[ChatUpgrade,type=image,url=https://cdn.example/r.png]]") == [
    "https://cdn.example/r.png"]
assert _eir62("[[ChatUpgrade,url=https://cdn.example/a.mp3,type=audio]]") == []
# ChatImage 代码与裸链接仍然工作
assert _eir62("[[CICode,url=https://cdn.example/c.png]]") == [
    "https://cdn.example/c.png"]
assert _eir62("看图 https://cdn.example/d.png") == ["https://cdn.example/d.png"]
# 服务端媒体 ID 裸写也能认
assert _eir62(f"图 e33chat://media/{_e33_media_id62}") == [
    f"e33chat://media/{_e33_media_id62}"]
# 去重且保持顺序
assert _eir62(
    "[[E33Emote,url=https://a/1.png]] [[CICode,url=https://a/1.png]]"
) == ["https://a/1.png"]
# 严格模式只认 ChatImage
assert _eir62("[[E33Emote,url=https://cdn.example/e.png]]",
              include_e33chat=False) == []
print("OK  三种 E33Chat 标记 / 属性顺序 / 非图片类型 / 去重 / 严格模式")

# (b) 剥离：成功的剥掉、失败的保留原文
_keep62 = "https://cdn.example/keep.png"
_text62 = (
    "文字 [[E33Emote,url=https://cdn.example/ok.png]] "
    f"[[CICode,url={_keep62}]]"
)
assert _sir62(_text62, keep={_keep62}) == f"文字 [[CICode,url={_keep62}]]", (
    _sir62(_text62, keep={_keep62}))
# ChatUpgrade 与媒体 ID 同样参与剥离
assert _sir62("[[ChatUpgrade,url=https://cdn.example/u.png,type=image]] x") == "x"
assert _sir62(f"[[E33Emote,url=e33chat://media/{_e33_media_id62}]]") == ""
# 非图片类型原样保留
assert _sir62("[[ChatUpgrade,url=https://cdn.example/a.mp3,type=audio]]") != ""
print("OK  剥离成功项 / 保留失败项 / ChatUpgrade 与媒体 ID / 非图片类型保留")

# (c) 媒体码构造用 CICode（各版本都认），不用 E33Emote（3.x 只当表情）
assert _bem62(_e33_media_id62) == (
    f"[[CICode,url=e33chat://media/{_e33_media_id62}]]"), _bem62(_e33_media_id62)
assert "E33Emote" not in _bem62(_e33_media_id62), \
    "照片不能用 E33Emote（3.x 按 32px 表情渲染、旧版本不认识）"
print("OK  媒体码用 CICode / 不用 E33Emote")

# (d) 写入媒体目录 → 能原样读回
with tempfile.TemporaryDirectory(prefix="e33chat-media-") as _md62:
    _data62 = b"E33Chat test image bytes"
    _mid62, _err62 = asyncio.run(_sem62(_data62, _md62))
    assert _err62 == "" and _mid62 and _re.fullmatch(r"[0-9a-f]{32}", _mid62), (
        _mid62, _err62)
    assert (pathlib.Path(_md62) / _mid62).read_bytes() == _data62
    assert asyncio.run(_dib62(
        f"e33chat://media/{_mid62}", e33chat_media_dir=_md62)) == _data62
    # 未配置目录：读不到，且留一次可诊断告警
    _mb62._warned_missing_media_dir[0] = False
    _warns62 = []
    _orig_warn62 = _mb62.logger.warning
    _mb62.logger.warning = _warns62.append
    try:
        assert asyncio.run(_dib62(f"e33chat://media/{_mid62}")) is None
        assert any("E33Chat" in w and "未配置" in w for w in _warns62), _warns62
        _warns62.clear()
        assert asyncio.run(_dib62(f"e33chat://media/{_mid62}")) is None
        assert _warns62 == [], f"重复读取不应重复告警: {_warns62}"
    finally:
        _mb62.logger.warning = _orig_warn62
        _mb62._warned_missing_media_dir[0] = False
    # 路径穿越必须被拒
    _evil62 = _mid62
    assert asyncio.run(_dib62(
        f"e33chat://media/{_evil62}", e33chat_media_dir=_md62)) is not None
    # 空目录 / 超大文件
    assert asyncio.run(_sem62(b"", _md62))[0] is None
    assert asyncio.run(_sem62(b"x", ""))[0] is None
print("OK  媒体写入与读回 / 未配置告警只报一次 / 空数据与空目录")

# (e) 配置解析
_cfg62 = ServerConfig.from_dict({"message": {
    "mc_image_mode": "e33chat",
    "e33chat_media_dir": " D:/mc/e33chat-media ",
    "e33chat_image_max_edge": 128,
}})
assert _cfg62.mc_image_mode == "e33chat"
assert _cfg62.e33chat_media_dir == "D:/mc/e33chat-media"
assert _cfg62.e33chat_image_max_edge == 128
# 默认值与钳制
assert ServerConfig.from_dict({}).mc_image_mode == "chatimage"
assert ServerConfig.from_dict({}).e33chat_media_dir == ""
assert ServerConfig.from_dict({}).e33chat_image_max_edge == 320
assert ServerConfig.from_dict(
    {"message": {"e33chat_image_max_edge": "48"}}).e33chat_image_max_edge == 64
assert ServerConfig.from_dict(
    {"message": {"e33chat_image_max_edge": 5000}}).e33chat_image_max_edge == 2048
# 非法模式值回落到 chatimage
assert ServerConfig.from_dict(
    {"message": {"mc_image_mode": "bogus"}}).mc_image_mode == "chatimage"
print("OK  配置解析 / 默认值 / 钳制 / 非法模式回落")

# (f) schema 守卫
_sh62 = json.loads(pathlib.Path(__file__).with_name("_conf_schema.json")
                   .read_text(encoding="utf-8"))
_mi62 = _msg_items(_sh62["mc_servers"]["templates"]["server"]["items"])
assert _mi62["mc_image_mode"]["default"] == "chatimage"
assert _mi62["mc_image_mode"]["options"] == ["chatimage", "e33chat"]
assert _mi62["e33chat_media_dir"]["default"] == ""
assert _mi62["e33chat_image_max_edge"]["default"] == 320
assert "E33Chat" in _mi62["mc_image_mode"]["hint"]
print("OK  schema 默认值 / 选项 / hint")

print("OK  E33Chat 图片与文本互通全部通过")

print("\n=== 63. 配置分组重构（format / forward / image） ===")
from astrbot_plugin_minecraft_queqiao.core.models_config import (
    MESSAGE_GROUP_ALIASES as _MGA63,
    normalize_entry as _norm63,
    fold_entry as _fold63,
)

# (a) schema 形状：message 已拆成三个分组，键集合与别名表一致
_sh63 = json.loads(pathlib.Path(__file__).with_name("_conf_schema.json")
                   .read_text(encoding="utf-8"))
_srv63 = _sh63["mc_servers"]["templates"]["server"]["items"]
assert "message" not in _srv63, "message 分组应已被 format/forward/image 取代"
for _g63, _keys63 in _MGA63.items():
    assert _g63 in _srv63, f"schema 缺少分组 {_g63}"
    assert list(_srv63[_g63]["items"].keys()) == list(_keys63), (
        f"{_g63} 分组键不一致: {list(_srv63[_g63]['items'].keys())}")

# (b) 旧配置（键仍在 message）继续可用
_old63 = {"message": {
    "broadcast_format": "OLD {message}",
    "platform_names": ["a=B"],
    "forward_image_to_mc": True,
    "mc_image_mode": "e33chat",
    "e33chat_media_dir": "/tmp/x",
    "e33chat_image_max_edge": 111,
}}
_c_old63 = ServerConfig.from_dict(_old63)
assert _c_old63.broadcast_format == "OLD {message}"
assert _c_old63.platform_names == {"a": "B"}
assert _c_old63.forward_image_to_mc is True
assert _c_old63.mc_image_mode == "e33chat"
assert _c_old63.e33chat_media_dir == "/tmp/x"
assert _c_old63.e33chat_image_max_edge == 111

# (c) 新配置（键在三个新分组）同样可解析
_new63 = {
    "format": {"broadcast_format": "NEW {message}", "platform_names": ["x=Y"]},
    "forward": {"forward_image_to_mc": True},
    "image": {"mc_image_mode": "e33chat", "e33chat_media_dir": "/tmp/y",
              "e33chat_image_max_edge": 222},
}
_c_new63 = ServerConfig.from_dict(_new63)
assert _c_new63.broadcast_format == "NEW {message}"
assert _c_new63.platform_names == {"x": "Y"}
assert _c_new63.forward_image_to_mc is True
assert _c_new63.mc_image_mode == "e33chat"
assert _c_new63.e33chat_media_dir == "/tmp/y"
assert _c_new63.e33chat_image_max_edge == 222

# (d) 新旧同时存在：新分组优先（用户在新结构里改的值不被旧键覆盖）
_both63 = {"message": {"broadcast_format": "OLD"}, "format": {"broadcast_format": "NEW"}}
assert ServerConfig.from_dict(_both63).broadcast_format == "NEW"

# (e) 落盘：fold_entry 把扁平键搬进新分组，message 不残留同名字段
# fold_entry 的输入是「扁平运行时视图」：消息类键在 message 子对象里
_flat63 = {"message": {
    "broadcast_format": "F",
    "forward_image_to_mc": True,
    "mc_image_mode": "e33chat",
}}
_folded63 = _fold63(_flat63)
assert _folded63["format"]["broadcast_format"] == "F", _folded63
assert _folded63["image"]["forward_image_to_mc"] is True, _folded63
assert _folded63["image"]["mc_image_mode"] == "e33chat", _folded63
_left63 = (_folded63.get("message") or {})
assert "broadcast_format" not in _left63 and "mc_image_mode" not in _left63, (
    f"message 残留同名字段: {_left63}")

# (f) 往返：fold → 解析，值不丢
_c_rt63 = ServerConfig.from_dict(_folded63)
assert _c_rt63.broadcast_format == "F"
assert _c_rt63.forward_image_to_mc is True
assert _c_rt63.mc_image_mode == "e33chat"
print("OK  schema 三分组 / 旧配置兼容 / 新配置解析 / 新分组优先 / 落盘搬家 / 往返不丢")

# 格式模板写错不得让整条转发链路崩掉。两个方向占位符不同：群 → 游戏有
# {platform}、游戏 → 群有 {player}，写混时未知的那个**原样保留**，
# 用户自定义的其余排版不受影响（B 方案）
import astrbot_plugin_minecraft_queqiao.core.models_config as models_config_module
_fmt_cfg63 = ServerConfig.from_dict({"message": {"broadcast_format": "[{player}] {message}"}})
_rendered63 = _fmt_cfg63.render_format(
    _fmt_cfg63.broadcast_format,
    "[{platform}]{sender}: {message}",
    platform="QQ", sender="群友A", message="你好",
    display_name="MC", server_name="S",
)
assert _rendered63 == "[{player}] 你好", _rendered63

# 自定义排版完整保留，只替换认识的名字
_custom63 = ServerConfig.from_dict({"message": {
    "broadcast_format": "【{sender}】{message}（{server_name}/{platform}）{player}"}})
assert _custom63.render_format(
    _custom63.broadcast_format, "FALLBACK",
    platform="QQ", sender="群友A", message="你好",
    display_name="MC", server_name="S",
) == "【群友A】你好（S/QQ）{player}"

# 语法错误（漏写右花括号）无法解析 → 回退默认格式
_broken63 = ServerConfig.from_dict({"message": {"broadcast_format": "{message"}})
assert _broken63.render_format(
    _broken63.broadcast_format, "[{sender}] {message}",
    platform="QQ", sender="A", message="hi", display_name="MC", server_name="S",
) == "[A] hi"

# 合法模板正常渲染
_ok63 = ServerConfig.from_dict({"message": {"broadcast_format": "<{sender}> {message}"}})
assert _ok63.render_format(
    _ok63.broadcast_format, "FALLBACK",
    platform="QQ", sender="A", message="hi", display_name="MC", server_name="S",
) == "<A> hi"

# 转义语义与 str.format 一致：{{ }} 输出单个花括号
_esc63 = ServerConfig.from_dict({"message": {"broadcast_format": "{{{sender}}}"}})
assert _esc63.render_format(
    _esc63.broadcast_format, "FALLBACK",
    platform="QQ", sender="A", message="hi", display_name="MC", server_name="S",
) == "{A}"

# 游戏 → 群方向：未知占位符同样保留
_chat63 = ServerConfig.from_dict({"message": {"forward_chat_format": "{bogus} {message}"}})
from astrbot_plugin_minecraft_queqiao.services.message_bridge import (
    MessageBridge as _MB63,
)
assert _MB63._format_chat(_chat63, "Alex", "你好") == "{bogus} 你好", (
    _MB63._format_chat(_chat63, "Alex", "你好"))

# 未知占位符只告警一次（同一模板重复转发不刷屏）
_warns63 = []
_orig_warn63 = models_config_module.logger.warning
models_config_module.logger.warning = _warns63.append
try:
    models_config_module._warned_formats.clear()
    for _ in range(3):
        _fmt_cfg63.render_format(
            _fmt_cfg63.broadcast_format, "F",
            platform="QQ", sender="A", message="hi",
            display_name="MC", server_name="S",
        )
    assert len(_warns63) == 1, _warns63
    assert "{player}" in _warns63[0], _warns63
finally:
    models_config_module.logger.warning = _orig_warn63
    models_config_module._warned_formats.clear()
print("OK  未知占位符原样保留 / 自定义排版不丢 / 语法错误回退 / 转义 / 双向 / 告警只一次")

print("\n=== 30. 在线玩家三层兜底（RCON list → SLP sample → 人数） ===")
from astrbot_plugin_minecraft_queqiao.core.models import (
    PlayerListResult as _PLR30, ServerStatus as _SS30,
)
from astrbot_plugin_minecraft_queqiao.core.queqiao_client import QueQiaoTimeout as _QT30
from astrbot_plugin_minecraft_queqiao.core.server_manager import ServerInstance as _SI30
from astrbot_plugin_minecraft_queqiao.services.renderer import InfoRenderer as _IR30
from astrbot_plugin_minecraft_queqiao.core.models_config import ServerConfig as _S30

# (a) ServerStatus 解析 players.sample：剥离 § 格式码、跳过空名/畸形项
_st30 = _SS30.from_dict({
    "server_type": "Fabric", "server_version": "1.20.1",
    "server_list_ping": {"players": {"online": 2, "max": 20, "sample": [
        {"name": "Player_A", "id": "00000000-0000-0000-0000-000000000001"},
        {"name": "§6Steve", "id": "00000000-0000-0000-0000-000000000000"},
        {"name": "", "id": "x"},      # 空名跳过
        "not-a-dict",                  # 畸形项跳过
        {"id": "y"},                   # 无名跳过
    ]}}})
assert _st30.online_player_names == ["Player_A", "Steve"], _st30.online_player_names
assert _st30.player_sample[0] == \
    ("Player_A", "00000000-0000-0000-0000-000000000001"), _st30.player_sample[0]
# 真实在线查询形态：sample 带真实玩家名+UUID（对应用户服 8.162.6.112:59209）
# 无 sample 字段 / 无 players / 空对象 均不得抛异常
assert _SS30.from_dict({"players": {"online": 0, "max": 20}}).online_player_names == []
assert _SS30.from_dict({}).online_player_names == []
assert _SS30.from_dict("not-a-dict").online_player_names == []

# (b) 渲染：四种 source 分支
# rcon 完整名单（未带 channel 不标注，兼容旧调用归一化）
assert _IR30.format_player_list("S", _PLR30(names=["A", "B"], source="rcon"), "生存服") \
    == "👥 服务器 生存服 在线 2 人：\nA、B"
# rcon 按 rcon_channel 细分标注本次实际取数通道
assert _IR30.format_player_list("S", _PLR30(
    names=["A", "B"], source="rcon", rcon_channel="queqiao"), "生存服") \
    == "👥 服务器 生存服 在线 2 人（鹊桥RCON）：\nA、B"
assert _IR30.format_player_list("S", _PLR30(
    names=["A", "B"], source="rcon", rcon_channel="direct")) \
    == "👥 服务器 S 在线 2 人（直连RCON）：\nA、B"
# rcon 未带 channel（旧调用归一化）不标注，保持无括注
assert _IR30.format_player_list("S", _PLR30(
    names=["A", "B"], source="rcon", rcon_channel="")) \
    == "👥 服务器 S 在线 2 人：\nA、B"
# slp 来源标「在线查询」（不再带「可能不全」）
_slp_out = _IR30.format_player_list(
    "S", _PLR30(names=["A"], online=1, max=20, source="slp"))
assert "在线 1 人" in _slp_out and "在线查询" in _slp_out \
    and "可能不全" not in _slp_out and "A" in _slp_out, _slp_out
# count 来源：只有人数，提示未开 RCON 且在线查询未返回名
_cnt_out = _IR30.format_player_list(
    "S", _PLR30(online=3, max=20, source="count"), "生存服")
assert "在线 3/20 人" in _cnt_out and "未返回玩家名" in _cnt_out, _cnt_out
# count 且 0 人在线 → 视同没人在线（服务器无人时往往连 sample 键都不返回）
assert _IR30.format_player_list("S", _PLR30(online=0, max=20, source="count")) \
    == "👥 服务器 S 当前没有玩家在线"
# none 来源：失败提示
assert "无法获取" in _IR30.format_player_list("S", _PLR30(source="none"))
# rcon 但空名单（确实没人在线）
assert _IR30.format_player_list("S", _PLR30(names=[], source="rcon")) \
    == "👥 服务器 S 当前没有玩家在线"
# 向后兼容：直接传 list[str] / None（第 21 组契约不破坏）
assert _IR30.format_player_list("S", ["Steve"]) == "👥 服务器 S 在线 1 人：\nSteve"
assert "无法获取" in _IR30.format_player_list("S", None)

# (c) fetch_player_list 三层兜底顺序
class _Cli30:
    """鹊桥客户端桩：可控 connected / get_status / send_rcon_command。"""
    def __init__(self, connected=True, status=None,
                 rcon_out=None, rcon_timeout=False):
        self.connected = connected
        self._status = status
        self._rcon_out = rcon_out
        self._rcon_timeout = rcon_timeout
        self.rcon_calls = 0
    async def get_status(self): return self._status
    async def send_rcon_command(self, cmd):
        self.rcon_calls += 1
        if self._rcon_timeout:
            raise _QT30("send_rcon_command", 10)
        return self._rcon_out
class _Rcon30:
    def __init__(self, enabled=False, out=None):
        self.enabled = enabled; self._out = out; self.calls = []
    async def execute(self, cmd):
        self.calls.append(cmd); return self._out

def _mk_inst30(client, rcon=None):
    _i = _SI30(_S30.from_dict({"server": {"server_name": "S30"}}))
    _i.client = client; _i.rcon = rcon or _Rcon30()
    return _i

# c1) RCON list 成功 → source=rcon，不再查 SLP（进入面板/手动刷新 force 探测场景）
_i1 = _mk_inst30(_Cli30(connected=True,
    rcon_out="There are 2 of a max of 20 players online: A, B"))
_r1 = asyncio.run(_i1.fetch_player_list(force_rcon=True))
assert _r1.source == "rcon" and _r1.rcon_channel == "queqiao" \
    and _r1.names == ["A", "B"], (_r1.source, _r1.rcon_channel, _r1.names)
assert _i1.client.rcon_calls == 1

# c2) 鹊桥未开 RCON（send_rcon 返回 None）+ 直连 RCON 未配 → 退 SLP sample（免 RCON）
#     对应用户服场景：不开 RCON 也能拿到玩家名
_i2 = _mk_inst30(_Cli30(connected=True, rcon_out=None,
    status={"server_list_ping": {"players": {"online": 1, "max": 20, "sample": [
        {"name": "Player_A", "id": "00000000-0000-0000-0000-000000000001"}]}}}))
_r2 = asyncio.run(_i2.fetch_player_list())
assert _r2.source == "slp" and _r2.names == ["Player_A"], (_r2.source, _r2.names)
assert _r2.online == 1 and _r2.max == 20

# c3) RCON 失败 + SLP sample 为空但有人数 → source=count
_i3 = _mk_inst30(_Cli30(connected=True, rcon_out=None,
    status={"server_list_ping": {"players": {"online": 5, "max": 20}}}))
_r3 = asyncio.run(_i3.fetch_player_list())
assert _r3.source == "count" and _r3.names == [] and _r3.online == 5, \
    (_r3.source, _r3.online)

# c4) 全失败（鹊桥未连、无 RCON）→ source=none
_i4 = _mk_inst30(_Cli30(connected=False, status=None))
_r4 = asyncio.run(_i4.fetch_player_list())
assert _r4.source == "none" and _r4.names == [], (_r4.source, _r4.names)

# c5) 鹊桥执行 list 超时（结果未知）→ 不走直连 RCON 重发（避免执行两遍），
#     而是降级到 SLP sample（属不同查询，不构成重发）
_rto = _Rcon30(enabled=True, out="rcon-out")
_i5 = _mk_inst30(_Cli30(connected=True, rcon_timeout=True,
    status={"server_list_ping": {"players": {"online": 1, "max": 20, "sample": [
        {"name": "Steve", "id": "u"}]}}}), _rto)
_r5 = asyncio.run(_i5.fetch_player_list())
assert _r5.source == "slp" and _r5.names == ["Steve"], (_r5.source, _r5.names)
assert _rto.calls == [], "RCON list 超时后不得走直连 RCON 重发（会执行两遍）"

# c6) 直连 RCON 兜底仍生效：鹊桥未连但配了直连 RCON → source=rcon
_i6 = _mk_inst30(_Cli30(connected=False),
    _Rcon30(enabled=True,
            out="There are 1 of a max of 20 players online: Steve"))
_r6 = asyncio.run(_i6.fetch_player_list())
assert _r6.source == "rcon" and _r6.rcon_channel == "direct" \
    and _r6.names == ["Steve"], (_r6.source, _r6.rcon_channel, _r6.names)
# c7) 鹊桥 RCON 已确认不可用（False）后不再重复探测：
#     进入面板/手动刷新（force）探测确认不可用后，普通请求降级走 SLP
#     sample，不再向未开启 RCON 的鹊桥端发 send_rcon_command
_i7 = _mk_inst30(_Cli30(connected=True, rcon_out=None,
    status={"server_list_ping": {"players": {"online": 1, "max": 20, "sample": [
        {"name": "Steve", "id": "u"}]}}}))
_r7a = asyncio.run(_i7.fetch_player_list(force_rcon=True))
assert _i7.queqiao_rcon_ok is False and _i7.client.rcon_calls == 1
_r7b = asyncio.run(_i7.fetch_player_list())
assert _i7.client.rcon_calls == 1, "已确认鹊桥 RCON 不可用后不得重复探测"
assert _r7b.source == "slp" and _r7b.names == ["Steve"]
# 未确认（None，如重连后）状态下，普通请求不主动探测（探测只由 force 触发）
_i7d = _mk_inst30(_Cli30(connected=True, rcon_out=None,
    status={"server_list_ping": {"players": {"online": 1, "max": 20, "sample": [
        {"name": "Steve", "id": "u"}]}}}))
_r7d = asyncio.run(_i7d.fetch_player_list())
assert _i7d.client.rcon_calls == 0, "未确认状态下的普通请求不主动探测 RCON"
assert _i7d.queqiao_rcon_ok is None and _r7d.source == "slp"
# 重连（None）后再次进入面板/手动刷新（force）→ 恢复探测
_i7.queqiao_rcon_ok = None
_i7.client._rcon_out = "There are 1 of a max of 20 players online: Steve"
_r7c = asyncio.run(_i7.fetch_player_list(force_rcon=True))
assert _i7.client.rcon_calls == 2 and _r7c.source == "rcon" \
    and _r7c.rcon_channel == "queqiao", (_i7.client.rcon_calls, _r7c.source)
# c8) 手动刷新（force_rcon=True）：每次都会重置「不可用」结论重新探测一次，
#     确认不可用后普通取数保持静默，直到下一次 force（再次进入面板/手动刷新）
_i8 = _mk_inst30(_Cli30(connected=True, rcon_out=None,
    status={"server_list_ping": {"players": {"online": 0, "max": 20}}}))
asyncio.run(_i8.fetch_player_list(force_rcon=True))
assert _i8.queqiao_rcon_ok is False and _i8.client.rcon_calls == 1
asyncio.run(_i8.fetch_player_list(force_rcon=True))
assert _i8.client.rcon_calls == 2, "再次进入面板/手动刷新应重新探测一次鹊桥 RCON"
assert _i8.queqiao_rcon_ok is False
asyncio.run(_i8.fetch_player_list())
assert _i8.client.rcon_calls == 2, "确认不可用后普通取数不得再探测"
# force 但鹊桥未连接：不重置（无意义），直接走其它通道
_i8b = _mk_inst30(_Cli30(connected=False))
_i8b.queqiao_rcon_ok = False
asyncio.run(_i8b.fetch_player_list(force_rcon=True))
assert _i8b.queqiao_rcon_ok is False
print("OK  sample 解析(剥离§/跳畸形) / 渲染含RCON通道细分 / 三层兜底顺序 / 超时不重发降级 SLP / 鹊桥RCON不可用不重复探测 / 每次force重新探测且普通取数静默")

print("\n全部离线逻辑校验通过 ✅（含在线玩家三层兜底）")

print("\n=== 31. 多服务器：数字编号指定目标与单服省略 ===")
from astrbot_plugin_minecraft_queqiao.handlers.commands import CommandHandler as _CH31
from astrbot_plugin_minecraft_queqiao.core.models_config import ServerConfig as _SC31
import astrbot_plugin_minecraft_queqiao.handlers.commands as _cmd_mod31
import astrbot_plugin_minecraft_queqiao.core.constants as _c31


class _Inst31:
    """服务器实例桩：含 _resolve_target/_ambiguous_hint 关心的字段。"""
    def __init__(self, sid, name=None, connected=True):
        self.server_name = sid
        self.connected = connected
        cfg = {"server": {"server_name": sid}}
        if name:
            cfg["server"]["display_name"] = name
        self.config = _SC31.from_dict(cfg)


class _SM31:
    """ServerManager 桩：all 返回配置顺序（与 mc servers 一致）。"""
    def __init__(self, insts):
        self._insts = list(insts)
    def get(self, sid):
        for i in self._insts:
            if i.server_name == sid:
                return i
        return None
    def all(self):
        return list(self._insts)


class _Ev31:
    """事件桩：仅含 unified_msg_origin。"""
    def __init__(self, umo="umo:GroupMessage:1"):
        self.unified_msg_origin = umo


# (a) 死代码已彻底移除：旧的「回复编号选择」pending 机制从未真正接线
assert not hasattr(_cmd_mod31, "PendingAction"), "PendingAction 死代码应移除"
assert not hasattr(_c31, "PENDING_ACTION_TTL"), "常量 PENDING_ACTION_TTL 应移除"
for _dead in ("has_pending_action", "set_pending", "resolve_selection",
              "build_selection_action", "_make_selection_hint", "PendingAction"):
    assert not hasattr(_CH31, _dead), f"死方法/类 {_dead} 应移除"

# (b) _split_optional_target：仅多服时拆首 token 数字编号，单服一律不拆
_h1 = _CH31(_SM31([_Inst31("s1")]), None, None)            # 单服
_h2 = _CH31(_SM31([_Inst31("survival", "生存服"),
                   _Inst31("creative", "创造服")]), None, None)  # 多服
# 单服不拆：首 token 是数字也当内容（避免 mc say 123 被误当编号）
assert _h1._split_optional_target("1 say hi") == (None, "1 say hi")
assert _h1._split_optional_target("say hi") == (None, "say hi")
# 多服首 token 有效数字 → 拆出编号字符串 + 剩余
assert _h2._split_optional_target("1 time set day") == ("1", "time set day")
assert _h2._split_optional_target("2") == ("2", ""), "仅编号无后续 → rest 空"
# 多服首 token 非数字 → 不拆
assert _h2._split_optional_target("time set day") == (None, "time set day")
# 多服首 token 数字超出范围 → 不拆（交给自动定位，由提示告知可用范围）
assert _h2._split_optional_target("3 time set day") == (None, "3 time set day")
# 空文本
assert _h2._split_optional_target("") == (None, "")
assert _h2._split_optional_target("   ") == (None, "")

# (c) 单服：省略编号自动命中那台（核心需求：只有一个服务器时能省略）
_srv, _hint = _h1._resolve_target(_Ev31(), "")
assert _srv is not None and _srv.server_name == "s1" and _hint is None, (_srv, _hint)
# 单服写编号 1 也行（1 = 那台）
_srv, _hint = _h1._resolve_target(_Ev31(), "1")
assert _srv.server_name == "s1" and _hint is None
# 单服写超出范围的编号（2）→ 提示超出范围
_srv, _hint = _h1._resolve_target(_Ev31(), "2")
assert _srv is None and "2" in _hint and "1-1" in _hint, _hint

# (d) 多服：省略编号 → 提示加编号，hint 含 1./2. 编号与显示名
_srv, _hint = _h2._resolve_target(_Ev31(), "")
assert _srv is None
assert "1." in _hint and "生存服" in _hint, _hint
assert "2." in _hint and "创造服" in _hint, _hint
assert "mc cmd 1" in _hint, _hint
# 多服编号 1/2 命中对应那台（核心需求：两台 MC 接一个群能分开下指令）
_srv, _ = _h2._resolve_target(_Ev31(), "1"); assert _srv.server_name == "survival"
_srv, _ = _h2._resolve_target(_Ev31(), "2"); assert _srv.server_name == "creative"
# 多服编号超出范围 → 提示可用范围
_srv, _hint = _h2._resolve_target(_Ev31(), "3")
assert _srv is None and "3" in _hint and "1-2" in _hint, _hint
# 多服非数字 → 提示需为数字
_srv, _hint = _h2._resolve_target(_Ev31(), "x")
assert _srv is None and "数字" in _hint, _hint

# (e) 无服务器：任何情况都提示先配置
_h0 = _CH31(_SM31([]), None, None)
_srv, _hint = _h0._resolve_target(_Ev31(), "")
assert _srv is None and "尚未配置" in _hint, _hint
_srv, _hint = _h0._resolve_target(_Ev31(), "1")
assert _srv is None and "尚未配置" in _hint, "无服时给编号也应提示未配置"

# (f) help 文案已带编号说明
_help = _h2.help_text()
assert "mc status [编号|地址]" in _help, "status 支持编号或地址直连"
assert "mc list [编号|地址]" in _help, "list 支持编号或地址直连"
assert "mc cmd [编号] <指令>" in _help
assert "mc player [编号] <玩家ID>" in _help
assert "数字编号" in _help, "help 应说明多服加编号/单服省略规则"
assert "127.0.0.1:25565" in _help, "help 应示例地址直连语法"
print("OK  数字编号拆分(仅多服) / 单服省略自动命中 / 多服提示含编号列表 / "
      "死代码已移除 / help 已同步")

print("\n=== 32. 重复 server_name 告警发送到目标会话 ===")
from astrbot_plugin_minecraft_queqiao.main import MinecraftQueQiaoPlugin as _P32
from astrbot_plugin_minecraft_queqiao.core.models_config import ServerConfig as _SC32
import asyncio as _asyncio32


class _Ctx32:
    """context 桩：记录 send_message 调用。"""
    def __init__(self):
        self.sent = []
    async def send_message(self, umo, chain):
        self.sent.append((umo, chain))


from astrbot_plugin_minecraft_queqiao.services.message_bridge import MessageBridge as _MB32

class _Self32:
    """插件桩 self：仅含 context 与共用的逐会话发送方法。"""
    _send_text_to_sessions = _P32._send_text_to_sessions

    def __init__(self, ctx):
        self.context = ctx
        self.message_bridge = _MB32(ctx)


# (a) 有目标会话：告警发到每个 target_session，文本包含重复的 server_name
_ctx32 = _Ctx32()
_cfg_dup = _SC32.from_dict({
    "server": {"server_name": "survival"},
    "target_sessions": ["aiocqhttp:GroupMessage:111", "telegram:GroupMessage:222"],
})
_asyncio32.run(_P32._notify_duplicate_server(_Self32(_ctx32), _cfg_dup))
assert len(_ctx32.sent) == 2, _ctx32.sent
assert [umo for umo, _ in _ctx32.sent] == [
    "aiocqhttp:GroupMessage:111", "telegram:GroupMessage:222"]
for _, chain in _ctx32.sent:
    _text = chain.chain[0].text
    assert "重复" in _text and "survival" in _text, _text

# (b) 无目标会话：静默不发
_ctx32b = _Ctx32()
_cfg_no_target = _SC32.from_dict({"server": {"server_name": "survival"}})
_asyncio32.run(_P32._notify_duplicate_server(_Self32(_ctx32b), _cfg_no_target))
assert _ctx32b.sent == [], "无 target_sessions 不应发送告警"

# (c) 发送失败（平台不可用）不中断启动
class _CtxFail32:
    async def send_message(self, umo, chain):
        raise RuntimeError("平台不可用")
_fail32 = _Self32(_CtxFail32())
_asyncio32.run(_P32._notify_duplicate_server(_fail32, _cfg_dup))  # 不应抛异常
print("OK  重复告警发到目标会话 / 无会话不发 / 发送失败安全降级")

print("\n=== 33. 服务器列表展示显示名称（handle_servers） ===")
import asyncio as _asyncio33
from astrbot_plugin_minecraft_queqiao.handlers.commands import CommandHandler as _CH33
from astrbot_plugin_minecraft_queqiao.core.server_manager import ServerManager as _SM33
from astrbot_plugin_minecraft_queqiao.core.models_config import ServerConfig as _SC33

_sm33 = _SM33()
_cfg_s1 = _SC33.from_dict({
    "server": {"server_name": "Server", "display_name": "方可梦"},
})
_cfg_s2 = _SC33.from_dict({
    "server": {"server_name": "Server1", "display_name": "原版服"},
})
_cfg_s3 = _SC33.from_dict({
    "server": {"server_name": "Server3", "display_name": ""},
})
_cfg_s4 = _SC33.from_dict({
    "server": {"server_name": "Server4", "display_name": "Server4"},
})
_inst1 = _sm33.add(_cfg_s1)
_inst2 = _sm33.add(_cfg_s2)
_inst3 = _sm33.add(_cfg_s3)
_inst4 = _sm33.add(_cfg_s4)

_ch33 = _CH33(server_manager=_sm33, binding_service=None, renderer=None)
_res33 = _asyncio33.run(_ch33.handle_servers(None))

assert "- 方可梦 (Server)（正向）：🔴 未连接" in _res33, _res33
assert "- 原版服 (Server1)（正向）：🔴 未连接" in _res33, _res33
assert "- Server3（正向）：🔴 未连接" in _res33, _res33
assert "- Server4（正向）：🔴 未连接" in _res33, _res33
print("OK  有 display_name 显示「显示名称 (server_name)」、无 display_name 或与 server_name 相同时仅显示 server_name")

print("\n=== 34. Web API 控制器与 Metrics 指标系统 ===")
import asyncio as _asyncio34
from astrbot_plugin_minecraft_queqiao.services.metrics import MetricsCollector as _MC34
from astrbot_plugin_minecraft_queqiao.services.web_api import WebApiController as _WAC34
from astrbot_plugin_minecraft_queqiao.core.models import ServerStatus as _SS34, PlayerListResult as _PLR34

# (a) ServerStatus.to_dict 与 PlayerListResult.to_dict 结构校验
_ss34 = _SS34(
    server_type="Paper",
    server_version="1.20.4",
    online_players=5,
    max_players=100,
    description="§aWelcome to Minecraft!",
    cpu_cores=8,
    system_load=1.23,
    memory_total=1024 * 1024 * 1024 * 8,
    memory_used=1024 * 1024 * 1024 * 2,
    memory_percentage=25.0,
    player_sample=[("Steve", "uuid-1"), ("Alex", "uuid-2")],
)
_ss_dict = _ss34.to_dict()
assert _ss_dict["server_type"] == "Paper"
assert _ss_dict["online_players"] == 5
assert _ss_dict["online_player_names"] == ["Steve", "Alex"]
assert len(_ss_dict["player_sample"]) == 2
assert "25.0%" in _ss_dict["memory_usage_text"]

_plr34 = _PLR34(names=["Steve", "Alex"], source="rcon", rcon_channel="queqiao")
_plr_dict = _plr34.to_dict()
assert _plr_dict["names"] == ["Steve", "Alex"]
assert _plr_dict["source"] == "rcon"
assert _plr_dict["rcon_channel"] == "queqiao"
assert _plr_dict["online"] == 2

# (a2) ServerStatus 扩展字段：get_status 完整返回的解析与序列化
# （notes §7.1：jvm_memory / process_load / load_average / SLP 健康 /
#  timestamp / enforcesSecureChat / physical free）
_ss34_full = _SS34.from_dict({
    "timestamp": 1775444822691,
    "server_type": "forge",
    "server_version": "1.21",
    "server_list_ping": {
        "available": True,
        "host": "127.0.0.1", "port": 25565,
        "reason": "ok", "error": None,
        "enforcesSecureChat": True,
        "players": {"online": 0, "max": 20},
    },
    "cpu_information": {
        "cpu_cores": 16, "load_average": -1.0,
        "system_load": 0.0, "process_load": -1.0,
    },
    "memory_information": {
        "physical_memory": {
            "total": 34278875136, "free": 14827216896,
            "used": 19451658240, "percentage": 56.75,
        },
        "jvm_memory": {
            "total": 486539264, "free": 95978912,
            "max": 8573157376, "used": 390560352, "percentage": 4.56,
        },
    },
})
_sd34 = _ss34_full.to_dict()
assert _sd34["timestamp"] == 1775444822691
assert abs(_sd34["timestamp_seconds"] - 1775444822.691) < 1e-6
assert _sd34["slp_available"] is True
assert _sd34["slp_reason"] == "ok"
assert _sd34["slp_error"] == ""
assert _sd34["enforces_secure_chat"] is True
assert _sd34["process_load"] == -1.0, "不可用保留原值，由展示层过滤"
assert _sd34["load_average"] == -1.0
assert _sd34["memory_free"] == 14827216896
_jvm34 = _sd34["jvm_memory"]
assert _jvm34["total"] == 486539264 and _jvm34["max"] == 8573157376
assert "372.5MB / 8176.0MB" in _jvm34["heap_text"], _jvm34["heap_text"]
assert abs(_jvm34["heap_percentage"] - 4.56) < 0.01, _jvm34["heap_percentage"]
# 三段式：已用 / 已申请(committed) / 上限(max)，百分比 used/max
assert (
    "372MB 已用 / 464MB 已申请 / 8176MB 上限 (4.6%)"
    in _jvm34["heap_detail_text"]
), _jvm34["heap_detail_text"]
assert "372.5MB / 464.0MB" in _jvm34["usage_text"], _jvm34["usage_text"]
# 缺省/畸形输入不抛异常，扩展字段保持空值
_ss34_empty = _SS34.from_dict("not-a-dict")
assert _ss34_empty.to_dict()["jvm_memory"]["heap_text"] == "未知"
assert _ss34_empty.to_dict()["jvm_memory"]["heap_detail_text"] == "未知"
# 键存在但值为 null → None（区别于明确 false/0/-1）
assert _SS34.from_dict({"server_list_ping": {"available": None}}).slp_available is None
assert _SS34.from_dict({"server_list_ping": {"available": False}}).slp_available is False
assert _SS34.from_dict({"cpu_information": {"process_load": None}}).process_load is None

# (a3) format_status 渲染 JVM/进程负载（命令 /ai 状态 文本输出）
from astrbot_plugin_minecraft_queqiao.services.renderer import InfoRenderer as _IR34
# 同机部署：注入与鹊桥 MemTotal 一致的宿主机内存 → 物理内存按 MemAvailable 修正
_host_mem34 = {
    "MemTotal": _ss34_full.memory_total,
    "MemAvailable": _ss34_full.memory_total - 2 * 1024 ** 3,
}
_fmt34 = _IR34.format_status("SrvForge", _ss34_full, host_mem=_host_mem34)
assert "JVM 堆：372MB 已用 / 464MB 已申请 / 8176MB 上限 (4.6%)" in _fmt34, _fmt34
assert "进程" not in _fmt34, f"process_load=-1 应被过滤: {_fmt34}"
assert "系统 0.00" in _fmt34, _fmt34
# 修正后物理内存 = 2G used / 31.9G total (6.3%)，空闲 = MemAvailable（30643MB）
assert "内存：2048.0MB / 32690.9MB (6.3%)" in _fmt34, _fmt34
assert "空闲：30643MB" in _fmt34, _fmt34
# 跨机部署（MemTotal 不匹配）：物理内存清零不展示，只保留 JVM
_fmt34_remote = _IR34.format_status(
    "SrvForge", _ss34_full,
    host_mem={"MemTotal": 16 * 1024 ** 3, "MemAvailable": 8 * 1024 ** 3},
)
assert "内存：" not in _fmt34_remote, f"跨机不应展示物理内存: {_fmt34_remote}"
assert "空闲：" not in _fmt34_remote, _fmt34_remote
assert "JVM 堆：372MB 已用 / 464MB 已申请 / 8176MB 上限 (4.6%)" in _fmt34_remote, _fmt34_remote

# (a4) correct_physical_memory 单元断言：同机修正 / 跨机清零 / 无数据不动
from astrbot_plugin_minecraft_queqiao.services import host_mem as _hm34
from astrbot_plugin_minecraft_queqiao.services.host_mem import (
    correct_physical_memory as _cpm34,
)
# 同机：used = MemTotal - MemAvailable（排除 page cache）
_smem34 = _SS34(
    memory_total=8 * 1024 ** 3, memory_used=7 * 1024 ** 3,
    memory_percentage=87.5,
).to_dict()
_cmem34 = _cpm34(
    _smem34, {"MemTotal": 8 * 1024 ** 3, "MemAvailable": 2 * 1024 ** 3}
)
assert _cmem34["memory_used"] == 6 * 1024 ** 3, _cmem34
assert _cmem34["memory_free"] == 2 * 1024 ** 3, _cmem34
assert _cmem34["memory_percentage"] == 75.0, _cmem34
# 跨机：物理内存清零，面板只保留 JVM
_smem34b = _SS34(
    memory_total=64 * 1024 ** 3, memory_used=32 * 1024 ** 3,
    memory_percentage=50.0,
).to_dict()
_cmem34b = _cpm34(
    _smem34b, {"MemTotal": 8 * 1024 ** 3, "MemAvailable": 2 * 1024 ** 3}
)
assert _cmem34b["memory_total"] == 0, _cmem34b
assert _cmem34b["memory_usage_text"] == "未知", _cmem34b
# 无 memory_total（旧版鹊桥/字段缺失）：原样不动
_smem34c = _SS34().to_dict()
assert _cpm34(
    _smem34c, {"MemTotal": 8 * 1024 ** 3, "MemAvailable": 2 * 1024 ** 3}
) is _smem34c
# 读不到 meminfo（非 Windows）：无法判定部署形态 → 清零隐藏
_orig_read34 = _hm34.read_host_meminfo
_hm34.read_host_meminfo = lambda: None  # type: ignore[method-assign]
try:
    _smem34d = _SS34(
        memory_total=8 * 1024 ** 3, memory_used=7 * 1024 ** 3,
        memory_percentage=87.5,
    ).to_dict()
    _cmem34d = _cpm34(_smem34d)
    assert _cmem34d["memory_total"] == 0, _cmem34d
    assert _cmem34d["memory_usage_text"] == "未知", _cmem34d
finally:
    _hm34.read_host_meminfo = _orig_read34

# (b) MetricsCollector 计数与发布订阅
_mc34 = _MC34(max_history=10)
_q34 = _mc34.subscribe()
_item34 = _mc34.record_event("chat", "srv1", "<Steve> hello", {"msg": "hello"})
assert _item34.id == 1
assert _mc34.events_by_type["chat"] == 1
assert not _q34.empty()
_msg34 = _q34.get_nowait()
assert _msg34["summary"] == "<Steve> hello"
_mc34.unsubscribe(_q34)

_mc34.record_relay_to_ast("srv1", 2)
_mc34.record_relay_to_mc("srv1", 3)
_mc34.record_echo_suppressed("srv1", "test echo")
_mc34.record_ai_chat("srv1", "Steve", "how are you?", True)
_mc34.record_command_execution("srv1", "list", "queqiao")
_mc34.record_command_execution("srv1", "tps", "direct")
_mc34.record_command_execution("srv1", "stop", None)
_mc34.record_image_relayed(1)

_stats34 = _mc34.get_stats()
assert _stats34["relayed_to_ast_total"] == 2
assert _stats34["relayed_to_mc_total"] == 3
assert _stats34["echo_suppressed_total"] == 1
assert _stats34["ai_chat_total"] == 1
assert _stats34["ai_chat_success_total"] == 1
assert _stats34["cmd_executed_by_channel"] == {"queqiao": 1, "direct": 1, "failed": 1}
assert _stats34["images_relayed_total"] == 1
assert len(_mc34.get_history(limit=5)) >= 3
# 累计互通事件 = 游戏 → 外部（事件类型计数，如上面 1 条 chat） + 外部 → 游戏（3 条群转发）
assert _stats34["total_events"] == 4, _stats34["total_events"]
# 网页广播（relay）也计入 total_events 与 events_by_type
_mc34.record_event("relay", "srv1", "Web广播: hi", {"message": "hi"})
assert _mc34.events_by_type["relay"] == 1
assert _mc34.get_stats()["total_events"] == 5

# (c) WebApiController 路由注册与接口逻辑
class _MockContext34:
    def __init__(self):
        self.routes = []
    def register_web_api(self, path, handler, methods, desc):
        self.routes.append((path, handler, methods, desc))

from pathlib import Path as _Path34
_mock_ctx34 = _MockContext34()
# configs 的 key 需与 server_manager 中的实例 server_name 对齐，get_servers 才能查到实例
_configs34 = {
    "Server": _cfg_s1,
    "Server1": _cfg_s2,
}
# 持久化终端日志存储（临时目录），供仪表盘跨会话恢复历史
from astrbot_plugin_minecraft_queqiao.services.terminal_log import TerminalLogStore as _TLS34
_tls34 = _TLS34(_Path34("/tmp/queqiao_test_terminal"))
_tls34.load()
_wac34 = _WAC34(
    context=_mock_ctx34,
    server_manager=_sm33,
    binding_service=BindingService(_Path34("/tmp")),
    image_bed=None,
    metrics=_mc34,
    configs=_configs34,
    terminal_logs=_tls34,
)
_wac34.register_routes()
# 25 条原有（其中 /config、/page/switch 已随配置独立页移除；/config/full 与
# /config/save 恢复，配置功能收进 dashboard 右上角配置视图）
# + 8 条图床面板新增路由（/image_bed/test|switch|templates、
# /config/image_bed 及 create/update/delete/move）；/page/switch 互切路由已移除
assert len(_mock_ctx34.routes) == 32, f"注册路由数不符: {len(_mock_ctx34.routes)}"
_route_paths = [r[0] for r in _mock_ctx34.routes]
assert "/astrbot_plugin_minecraft_queqiao/servers" in _route_paths
assert "/astrbot_plugin_minecraft_queqiao/stats" in _route_paths
assert "/astrbot_plugin_minecraft_queqiao/server/<server_name>/status" in _route_paths
assert "/astrbot_plugin_minecraft_queqiao/server/<server_name>/players" in _route_paths
assert "/astrbot_plugin_minecraft_queqiao/server/<server_name>/command" in _route_paths
assert "/astrbot_plugin_minecraft_queqiao/server/<server_name>/broadcast" in _route_paths
assert "/astrbot_plugin_minecraft_queqiao/terminal_logs" in _route_paths
assert "/astrbot_plugin_minecraft_queqiao/terminal_logs/clear" in _route_paths
assert "/astrbot_plugin_minecraft_queqiao/image_bed/templates" in _route_paths, \
    "web_api 缺少 /image_bed/templates 模板默认值路由"

# 测试 get_servers 与 get_stats 响应格式
_res_servers = _asyncio34.run(_wac34.get_servers())
assert "servers" in _res_servers["data"]
assert len(_res_servers["data"]["servers"]) == 2
assert _res_servers["data"]["servers"][0]["server_name"] == "Server"
# 未连接鹊桥且未连直连 RCON 时，rcon_channels 应为空（前端据此显示「未连接 RCON」并折叠控制台）
assert _res_servers["data"]["servers"][0]["rcon_channels"] == []
assert _res_servers["data"]["servers"][0]["rcon_connected"] is False
assert _res_servers["data"]["servers"][0]["connected"] is False

# (e) rcon_channels 语义：鹊桥 RCON 需真实执行确认（仅 WS 连接不算），直连 RCON 连接 → 追加 direct
_mock_instance = _sm33.get("Server")
assert _mock_instance is not None

# ① 仅模拟 WS 连接成功、鹊桥 RCON 未确认：rcon_channels 不应含 queqiao
_mock_instance.client._connected = True
_mock_instance.queqiao_rcon_ok = None
_res_servers2 = _asyncio34.run(_wac34.get_servers())
_server_srv1 = next(
    s for s in _res_servers2["data"]["servers"] if s["server_name"] == "Server"
)
# fetch_player_list 的 list 探测失败后 queqiao_rcon_ok 变为 False，通道不应出现
assert "queqiao" not in _server_srv1["rcon_channels"]

# ② 鹊桥 send_rcon_command 真实成功 → queqiao_rcon_ok=True，rcon_channels 含 queqiao
# ① 的探测失败已把 queqiao_rcon_ok 置 False（本连接内不再重复探测），
# 重置为 None 模拟重连后，以 force=1（进入面板/手动刷新）触发重新探测
_mock_instance.queqiao_rcon_ok = None
async def _fake_queqiao_rcon(cmd: str) -> str:
    return "There are 1 of a max of 20 players online: Player_A"

_mock_instance.client.send_rcon_command = _fake_queqiao_rcon  # type: ignore[method-assign]
import astrbot_plugin_minecraft_queqiao.services.web_api as _wam34b
_wam34b.request.query = {"force": "1"}  # 模拟进入面板/手动刷新：触发 RCON 探测
_res_servers3 = _asyncio34.run(_wac34.get_servers())
_server_srv1 = next(
    s for s in _res_servers3["data"]["servers"] if s["server_name"] == "Server"
)
assert "queqiao" in _server_srv1["rcon_channels"]
assert _server_srv1["players"]["source"] == "rcon"
assert _server_srv1["players"]["names"] == ["Player_A"]
del _mock_instance.client.send_rcon_command  # 还原真实方法
_wam34b.request.query = {}  # 复位，避免影响后续 (c) 段 force 传递断言
_mock_instance.client._connected = False  # 复位
_mock_instance.queqiao_rcon_ok = None
_mock_instance.online_players.clear()  # 清空 (e) 期间被 list 探测填充的在线玩家缓存

# ③ /servers?force=1（仪表盘手动刷新）→ fetch_player_list 收到 force_rcon=True；
#    普通请求 / 非法值 → False（自动轮询不重复探测）
import astrbot_plugin_minecraft_queqiao.services.web_api as _wam34
_force_calls34 = []
_orig_fetch34 = _mock_instance.fetch_player_list
async def _spy_fetch34(force_rcon=False, status_model=None):
    _force_calls34.append(force_rcon)
    return _PLR34(names=[], source="count")
_mock_instance.fetch_player_list = _spy_fetch34  # type: ignore[method-assign]
_mock_instance.client._connected = True
_wam34.request.query = {"force": "1"}
_asyncio34.run(_wac34.get_servers())
_wam34.request.query = {"force": "yes"}
_asyncio34.run(_wac34.get_servers())
_wam34.request.query = {}
_asyncio34.run(_wac34.get_servers())
assert _force_calls34 == [True, False, False], _force_calls34
_mock_instance.fetch_player_list = _orig_fetch34  # type: ignore[method-assign]
_mock_instance.client._connected = False

# (f) MOTD description 文本组件解析：{"text": "..."} 应提取为纯文本而非花括号字典
_ss_motd = _SS34.from_dict({
    "server_list_ping": {
        "description": {
            "text": "A Minecraft Server",
            "extra": [{"text": " §aWelcome"}],
        },
        "players": {"online": 0, "max": 20},
        "version": {"name": "1.21"},
    },
    "server_type": "paper",
    "server_version": "1.21",
})
assert _ss_motd.description == "A Minecraft Server §aWelcome", _ss_motd.description
# 纯字符串 description 保持原样；list 形态组件也能拼接
_ss_motd2 = _SS34.from_dict({
    "server_list_ping": {
        "description": [{"text": "A"}, {"text": "B"}],
        "players": {"online": 0, "max": 20},
        "version": {"name": "1.21"},
    },
})
assert _ss_motd2.description == "AB", _ss_motd2.description
_ss_motd3 = _SS34.from_dict({
    "server_list_ping": {"description": "plain motd", "players": {"online": 0, "max": 20}},
})
assert _ss_motd3.description == "plain motd", _ss_motd3.description

# (f2) 鹊桥错误响应 JSON 被当作字符串塞进字段时，不得作为展示文本/图片源
_ss_err = _SS34.from_dict({
    "server_list_ping": {
        "description": '{"status":"error","message":"未授权"}',
        "favicon": '{"status":"error","message":"未授权"}',
        "players": {"online": 0, "max": 20},
    },
    "server_type": '{"status":"error","message":"未授权"}',
    "server_version": '{"status":"error","message":"未授权"}',
})
assert _ss_err.description == "", _ss_err.description
assert _ss_err.favicon == "", _ss_err.favicon
assert _ss_err.server_type == "", _ss_err.server_type
assert _ss_err.server_version == "", _ss_err.server_version
# 字符串形式的 JSON 文本组件也要能正确解析
_ss_str_component = _SS34.from_dict({
    "server_list_ping": {"description": '{"text":"A Minecraft Server"}'},
})
assert _ss_str_component.description == "A Minecraft Server", _ss_str_component.description
# favicon 仅接受 data:image 内联图标；需鉴权 URL / 其它一律置空
_ss_fav = _SS34.from_dict({
    "server_list_ping": {"favicon": "data:image/png;base64,AAAA"},
})
assert _ss_fav.favicon == "data:image/png;base64,AAAA", _ss_fav.favicon
_ss_fav2 = _SS34.from_dict({
    "server_list_ping": {"favicon": "http://127.0.0.1:2333/api/icon?server=x"},
})
assert _ss_fav2.favicon == "", _ss_fav2.favicon

_res_stats = _asyncio34.run(_wac34.get_stats())
assert _res_stats["data"]["total_servers"] == 4  # _sm33 有 4 个实例
assert _res_stats["data"]["relayed_to_ast_total"] == 2

# 测试 get_server_status 错误处理（不存在返回 404，未连接返回 503）
_res_404 = _asyncio34.run(_wac34.get_server_status("not_exist"))
assert _res_404["status_code"] == 404
_res_503 = _asyncio34.run(_wac34.get_server_status("Server"))
assert _res_503["status_code"] == 503

# (d) 在线玩家事件追踪与 event_cache 兜底
from astrbot_plugin_minecraft_queqiao.core.models import QueQiaoEvent as _QE34, QueQiaoPlayer as _QP34
_inst_tracker = _sm33.get("Server")
assert _inst_tracker is not None
# 触发玩家加入事件
_join_ev = _QE34(event_name="PlayerJoinEvent", post_type="notice", player=_QP34(nickname="PlayerA"))
_asyncio34.run(_inst_tracker.client.on_event(_join_ev))
assert "PlayerA" in _inst_tracker.online_players
# 触发玩家离开事件
_quit_ev = _QE34(event_name="PlayerQuitEvent", post_type="notice", player=_QP34(nickname="PlayerA"))
_asyncio34.run(_inst_tracker.client.on_event(_quit_ev))
assert "PlayerA" not in _inst_tracker.online_players

# 测试在无 RCON 且 SLP sample 为空时，通过事件缓存兜底玩家列表
_join_ev2 = _QE34(event_name="PlayerJoinEvent", post_type="notice", player=_QP34(nickname="PlayerB"))
_asyncio34.run(_inst_tracker.client.on_event(_join_ev2))
_plr_cached = _asyncio34.run(_inst_tracker.fetch_player_list())
assert _plr_cached.source == "event_cache"
assert _plr_cached.names == ["PlayerB"]
assert _plr_cached.online == 1

# (g) 仪表盘「单服务器标签页」数据：按服务器拆分的事件计数 + 连接时长
_mc34.record_event("chat", "Server", "<Steve> hi")
_mc34.record_relay_to_mc("Server", 2)
assert _mc34.get_server_event_count("Server") == 3
assert _mc34.get_server_event_count("never-configured") == 0
# echo / ai 等辅助事件不计入「累计互通事件」（与全局 total_events 同口径）
_mc34.record_echo_suppressed("Server", "loop")
_mc34.record_ai_chat("Server", "Steve", "hi", True)
assert _mc34.get_server_event_count("Server") == 3, _mc34.get_server_event_count("Server")
assert _mc34.get_stats()["events_by_server"]["Server"] == 3
assert _mc34.get_stats()["events_by_server"]["srv1"] == 5  # chat 1 + relay 1 + 群转发 3

_res_srv_tab = _asyncio34.run(_wac34.get_servers())
_srv_tab = next(s for s in _res_srv_tab["data"]["servers"] if s["server_name"] == "Server")
assert _srv_tab["events_total"] == 3
assert _srv_tab["connected_seconds"] == 0  # 未握手成功不计时

# 连接时长仅在握手回调后开始计时，断开后归零
_inst_dur = _sm33.get("Server")
_inst_dur.client._connected = True
assert _inst_dur.connected_seconds == 0
_asyncio34.run(_inst_dur.client.on_connect())
assert _inst_dur.connected_at is not None
assert _inst_dur.connected_seconds >= 0
_res_srv_tab2 = _asyncio34.run(_wac34.get_servers())
_srv_tab2 = next(s for s in _res_srv_tab2["data"]["servers"] if s["server_name"] == "Server")
assert _srv_tab2["connected"] is True
assert 0 <= _srv_tab2["connected_seconds"] <= 5
_asyncio34.run(_inst_dur.client.on_disconnect("test"))
assert _inst_dur.connected_at is None
assert _inst_dur.connected_seconds == 0
_inst_dur.client._connected = False  # 复位

# (h) 持久化终端日志：按天分片、落盘、跨实例恢复、环形上限、清屏删除、损坏容错、保留期清理、旧版迁移
import shutil as _shutil34
from datetime import date as _date34, timedelta as _td34
_tls_dir = _Path34("/tmp/queqiao_test_terminal")
if _tls_dir.exists():
    _shutil34.rmtree(_tls_dir)
_tls_dir.mkdir(parents=True, exist_ok=True)
_tls34.load()  # 重置到干净状态
_tls = _TLS34(_tls_dir)
_tls.load()
_tls.append("Server", "chat", "<Steve> hello")
_tls.append("Server", "chat", "<Alex> hi")
_tls.append("Server1", "broadcast", "欢迎")
assert len(_tls.get("Server")) == 2
assert _tls.get("Server")[0]["message"] == "<Steve> hello"
assert _tls.get("Server1")[0]["type"] == "broadcast"
assert _tls.get("never") == []
# 按天分片：当天数据落在 terminal_logs/YYYY-MM-DD.json，而非单一大文件
_today_key = _date34.today().strftime("%Y-%m-%d")
assert (_tls_dir / "terminal_logs" / f"{_today_key}.json").exists(), "日志应写入当天分片文件"
assert not (_tls_dir / "terminal_logs.json").exists(), "不再使用旧版单文件"
assert len(list((_tls_dir / "terminal_logs").glob("*.json"))) == 1, "只生成一个当天分片"

# 环形上限：同一天超出丢弃最旧
for _i in range(310):
    _tls.append("Server", "system", f"line-{_i}")
assert len(_tls.get("Server")) == 300, len(_tls.get("Server"))
assert _tls.get("Server")[0]["message"] == "line-10"  # line-0..9 被丢弃
assert _tls.get("Server")[-1]["message"] == "line-309"

# 跨天合并：昨天分片 + 今天分片，按日期旧 → 新
_yesterday_key = (_date34.today() - _td34(days=1)).strftime("%Y-%m-%d")
(_tls_dir / "terminal_logs" / f"{_yesterday_key}.json").write_text(
    json.dumps(
        {"Server": [{"time": "xx", "type": "join", "message": "昨天加入"}]}
    ),
    encoding="utf-8",
)
_tls_b = _TLS34(_tls_dir)
_tls_b.load()
_logs_b = _tls_b.get("Server")
assert _logs_b[0]["message"] == "昨天加入", "昨天分片在前"
assert _logs_b[-1]["message"] == "line-309", "今天分片在后"

# days 过滤：默认不传=全部分片；days=1 只含当天分片（昨天被排除）
assert _tls_b.get("Server")[0]["message"] == "昨天加入", "不传 days 返回全部分片"
assert _logs_b == _tls_b.get("Server", days=None), "days=None 等价全部分片"
_logs_b_1d = _tls_b.get("Server", days=1)
assert _logs_b_1d[0]["message"] == "line-10", "days=1 只含当天分片，昨天被排除"
assert len(_logs_b_1d) == 300, len(_logs_b_1d)
assert _tls_b.get("Server", days=0) == _logs_b, "days=0 等价全部分片"

# 损坏分片容错：坏文件被忽略、不抛异常，其它分片不受影响
(_tls_dir / "terminal_logs" / f"{_yesterday_key}.json").write_text(
    "{broken json", encoding="utf-8"
)
_tls_c = _TLS34(_tls_dir)
_tls_c.load()
assert _tls_c.get("Server")[0]["message"] == "line-10", "坏昨天分片被忽略，今天分片仍在"
# 移除损坏文件，避免影响后续步骤
(_tls_dir / "terminal_logs" / f"{_yesterday_key}.json").unlink(missing_ok=True)

# 保留期清理：超过 TERMINAL_KEEP_DAYS 的旧分片在 load 时被删除
_old_key = (_date34.today() - _td34(days=31)).strftime("%Y-%m-%d")
(_tls_dir / "terminal_logs" / f"{_old_key}.json").write_text(
    json.dumps({"Server": [{"time": "xx", "type": "chat", "message": "过期"}]}),
    encoding="utf-8",
)
_tls_e = _TLS34(_tls_dir)
_tls_e.load()
assert not (_tls_dir / "terminal_logs" / f"{_old_key}.json").exists(), "超期分片被清理"

# 旧版单文件迁移：并入当天分片，原文件备份为 .bak
(_tls_dir / "terminal_logs.json").write_text(
    json.dumps({"Server": [{"time": "xx", "type": "chat", "message": "旧版数据"}]}),
    encoding="utf-8",
)
_tls_f = _TLS34(_tls_dir)
_tls_f.load()
assert (_tls_dir / "terminal_logs.json.bak").exists(), "旧版文件已备份为 .bak"
assert (_tls_dir / "terminal_logs" / f"{_today_key}.json").exists(), "旧数据并入当天分片"
assert any(e["message"] == "旧版数据" for e in _tls_f.get("Server")), "旧数据可查询"
assert len(_tls_f.get("Server1")) == 1, "迁移不得覆盖当天已有内容"

# 清屏：跨全部分片删除对应服务器；清空的分片文件被删除；不影响其它服务器
(_tls_dir / "terminal_logs" / f"{_yesterday_key}.json").write_text(
    json.dumps({"Server": [{"time": "xx", "type": "chat", "message": "昨天只属Server"}]}),
    encoding="utf-8",
)
_tls_g = _TLS34(_tls_dir)
_tls_g.load()
_tls_g.clear("Server")
assert _tls_g.get("Server") == []
assert len(_tls_g.get("Server1")) == 1
assert not (_tls_dir / "terminal_logs" / f"{_yesterday_key}.json").exists(), "清空后的分片文件被删除"
assert (_tls_dir / "terminal_logs" / f"{_today_key}.json").exists(), "仍有内容的当天分片保留"

# Web API：GET 拉取与 POST 清屏
import astrbot_plugin_minecraft_queqiao.services.web_api as _wa_module34
# 缺少 server 参数 → 400
_wa_module34.request.query = {}
_res_tl_bad = _asyncio34.run(_wac34.get_terminal_logs())
assert _res_tl_bad["status_code"] == 400
# 带 server 参数 → 返回该服日志（跨分片）
_wa_module34.request.query = {"server": "Server"}
_tls34.append("Server", "chat", "API 测试")
_res_tl_ok = _asyncio34.run(_wac34.get_terminal_logs())
assert _res_tl_ok["data"]["server"] == "Server"
assert _res_tl_ok["data"]["logs"][-1]["message"] == "API 测试"
# POST 清屏 → 后端记录被删除
_orig_json34 = _wa_module34.request.json
async def _fake_json34(default=None):
    return {"server": "Server"}
_wa_module34.request.json = _fake_json34
_res_clear34 = _asyncio34.run(_wac34.clear_terminal_logs())
_wa_module34.request.json = _orig_json34
assert _res_clear34["data"]["success"] is True
assert _tls34.get("Server") == []
# 清屏缺 server → 400
async def _fake_json_bad34(default=None):
    return {}
_wa_module34.request.json = _fake_json_bad34
_res_clear_bad34 = _asyncio34.run(_wac34.clear_terminal_logs())
_wa_module34.request.json = _orig_json34
assert _res_clear_bad34["status_code"] == 400

print("OK  ServerStatus/PlayerListResult to_dict / Metrics 收集发布 / WebApiController 路由注册与逻辑 / 在线玩家事件追踪 / 单服务器标签页指标 / 按天分片持久化终端日志")


print("\n=== 35. 性能监控：TPS 解析 / 配置 / 时序存储 / 采集器 / Web API ===")
import asyncio as _asyncio35
import shutil as _shutil35
import time as _time35
from datetime import date as _date35, timedelta as _td35, datetime as _dt35
from astrbot_plugin_minecraft_queqiao.core.models_config import ServerConfig as _SC35
from astrbot_plugin_minecraft_queqiao.services.monitor import (
    MonitorCollector as _MC35,
    MonitorSample as _MS35,
    MonitorSettings as _MSettings35,
    MonitorStore as _MStore35,
    parse_tps as _parse_tps35,
    safe_server_name as _safe_name35,
)
from astrbot_plugin_minecraft_queqiao.services.slp_ping import (
    brand_from_slp as _brand35,
    mc_ping as _mc_ping35,
)

# (a) TPS 输出解析：Paper/Spigot、spark 装饰前缀、带 TPS 字样的裸三数、失败与空
assert _parse_tps35("TPS from last 1m, 5m, 15m: 20.0, 20.0, 20.0") == (20.0, 20.0, 20.0)
assert _parse_tps35("TPS from last 1m, 5m, 15m: 12.5, 15.2, 17.8") == (12.5, 15.2, 17.8)
assert _parse_tps35("⏱  TPS from last 1m, 5m, 15m: 20.0, 18.2, 19.5") == (20.0, 18.2, 19.5)
assert _parse_tps35("§aTPS from last 1m, 5m, 15m: 19.5, 20.0, 20.0") == (19.5, 20.0, 20.0)
# 无标准前缀但有 TPS 字样的裸三数（防御兼容）
assert _parse_tps35("TPS: 20.0, 19.0, 18.0") == (20.0, 19.0, 18.0)
# 原版端 Unknown command / 空输出 / None → 不可解析
assert _parse_tps35('Unknown command. Type "/help" for help.') is None
assert _parse_tps35("") is None
assert _parse_tps35(None) is None
# 裸三数但无 TPS 语境 → 不误判（如 RCON 返回的纯数字行）
assert _parse_tps35("20.0, 20.0, 20.0") is None
# spark 的 `*`（采样未满标记）与更长窗口列表
assert _parse_tps35("TPS from last 1m, 5m, 15m: 20.0*, 19.9*, 19.8") == (20.0, 19.9, 19.8)
assert _parse_tps35(
    "TPS from last 1m, 5m, 15m, 1h, 6h, 24h: 20.0, 20.0, 20.0, 20.0, 20.0, 20.0"
) == (20.0, 20.0, 20.0)
# Forge/NeoForge：每维度一行 + Overall 汇总，只有单值 Mean TPS（无三档）
_FORGE_OUT35 = (
    "[22:22:27] [Server thread/INFO] [minecraft/MinecraftServer]: "
    "Dim minecraft:overworld (minecraft:overworld): Mean tick time: 2.793 ms. Mean TPS: 20.000\n"
    "Dim deeperdarker:otherside (deeperdarker:otherside): Mean tick time: 0.140 ms. Mean TPS: 19.500\n"
    "Overall: Mean tick time: 4.424 ms. Mean TPS: 18.750"
)
assert _parse_tps35(_FORGE_OUT35) == (18.75, None, None), "必须优先取 Overall 汇总行"
assert _parse_tps35(_FORGE_OUT35)[0] != 20.0, "维度行数值不应盖过 Overall"
assert _parse_tps35(
    "Dim x (y): Mean tick time: 2.7 ms. Mean TPS: 19.5") == (19.5, None, None)
assert _parse_tps35("§aOverall: Mean tick time: 4.4 ms. Mean TPS: 20.0") == (20.0, None, None)
# 非英文服务端（NeoForge 自带 zh_cn）输出本地化文本时同样可解析
assert _parse_tps35("概述：平均游戏刻耗时：4.424 毫秒。平均 TPS：20.000") == (20.0, None, None)
assert _parse_tps35(
    "维度 minecraft:overworld（minecraft:overworld）：平均游戏刻耗时：2.793 毫秒。平均 TPS：19.500"
) == (19.5, None, None)

# (b) ServerConfig 监控配置：默认值 / 显式配置 / 非法值兜底
_sc35_default = _SC35.from_dict({})
assert _sc35_default.monitor_enabled is True, "监控默认开启（开箱即用）"
assert _sc35_default.monitor_interval == 60
assert _sc35_default.monitor_retention_days == 7
assert _sc35_default.monitor_tps_command == "auto"
_sc35_cfg = _SC35.from_dict({"monitor": {
    "enabled": True, "interval": 30, "retention_days": 3, "tps_command": "spark tps"}})
assert _sc35_cfg.monitor_enabled is True
assert _sc35_cfg.monitor_interval == 30
assert _sc35_cfg.monitor_retention_days == 3
assert _sc35_cfg.monitor_tps_command == "spark tps"
# 显式关闭/手动调参仍生效（手写配置 JSON 的 monitor 分组）
assert _SC35.from_dict({"monitor": {"enabled": False}}).monitor_enabled is False
# 间隔过小 / 保留为 0 / 空指令名都会失真或加重服务器负担，必须兜底
_sc35_bad = _SC35.from_dict({"monitor": {"interval": 5, "retention_days": 0,
                                         "tps_command": "   "}})
assert _sc35_bad.monitor_interval >= 10, "采集间隔下限 10 秒"
assert _sc35_bad.monitor_retention_days >= 1, "保留天数至少 1 天"
assert _sc35_bad.monitor_tps_command == "auto", "空 TPS 指令回落自动选择"
assert _SC35.from_dict({"monitor": {"interval": "abc"}}).monitor_interval == 60
# MonitorSettings：ping 探测目标解析（地址可带端口 / 端口下限钳制）
_mset_ping35 = _MSettings35.from_dict(
    {"ping_host": "mc.example.com:25566", "ping_port": 1})
assert _mset_ping35.ping_host == "mc.example.com:25566"
assert _mset_ping35.ping_port == 1
assert _MSettings35.from_dict({"ping_port": "abc"}).ping_port == 25565
assert _MSettings35.from_dict({}).ping_host == "" and \
    _MSettings35.from_dict({}).ping_port == 25565
# default_tab：只接受 tps / latency，非法回落 tps
assert _MSettings35.from_dict({"default_tab": "latency"}).default_tab == "latency"
assert _MSettings35.from_dict({"default_tab": "bogus"}).default_tab == "tps"
assert _MSettings35.from_dict({}).default_tab == "tps"
# realtime_interval（实时采集频率）：1~60 钳制
assert _MSettings35.from_dict({"realtime_interval": 3}).realtime_interval == 3
assert _MSettings35.from_dict({"realtime_interval": 0}).realtime_interval == 1
assert _MSettings35.from_dict({"realtime_interval": 999}).realtime_interval == 60
assert _MSettings35.from_dict({}).realtime_interval == 5
# auto_refresh_interval（自动刷新间隔）：10~3600 钳制
assert _MSettings35.from_dict({"auto_refresh_interval": 30}).auto_refresh_interval == 30
assert _MSettings35.from_dict({"auto_refresh_interval": 1}).auto_refresh_interval == 10
assert _MSettings35.from_dict({"auto_refresh_interval": 99999}).auto_refresh_interval == 3600
assert _MSettings35.from_dict({}).auto_refresh_interval == 10
# auto 指令解析：按 get_status 识别到的服务端类型自动选指令
from astrbot_plugin_minecraft_queqiao.services.monitor import (  # noqa: E402
    resolve_tps_command as _resolve_tps35,
)
assert _resolve_tps35("forge 1.20.1", "auto") == "forge tps"
assert _resolve_tps35("Paper 1.20.4", "") == "tps"
assert _resolve_tps35("Fabric 0.14.21", "auto") == "spark tps", "Fabric 无内置 tps，用 spark"
assert _resolve_tps35("spigot 1.16.5", "auto") == "tps"
assert _resolve_tps35(None, "auto") == "tps", "未知/无缓存一律默认尝试 tps"
assert _resolve_tps35("forge 1.20.1", "spark tps") == "spark tps", "显式指令优先于自动"
# auto 候选：品牌指令在前，通用兜底去重追加（识别错品牌也能采到 TPS）
from astrbot_plugin_minecraft_queqiao.services.monitor import (  # noqa: E402
    brand_from_tps_command as _brand_cmd35,
    tps_command_candidates as _tps_cands35,
)
assert _tps_cands35("NeoForge 21.1.0", "auto")[:2] == ["neoforge tps", "forge tps"], \
    "NeoForge 先试 neoforge tps（1.20.1 仍是旧的 forge 命令根，需回退）"
assert _tps_cands35("forge 1.20.1", "auto") == ["forge tps", "tps", "neoforge tps", "spark tps"]
assert _tps_cands35("fabric 1.20.1", "auto")[0] == "spark tps"
assert _tps_cands35(None, "auto") == ["tps", "forge tps", "neoforge tps", "spark tps"]
assert _tps_cands35("purpur 1.20.4", "auto")[0] == "tps"
# 显式填写具体指令时不做自动回退，保证行为可预期
assert _tps_cands35("forge 1.20.1", "tps") == ["tps"]
# 从实测成功的指令反推品牌：仅 forge/neoforge 可唯一确定
assert _brand_cmd35("forge tps") == "forge"
assert _brand_cmd35("  NeoForge   TPS ") == "neoforge"
assert _brand_cmd35("spark tps") is None and _brand_cmd35("tps") is None

# (b2) SLP 直连 ping 端到端：本地起一个伪造 MC 状态服务端，真实走协议
def _mc_varint_enc35(value):
    out = bytearray()
    while True:
        if value & ~0x7F == 0:
            out.append(value)
            return bytes(out)
        out.append((value & 0x7F) | 0x80)
        value >>= 7


async def _fake_mc_server35(reader, writer):
    try:
        # 读握手包（长度前缀 VarInt + 内容）
        length = 0
        shift = 0
        while True:
            b = (await reader.readexactly(1))[0]
            length |= (b & 0x7F) << shift
            shift += 7
            if b & 0x80 == 0:
                break
        await reader.readexactly(length)
        await reader.readexactly(2)  # 状态请求（len=1, id=0）
        body = json.dumps({
            "version": {"name": "forge 1.20.1", "protocol": 765},
            "players": {"max": 20, "online": 3, "sample": [
                {"name": "Steve", "id": "uuid-1"},
                {"name": "§cAlex", "id": "uuid-2"},  # 带格式码的名字应被剥离
                {"name": {"text": "Notch"}, "id": "uuid-3"},  # 组件形态名字
            ]},
            "description": {"text": "A Forge Server"},
        }).encode("utf-8")
        payload = b"\x00" + _mc_varint_enc35(len(body)) + body
        writer.write(_mc_varint_enc35(len(payload)) + payload)
        await writer.drain()
    except Exception:
        pass
    finally:
        writer.close()


async def _fake_http_server35(reader, writer):
    """非 MC 服务（如鹊桥 Web 端口）：对任意请求回一个 HTTP 响应。"""
    try:
        await reader.read(4096)
        writer.write(b"HTTP/1.1 400 Bad Request\r\nConnection: close\r\n\r\n")
        await writer.drain()
    except Exception:
        pass
    finally:
        writer.close()


async def _slp_e2e35():
    server = await _asyncio35.start_server(_fake_mc_server35, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    ping = await _mc_ping35("127.0.0.1", port, timeout=3.0)
    server.close()
    await server.wait_closed()
    assert ping is not None and ping.rtt_ms is not None, "直连 SLP ping 应返回 RTT"
    assert ping.online == 3 and ping.max_players == 20
    assert ping.version_name == "forge 1.20.1"
    assert ping.player_names == ["Steve", "Alex", "Notch"], \
        "SLP sample 名字应解析且剥离 § 格式码、兼容文本组件"
    assert _brand35(ping.version_name, ping.description) == "forge"
    # 词边界匹配：NeoForge 不能被 forge 吞掉、MOTD 广告里的子串不算品牌名
    from astrbot_plugin_minecraft_queqiao.services.slp_ping import (  # noqa: E402
        brand_from_text as _brand_text35,
    )
    assert _brand_text35("NeoForge 21.1.0") == "neoforge"
    assert _brand_text35("Forge 1.20.1") == "forge"
    assert _brand_text35("newspaper") is None and _brand_text35("") is None
    assert _brand35("", "Welcome to my Paper server") == "paper", "版本名缺失才看 MOTD"
    # 非 MC 端口（无监听）：返回 None 而非抛异常
    assert await _mc_ping35("127.0.0.1", 1, timeout=1.0) is None
    # 伪 HTTP 服务（如鹊桥 Web 端口）：响应即使能读也必须判失败，
    # 防止把非游戏端口误测成假低延迟
    http_server = await _asyncio35.start_server(_fake_http_server35, "127.0.0.1", 0)
    http_port = http_server.sockets[0].getsockname()[1]
    try:
        assert await _mc_ping35("127.0.0.1", http_port, timeout=2.0) is None, \
            "HTTP 响应不应被当作 MC 状态响应"
    finally:
        http_server.close()
        await http_server.wait_closed()
    # 空主机：直接 None
    assert await _mc_ping35("", 25565, timeout=1.0) is None
_asyncio35.run(_slp_e2e35())
# schema 守卫：监控设置不占用 conf schema（只在仪表盘内维护），
# reconnect 仍须位于模板项最底部（35 组旧契约）
_sh35 = json.loads(pathlib.Path(__file__).with_name("_conf_schema.json")
                   .read_text(encoding="utf-8"))
_items35 = _sh35["mc_servers"]["templates"]["server"]["items"]
_keys35 = list(_items35.keys())
assert "monitor" not in _items35, "监控设置不应出现在 conf schema 中"
assert _keys35.index("reconnect") == len(_keys35) - 1, "reconnect 分组必须位于模板项最底部"
# 代码默认值与常量一致
from astrbot_plugin_minecraft_queqiao.core.constants import (  # noqa: E402
    DEFAULT_MONITOR_INTERVAL as _DMI35,
    DEFAULT_MONITOR_RETENTION_DAYS as _DMRD35,
    DEFAULT_MONITOR_TPS_COMMAND as _DMTC35,
)
assert _sc35_default.monitor_interval == _DMI35
assert _sc35_default.monitor_retention_days == _DMRD35
assert _sc35_default.monitor_tps_command == _DMTC35

# (c) MonitorStore：落盘 / 最新值 / 桶聚合 / 摘要 / P95 / 坏行 / 跨天 / 清理
_mdir35 = pathlib.Path("/tmp/queqiao_test_monitor")
if _mdir35.exists():
    _shutil35.rmtree(_mdir35)
_mdir35.mkdir(parents=True, exist_ok=True)
_mst35 = _MStore35(_mdir35)
_mst35.load()
# 基准时间取整分钟时刻：三个样本落在同一 60s 桶内，避免横跨桶边界断言 flaky
_now35 = float(_dt35.fromtimestamp(_time35.time()).replace(second=0, microsecond=0).timestamp())
_mst35.append("Srv", _MS35(ts=_now35, online=2, tps1=20.0, tps5=20.0, tps15=19.5, latency_ms=8.2))
_mst35.append("Srv", _MS35(ts=_now35 + 1, online=3, tps1=19.0, tps5=19.5, tps15=19.5, latency_ms=15.4))
_mst35.append("Srv", _MS35(ts=_now35 + 2, online=3, tps1=18.0, tps5=19.0, tps15=19.5, latency_ms=22.6))
assert _mst35.latest("Srv").tps1 == 18.0 and _mst35.latest("Srv").latency_ms == 22.6
assert _mst35.sample_count("Srv") == 3
assert _mst35.latest("Never") is None and _mst35.sample_count("Never") == 0
# 落盘：当天 JSONL 三行（JSONL 逐行追加）
_day35 = _date35.today().strftime("%Y-%m-%d")
_srv_dir35 = _mdir35 / "monitor" / "Srv"
assert (_srv_dir35 / f"{_day35}.jsonl").exists(), "采样应写入当天分片"
assert len(list((_srv_dir35 / f"{_day35}.jsonl").read_text(encoding="utf-8").splitlines())) == 3
# 桶聚合：60s 桶内 3 样本 → avg 19 / min 18 / max 20 / count 3
_series35 = _mst35.series("Srv", since_ts=_now35 - 3600, bucket_seconds=60)
_tps_pts35 = _series35["tps"]["points"]
assert len(_tps_pts35) == 1, _tps_pts35
assert _tps_pts35[0]["avg"] == 19.0 and _tps_pts35[0]["min"] == 18.0 \
    and _tps_pts35[0]["max"] == 20.0 and _tps_pts35[0]["count"] == 3, _tps_pts35
_tps_sum35 = _series35["tps"]["summary"]
assert _tps_sum35["avg"] == 19.0 and _tps_sum35["min"] == 18.0 and _tps_sum35["max"] == 20.0
assert _series35["latency"]["summary"] == \
    {"count": 3, "avg": 15.4, "min": 8.2, "max": 22.6, "p95": 22.6}, _series35["latency"]["summary"]
# P95：21 个样本 [0..20] 的 95% 分位应为 19
for _vi35 in range(21):
    _mst35.append("SrvP95", _MS35(ts=_now35, tps1=float(_vi35)))
_p95_sum35 = _mst35.series("SrvP95", since_ts=_now35 - 3600, bucket_seconds=60)["tps"]["summary"]
assert _p95_sum35["p95"] == 19.0, _p95_sum35
# 无样本时间窗 → 空点序列与零计数摘要
assert _mst35.series("Srv", since_ts=_now35 + 99999, bucket_seconds=60)["tps"]["points"] == []
assert _mst35.series("Srv", since_ts=_now35 + 99999, bucket_seconds=60)["tps"]["summary"]["count"] == 0
# 服务器名安全转义（防路径注入）
assert _safe_name35("Srv/A:B") == "Srv_A_B" and _safe_name35("..") == "server"
# 坏行容错：非法 JSON 行被跳过，正常行不受影响（在已有分片末尾追加坏行）
with open(_srv_dir35 / f"{_day35}.jsonl", "a", encoding="utf-8") as _fh35:
    _fh35.write("not a json line\n")
_bad35 = _MStore35(_mdir35)
_bad35.load()
assert _bad35.series("Srv", since_ts=_now35 - 3600, bucket_seconds=60)["tps"]["summary"]["count"] == 3, \
    "坏行被跳过，正常行不受影响"
# 跨天分片：昨天 + 今天合并；昨天样本参与最小值计算
(_srv_dir35 / f"{_day35}.jsonl").write_text(
    "\n".join(json.dumps({"ts": _now35 - 2, "tps1": 20.0}) for _ in range(3)) + "\n",
    encoding="utf-8")
_yesterday35 = (_date35.today() - _td35(days=1)).strftime("%Y-%m-%d")
(_srv_dir35 / f"{_yesterday35}.jsonl").write_text(
    json.dumps({"ts": _now35 - 90000, "tps1": 17.0}) + "\n", encoding="utf-8")
_cross35 = _MStore35(_mdir35)
_cross35.load()
_cross_pts35 = _cross35.series("Srv", since_ts=_now35 - 200000, bucket_seconds=3600)["tps"]["points"]
assert len(_cross_pts35) >= 2, _cross_pts35  # 昨天/今天各至少一个桶
assert _cross35.series("Srv", since_ts=_now35 - 200000,
                       bucket_seconds=3600)["tps"]["summary"]["min"] == 17.0
# 保留期清理：31 天前分片在 prune 时删除
_old35 = (_date35.today() - _td35(days=31)).strftime("%Y-%m-%d")
(_srv_dir35 / f"{_old35}.jsonl").write_text(
    json.dumps({"ts": _now35 - 99999999, "tps1": 1.0}) + "\n", encoding="utf-8")
_prune35 = _MStore35(_mdir35)
_prune35.load()
_prune35.prune("Srv", 7)
assert not (_srv_dir35 / f"{_old35}.jsonl").exists(), "超保留期的分片被清理"

# (d) MonitorCollector：一轮采样（TPS 与延迟并行）、未连接跳过、错误状态
class _FakeInst35:
    def __init__(self, connected=True, rcon_out=None, outputs=None, status_model=None):
        self._connected = connected
        self._rcon_out = rcon_out
        self._outputs = outputs or {}
        self._status_model = status_model
        self.commands = []
    @property
    def connected(self):
        return self._connected
    async def get_status_model(self):
        return self._status_model
    async def execute_command_with_channel(self, command):
        self.commands.append(command)
        if command in self._outputs:
            return self._outputs[command], "queqiao"
        return self._rcon_out, "queqiao"


class _FakePing35:
    """模拟 SLP ping 结果（版本名含服务端品牌，供 TPS 指令 auto 选择）。"""

    def __init__(self, version_name="Paper 1.20.4", online=3, description="A Minecraft Server"):
        self.rtt_ms = 1.2
        self.version_name = version_name
        self.online = online
        self.max_players = 20
        self.description = description


class _SM35:
    def __init__(self):
        self.insts = {}
    def add(self, name, inst):
        self.insts[name] = inst
    def get(self, name):
        return self.insts.get(name)


_sm35 = _SM35()
_col35 = _MC35(_mdir35, _sm35)
_col35._ping = None  # 每台服务器按需替换的 fake ping

async def _fake_ping_ok35(host, port, timeout=5.0):
    return _FakePing35()

async def _fake_ping_forge35(host, port, timeout=5.0):
    return _FakePing35(version_name="forge 1.20.1", online=0)

async def _fake_ping_none35(host, port, timeout=5.0):
    return None

async def _fake_ping_boom35(host, port, timeout=5.0):
    raise ConnectionError("simulated failure")

_sm35.add("Srv", _FakeInst35(
    connected=True, rcon_out="TPS from last 1m, 5m, 15m: 20.0, 20.0, 20.0"))
_sm35.add("SrvBad", _FakeInst35(
    connected=True, rcon_out="Unknown command."))
_sm35.add("SrvOld", _FakeInst35(
    connected=True, rcon_out="TPS from last 1m, 5m, 15m: 19.0, 19.5, 20.0"))
_sm35.add("SrvSlow", _FakeInst35(
    connected=True, rcon_out="TPS from last 1m, 5m, 15m: 20.0, 20.0, 20.0"))
_sm35.add("SrvDown", _FakeInst35(connected=False, rcon_out="x"))
_cfg35_on = _SC35.from_dict({"server": {"server_name": "Srv"}})  # 监控默认开启
# auto 候选回退：品牌未知 → 先试 tps（Unknown command），再试 forge tps 成功
# → 之后品牌从实测指令反推为 forge，后续轮次复用缓存。该服以 enabled=False
# 启动（后台任务空转），采样轮次完全由测试手动控制，避免后台任务抢先采样。
_FORGE_LINE35 = "Overall: Mean tick time: 4.424 ms. Mean TPS: 20.000"
_sm35.add("SrvForge", _FakeInst35(
    connected=True, rcon_out=_FORGE_LINE35,
    outputs={"tps": 'Unknown command. Type "/help" for help.'}))
# get_status 自报 neoforge：不依赖延迟探测域名，首轮即选对指令
from astrbot_plugin_minecraft_queqiao.core.models import (  # noqa: E402
    ServerStatus as _SStat35,
)
_sm35.add("SrvStatus", _FakeInst35(
    connected=True, rcon_out=_FORGE_LINE35,
    status_model=_SStat35.from_dict(
        {"server_type": "neoforge", "server_version": "21.1.0"})))
# 通道失败（output=None）：只试首个候选，不换指令重发
_sm35.add("SrvNull", _FakeInst35(connected=True, rcon_out=None))
# 原版端：没有任何 TPS 指令，全部候选失败后进入冷却
_sm35.add("SrvVanilla", _FakeInst35(
    connected=True,
    outputs={c: 'Unknown command. Type "/help" for help.'
             for c in ("tps", "forge tps", "neoforge tps", "spark tps")}))
_cfg35_forge = _SC35.from_dict({"monitor": {"enabled": False}})
# 全部放入同一事件循环：start/采样/动态设置/持久化恢复/stop 共享生命周期
async def _d35():
    # start：初始化设置（默认开启）并为每台服务器启动常驻任务
    _col35.start({"Srv": _cfg35_on, "SrvBad": _cfg35_forge, "SrvOld": _cfg35_forge,
                  "SrvSlow": _cfg35_forge, "SrvDown": _cfg35_forge,
                  "SrvForge": _cfg35_forge, "SrvStatus": _cfg35_forge,
                  "SrvNull": _cfg35_forge, "SrvVanilla": _cfg35_forge})
    # 延迟探测地址必须显式配置（留空不探测，避免测出内网假低延迟）；
    # 模拟用户填了公网域名（品牌识别/延迟都依赖 SLP ping）
    _col35.apply_settings("Srv", {"ping_host": "mc.example.com"})
    _col35.apply_settings("SrvForge", {"ping_host": "forge.example.com"})
    # 手动触发一轮采样（settings 取自采集器内当前生效值）
    async def _smp(name):
        await _col35._sample_once(name, _col35._settings[name])
    # Srv：SLP ping 成功（Paper）→ TPS 20.0 + 延迟 1.2ms + 在线人数来自直连
    _col35._ping = _fake_ping_ok35
    await _smp("Srv")
    _lat35 = _col35.store.latest("Srv")
    assert _lat35 is not None and _lat35.tps1 == 20.0 and _lat35.online == 3
    assert _lat35.latency_ms is not None, "直连 SLP ping 成功应有延迟（桩返回极快，0 也有效）"
    _st35 = _col35.status("Srv")
    assert _st35["enabled"] is True and _st35["sample_count"] >= 1
    assert _st35["latest"]["tps1"] == 20.0
    assert _st35["server_type"] == "paper", "SLP 版本名应解析出服务端品牌"
    assert _st35["tps_command_resolved"] == "tps"
    # 延迟探测目标：显式填写的域名 + ping_port（默认 25565）；
    # ws_url 的端口是鹊桥 WS 端口，不得混作 MC 探测端口
    assert _st35["ping_target"] == "mc.example.com:25565"
    assert _st35["default_tab"] == "tps", "默认展示项默认 TPS"
    # 显式配置延迟探测域名：覆盖 ws_url 主机，且地址内嵌端口优先于 ping_port
    _col35.apply_settings("Srv", {"ping_host": "mc.example.com:25566"})
    assert _col35.status("Srv")["ping_target"] == "mc.example.com:25566", "域名配置优先"
    _col35.apply_settings("Srv", {"ping_host": "mc.example.com", "ping_port": 19132})
    assert _col35.status("Srv")["ping_target"] == "mc.example.com:19132"
    # 留空 = 不探测（避免回落内网地址把内网互通速度当成玩家延迟）
    _col35.apply_settings("Srv", {"ping_host": "", "ping_port": 19132})
    assert _col35.status("Srv")["ping_target"] is None, "域名留空不应回落 ws_url 主机"
    assert _col35.status("Srv")["ping_host"] == ""

    # 直接粘贴带协议/路径的完整地址（如 ws_url）：主机与端口自动提取
    _col35.apply_settings("Srv", {"ping_host": "http://8.218.17.111:54040/", "ping_port": 25565})
    assert _col35.status("Srv")["ping_target"] == "8.218.17.111:54040", "URL 内显式端口优先"
    _col35.apply_settings("Srv", {"ping_host": "ws://mc.example.com:8080/minecraft/ws", "ping_port": 25565})
    assert _col35.status("Srv")["ping_target"] == "mc.example.com:8080"
    _col35.apply_settings("Srv", {"ping_host": "[2001:db8::1]:25566", "ping_port": 25565})
    assert _col35.status("Srv")["ping_target"] == "2001:db8::1:25566", "IPv6 括号形式"
    _col35.apply_settings("Srv", {"ping_host": "", "ping_port": 25565})
    # TPS 输出无法解析：tps=None + 记录错误，但延迟不受影响
    await _smp("SrvBad")
    assert _col35.store.latest("SrvBad").tps1 is None
    assert "无法解析" in _col35.status("SrvBad")["last_error"]
    # 直连 SLP ping 失败（连接拒绝/非 MC 端口）：latency=None + 错误，TPS 正常
    _col35._ping = _fake_ping_none35
    await _smp("SrvOld")
    _lat35_old = _col35.store.latest("SrvOld")
    assert _lat35_old.tps1 == 19.0 and _lat35_old.latency_ms is None
    assert "延迟未采到" in _col35.status("SrvOld")["last_error"]
    # 直连 ping 异常（模拟超时/网络故障）：同样只记错误，不影响 TPS
    _col35._ping = _fake_ping_boom35
    await _smp("SrvSlow")
    assert _col35.store.latest("SrvSlow") is not None
    assert _col35.store.latest("SrvSlow").latency_ms is None
    assert "延迟未采到" in _col35.status("SrvSlow")["last_error"]
    # 服务器未连接：跳过本轮（不产生样本），记录错误
    assert _col35.store.latest("SrvDown") is None
    await _smp("SrvDown")
    assert _col35.store.latest("SrvDown") is None, "未连接不应产生样本"
    assert "未连接" in _col35.status("SrvDown")["last_error"]
    # auto 候选回退：品牌未知 → tps 失败后 forge tps 成功，品牌从实测指令反推
    # 为 forge；后续轮次复用缓存指令；显式指令优先于自动选择
    _col35._ping = _fake_ping_forge35
    await _smp("SrvForge")
    assert _sm35.get("SrvForge").commands == ["tps", "forge tps"], \
        "品牌未知时按候选顺序尝试，直到解析成功"
    assert _col35._server_types.get("SrvForge") == "forge", "实测成功的指令可反推品牌"
    assert _col35.store.latest("SrvForge").tps1 == 20.0
    assert _col35.store.latest("SrvForge").tps5 is None, "Forge 单值没有 5m 档"
    await _smp("SrvForge")
    assert _sm35.get("SrvForge").commands[-1] == "forge tps", "后续轮次复用缓存的指令"
    assert _col35.status("SrvForge")["tps_command_resolved"] == "forge tps"
    assert _col35.status("SrvForge")["server_type"] == "forge"
    # 显式指令优先于自动选择，且不走候选回退
    _col35.apply_settings("SrvForge", {"tps_command": "spark tps"})
    await _smp("SrvForge")
    assert _sm35.get("SrvForge").commands[-1] == "spark tps", "显式指令覆盖自动选择"
    _col35.apply_settings("SrvForge", {"tps_command": "spark tps"})
    await _smp("SrvForge")
    assert _sm35.get("SrvForge").commands[-1] == "spark tps", "显式指令覆盖自动选择"
    # get_status 自报品牌：不依赖延迟探测地址，首轮即执行 neoforge tps
    _col35._ping = None
    await _smp("SrvStatus")
    assert _sm35.get("SrvStatus").commands == ["neoforge tps"], \
        "get_status 识别 neoforge 后首轮即用 neoforge tps"
    assert _col35.status("SrvStatus")["server_type"] == "neoforge"
    assert _col35.store.latest("SrvStatus").tps1 == 20.0
    # 通道失败（output=None）：只尝试首个候选，不换指令重发（超时 ≠ 失败）
    await _smp("SrvNull")
    assert _sm35.get("SrvNull").commands == ["tps"], \
        "通道失败不得换指令重发，避免同一条指令在服务器上执行两遍"
    assert _col35.store.latest("SrvNull").tps1 is None
    assert "TPS 不可用" in _col35.status("SrvNull")["last_error"]
    # 原版端没有 TPS 指令：全部候选失败 → 冷却，下一轮不再连发无效指令
    await _smp("SrvVanilla")
    assert _sm35.get("SrvVanilla").commands == [
        "tps", "forge tps", "neoforge tps", "spark tps"], \
        "未知品牌要把候选都试一遍，错误信息里能看出试过哪些"
    assert "已尝试" in _col35.status("SrvVanilla")["last_error"]
    await _smp("SrvVanilla")
    assert _sm35.get("SrvVanilla").commands == [
        "tps", "forge tps", "neoforge tps", "spark tps"], \
        "冷却期内不应重复尝试候选指令"

    # 动态设置（仪表盘入口，不走 conf schema）：apply_settings 即时生效 + 持久化
    _upd35 = _col35.apply_settings("Srv", {"enabled": False, "interval": 120, "retention_days": 3})
    assert isinstance(_upd35.enabled, bool) and _upd35.enabled is False
    assert _col35.status("Srv")["enabled"] is False
    assert _col35.status("Srv")["interval"] == 120
    assert _col35.status("Srv")["retention_days"] == 3
    # 非法值防御式兜底（间隔下限 10 / 保留至少 1 / 空指令回落 auto）
    _col35.apply_settings("Srv", {"interval": 3, "retention_days": 0, "tps_command": "   "})
    assert _col35.status("Srv")["interval"] == 10
    assert _col35.status("Srv")["retention_days"] == 1
    assert _col35.status("Srv")["tps_command"] == "auto"
    # 持久化恢复：相同数据目录新建采集器，仪表盘保存的设置优先生效
    _col35b = _MC35(_mdir35, _sm35)
    _col35b.start({"Srv": _cfg35_on})
    assert _col35b.status("Srv")["enabled"] is False, "settings.json 中的设置应覆盖代码默认"
    assert _col35b.status("Srv")["interval"] == 10
    # 恢复 Srv 为启用状态，供后续 (e) 段路由断言使用（apply 需在事件循环内）
    _col35.apply_settings("Srv", {"enabled": True})
    await _col35.stop()
    await _col35b.stop()
_asyncio35.run(_d35())

# 渲染：Forge 单值 TPS 不标 1m/5m/15m（三档齐全才标）
from astrbot_plugin_minecraft_queqiao.services.renderer import InfoRenderer as _IR35
_ss35 = _SStat35.from_dict({"server_type": "forge", "server_version": "1.20.1"})
_txt35_single = _IR35.format_status("SrvForge", _ss35, tps=(20.0, None, None))
assert "TPS：20.0" in _txt35_single and "1m/5m/15m" not in _txt35_single, _txt35_single
_txt35_full = _IR35.format_status("Srv", _ss35, tps=(20.0, 19.5, 19.0))
assert "TPS：20.0 / 19.5 / 19.0（1m/5m/15m）" in _txt35_full, _txt35_full

# (e) WebApiController：监控路由注册与响应
class _MockCtx35:
    def __init__(self):
        self.routes = []
    def register_web_api(self, path, handler, methods, desc):
        self.routes.append((path, handler, methods, desc))

from astrbot_plugin_minecraft_queqiao.services.web_api import WebApiController as _WAC35
import astrbot_plugin_minecraft_queqiao.services.web_api as _wa35

_ctx35 = _MockCtx35()
_wac35 = _WAC35(_ctx35, _sm35, None, None, None,
                {"Srv": _cfg35_on, "Srv2": _SC35.from_dict({})}, None, _col35)
_wac35.register_routes()
# 32 条基础路由（/config、/page/switch 已随配置独立页移除；/config/full 与
# /config/save 恢复供 dashboard 配置视图使用）
# + 5 条监控路由；无互切路由
assert len(_ctx35.routes) == 38, f"监控注入后应注册 38 条路由（含 /personas）, 实际 {len(_ctx35.routes)}"
_rp35 = [r[0] for r in _ctx35.routes]
assert "/astrbot_plugin_minecraft_queqiao/monitor/status" in _rp35
assert "/astrbot_plugin_minecraft_queqiao/monitor/<server_name>/series" in _rp35
assert "/astrbot_plugin_minecraft_queqiao/monitor/settings" in _rp35
assert "/astrbot_plugin_minecraft_queqiao/monitor/<server_name>/sample" in _rp35
assert "/astrbot_plugin_minecraft_queqiao/monitor/<server_name>/clear" in _rp35, "清除数据路由应注册"
assert "/astrbot_plugin_minecraft_queqiao/panel/prefs" in _rp35, "面板偏好路由应注册"
# monitor/status：每台服务器一份状态（默认开启）
_res_mstat35 = _asyncio35.run(_wac35.get_monitor_status())
_mons35 = _res_mstat35["data"]["monitors"]
assert set(_mons35.keys()) == {"Srv", "Srv2"}
assert _mons35["Srv"]["enabled"] is True and _mons35["Srv"]["sample_count"] >= 1
assert _mons35["Srv2"]["enabled"] is True, "未显式配置的服务器默认开启监控"
assert _mons35["Srv2"]["interval"] == 60 and _mons35["Srv2"]["tps_command"] == "auto"
assert _mons35["Srv2"]["tps_command_resolved"] == "tps", "auto 无类型缓存时回落默认 tps"
# monitor/series：聚合序列 + 摘要（覆盖刚才收集的样本）
_wa35.request.query = {"range": "24h"}
_res_mseries35 = _asyncio35.run(_wac35.get_monitor_series("Srv"))
_data35 = _res_mseries35["data"]
assert _data35["server"] == "Srv" and _data35["range_hours"] == 24
assert _data35["bucket_seconds"] == 600, "24h 时间窗自动选 10 分钟桶"
_tps_series35 = _data35["series"]["tps"]
assert _tps_series35["summary"]["count"] >= 1
assert _data35["series"]["latency"]["summary"]["count"] >= 1
# 非法 range 回落 24h
_wa35.request.query = {"range": "bogus"}
assert _asyncio35.run(_wac35.get_monitor_series("Srv"))["data"]["range_hours"] == 24
# 服务器不存在 / 无实例 → 404
_wa35.request.query = {}
assert _asyncio35.run(_wac35.get_monitor_series("ghost"))["status_code"] == 404
assert _asyncio35.run(_wac35.get_monitor_series("Srv2"))["status_code"] == 404
# range/bucket 解析：实时模式用分钟/秒单位
_wa35.request.query = {"range": "1m", "bucket": "10s"}
_h35, _b35 = _wac35._parse_monitor_window()
assert abs(_h35 - 1 / 60) < 1e-9 and _b35 == 10, "1m 窗口 + 10s 桶（实时模式）"
# 实时模式桶宽跟随采样频率：1s 频率 → 1s 桶（下限放开到 1s，此前钳制 5s）
_wa35.request.query = {"range": "1m", "bucket": "1s"}
_h35, _b35 = _wac35._parse_monitor_window()
assert _b35 == 1, "1s 桶（realtime_interval=1 的实时曲线）"
_wa35.request.query = {"range": "30s"}
_h35, _b35 = _wac35._parse_monitor_window()
assert abs(_h35 - 30 / 3600) < 1e-9 and _b35 == 60, "30s 窗口自动 60s 桶"
_wa35.request.query = {"range": "bogus"}
assert _wac35._parse_monitor_window()[0] == 24.0, "非法 range 回落 24h"
# monitor/settings：保存设置（模拟仪表盘表单提交）→ 立即生效并持久化
_orig_json35 = _wa35.request.json
async def _fake_json_save35(default=None):
    return {"server_name": "Srv", "enabled": False, "interval": 90,
            "retention_days": 5, "tps_command": "spark tps",
            "ping_host": "mc.example.com", "ping_port": 12345,
            "default_tab": "latency", "realtime_interval": 3,
            "auto_refresh_interval": 30}
_wa35.request.json = _fake_json_save35
_res_save35 = _asyncio35.run(_wac35.save_monitor_settings())
_wa35.request.json = _orig_json35
assert _res_save35["data"]["server"] == "Srv"
assert _res_save35["data"]["settings"]["enabled"] is False
assert _res_save35["data"]["settings"]["interval"] == 90
assert _res_save35["data"]["settings"]["ping_host"] == "mc.example.com"
assert _res_save35["data"]["settings"]["ping_port"] == 12345
assert _res_save35["data"]["settings"]["default_tab"] == "latency", "默认展示项随设置持久化"
assert _res_save35["data"]["settings"]["realtime_interval"] == 3, "实时采集频率随设置持久化"
assert _res_save35["data"]["settings"]["auto_refresh_interval"] == 30, "自动刷新间隔随设置持久化"
assert _col35.status("Srv")["default_tab"] == "latency", "保存后即时生效"
assert _col35.status("Srv")["realtime_interval"] == 3, "频率保存后即时生效"
assert _col35.status("Srv")["auto_refresh_interval"] == 30, "自动刷新间隔保存后即时生效"
assert _col35.status("Srv")["enabled"] is False, "保存后应即时生效"
# 缺 server_name → 400；未知服务器 → 404；空字段 → 400
async def _fake_json_none35(default=None):
    return {}
_wa35.request.json = _fake_json_none35
assert _asyncio35.run(_wac35.save_monitor_settings())["status_code"] == 400
async def _fake_json_ghost35(default=None):
    return {"server_name": "ghost", "enabled": False}
_wa35.request.json = _fake_json_ghost35
assert _asyncio35.run(_wac35.save_monitor_settings())["status_code"] == 404
async def _fake_json_empty35(default=None):
    return {"server_name": "Srv"}
_wa35.request.json = _fake_json_empty35
assert _asyncio35.run(_wac35.save_monitor_settings())["status_code"] == 400
_wa35.request.json = _orig_json35

# monitor/<server>/sample：立即采集（不等下一个间隔）→ 采样数 +1 并返回状态。
# apply_settings 启用会重建采样 task，须与采样同处一个事件循环
async def _sample_now_e35():
    _col35.apply_settings("Srv", {"enabled": True})
    _col35._ping = _fake_ping_ok35
    before = _col35.status("Srv")["sample_count"]
    resp = await _wac35.sample_monitor("Srv")
    ghost = await _wac35.sample_monitor("ghost")
    return resp, before, ghost
_res_smp35, _before_smp35, _ghost_smp35 = _asyncio35.run(_sample_now_e35())
assert _res_smp35["data"]["server"] == "Srv"
assert _res_smp35["data"]["status"]["sample_count"] == _before_smp35 + 1, "立即采集应新增一个样本"
assert _res_smp35["data"]["status"]["latest"]["tps1"] == 20.0
assert _ghost_smp35["status_code"] == 404, "未知服务器 → 404"

print("OK  TPS 解析 / 监控配置与 schema 守卫(不进 conf) / 时序存储(落盘·聚合·P95·坏行·跨天·清理) / "
      "采集器(并行采样·未连接跳过·动态设置即时生效·持久化恢复) / Web API 路由与响应")

print("\n=== 36. 直连 host:port 状态/玩家查询（mc status/list <地址>） ===")
import asyncio as _asyncio36
from astrbot_plugin_minecraft_queqiao.handlers.commands import (
    CommandHandler as _CH36,
    parse_direct_address as _parse_addr36,
)
from astrbot_plugin_minecraft_queqiao.services.renderer import InfoRenderer as _IR36
from astrbot_plugin_minecraft_queqiao.services.slp_ping import McPingResult as _MPR36
import astrbot_plugin_minecraft_queqiao.handlers.commands as _cmd_mod36

# (a) 地址解析：host[:port] 各形态 / 编号不误判 / 非法输入
assert _parse_addr36("127.0.0.1:25565") == ("127.0.0.1", 25565)
assert _parse_addr36("127.0.0.1") == ("127.0.0.1", 25565), "缺省端口 25565"
assert _parse_addr36("play.example.com:19132") == ("play.example.com", 19132)
assert _parse_addr36("localhost") == ("localhost", 25565), "域名/主机名允许"
assert _parse_addr36("[::1]:25566") == ("::1", 25566)
assert _parse_addr36("::1") == ("::1", 25565), "裸 IPv6 缺省端口"
assert _parse_addr36("1:2") == ("1", 2), "host:port 形态（非纯数字）"
# 纯数字 = 配置内编号，绝不当作地址
assert _parse_addr36("1") is None and _parse_addr36("") is None
# 非法端口 / 空 host / 含空白 / 路径分隔符
assert _parse_addr36("127.0.0.1:abc") is None
assert _parse_addr36("127.0.0.1:0") is None and _parse_addr36("127.0.0.1:65536") is None
assert _parse_addr36("127.0.0.1:") is None
assert _parse_addr36(":25565") is None
assert _parse_addr36("host with space") is None
assert _parse_addr36("http://x") is None
assert _parse_addr36("[::1") is None and _parse_addr36("[::1]:abc") is None

# (b) SLP 直连端到端：本地伪造 MC 状态服务端（带 sample），真实走协议
def _mc_varint_enc36(value):
    out = bytearray()
    while True:
        if value & ~0x7F == 0:
            out.append(value)
            return bytes(out)
        out.append((value & 0x7F) | 0x80)
        value >>= 7


async def _fake_mc_server36(reader, writer):
    try:
        length = 0
        shift = 0
        while True:
            b = (await reader.readexactly(1))[0]
            length |= (b & 0x7F) << shift
            shift += 7
            if b & 0x80 == 0:
                break
        await reader.readexactly(length)
        await reader.readexactly(2)
        body = json.dumps({
            "version": {"name": "Paper 1.20.4", "protocol": 765},
            "players": {"max": 100, "online": 2, "sample": [
                {"name": "Steve", "id": "u1"}, {"name": "Alex", "id": "u2"},
            ]},
            "description": {"text": {"text": "直连测试服"}},
        }).encode("utf-8")
        payload = b"\x00" + _mc_varint_enc36(len(body)) + body
        writer.write(_mc_varint_enc36(len(payload)) + payload)
        await writer.drain()
    except Exception:
        pass
    finally:
        writer.close()


async def _fake_mc_server_nosample36(reader, writer):
    """sample 留空但 online>0：验证按「仅人数」降级渲染。"""
    try:
        length = 0
        shift = 0
        while True:
            b = (await reader.readexactly(1))[0]
            length |= (b & 0x7F) << shift
            shift += 7
            if b & 0x80 == 0:
                break
        await reader.readexactly(length)
        await reader.readexactly(2)
        body = json.dumps({
            "version": {"name": "Paper 1.20.4", "protocol": 765},
            "players": {"max": 100, "online": 5},
            "description": {"text": ""},
        }).encode("utf-8")
        payload = b"\x00" + _mc_varint_enc36(len(body)) + body
        writer.write(_mc_varint_enc36(len(payload)) + payload)
        await writer.drain()
    except Exception:
        pass
    finally:
        writer.close()


async def _direct_e2e36():
    server = await _asyncio36.start_server(_fake_mc_server36, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    try:
        _h36 = _CH36(None, None, _IR36())
        out = await _h36.handle_direct_status("127.0.0.1", port)
        assert "127.0.0.1:%d" % port in out and "Paper 1.20.4" in out, out
        assert "2/100" in out and "直连测试服" in out and "ms" in out, out
        assert "Steve" in out and "Alex" in out, out
        out = await _h36.handle_direct_list("127.0.0.1", port)
        assert "在线查询" in out and "2 人" in out and "Steve" in out, out
        # 直连列表与配置内渲染同一套取数语义：source=slp 标注（在线查询）
    finally:
        server.close()
        await server.wait_closed()

    # sample 为空 + online>0 → 降级「仅人数」，不谎报名单
    server2 = await _asyncio36.start_server(_fake_mc_server_nosample36, "127.0.0.1", 0)
    port2 = server2.sockets[0].getsockname()[1]
    try:
        _h36b = _CH36(None, None, _IR36())
        out = await _h36b.handle_direct_list("127.0.0.1", port2)
        assert "5/100" in out and "未返回玩家名" in out, out
        out = await _h36b.handle_direct_status("127.0.0.1", port2)
        assert "5/100" in out and "玩家" not in out, "sample 空时状态不展示玩家行"
    finally:
        server2.close()
        await server2.wait_closed()

    # 无法连接 → 明确报错（不走配置内服务器）
    out = await _h36.handle_direct_status("127.0.0.1", 1)
    assert "无法连接服务器 127.0.0.1:1" in out, out
    out = await _h36.handle_direct_list("127.0.0.1", 1)
    assert "无法获取服务器 127.0.0.1:1" in out, out
_asyncio36.run(_direct_e2e36())

print("OK  地址解析(IPv4/域名/端口/IPv6/编号不误判) / 直连状态与玩家列表渲染(带 sample) / "
      "sample 空降级仅人数 / 连接失败明确报错")

print("\n=== 37. 实时采样互斥：sample_now 与正常周期不并发（跳过堆积） ===")
import asyncio as _asyncio37
from astrbot_plugin_minecraft_queqiao.services.monitor import MonitorCollector as _MC37

_mdir37 = pathlib.Path("/tmp/queqiao_test_monitor37")
if _mdir37.exists():
    _shutil35.rmtree(_mdir37)
_mdir37.mkdir(parents=True, exist_ok=True)
_sm37 = _SM35()
_sm37.add("Srv", _FakeInst35(
    connected=True, rcon_out="TPS from last 1m, 5m, 15m: 20.0, 20.0, 20.0"))
_col37 = _MC37(_mdir37, _sm37)
_col37._ping = _fake_ping_ok35


async def _mutex37():
    # 以 enabled=False 启动：_loop 空转（sleep 60），采样轮次完全由
    # sample_now 手动控制，排除后台任务并发干扰（sample_now 不检查 enabled）
    _col37.start({"Srv": _SC35.from_dict(
        {"monitor": {"enabled": False}})})
    _col37.apply_settings("Srv", {"ping_host": "mc.example.com", "realtime_interval": 1})
    # (a) 锁空闲：sample_now 正常采样一次
    st = await _col37.sample_now("Srv")
    assert st is not None and st["sample_count"] == 1, st
    assert st["realtime_interval"] == 1, "设置里的实时频率应透传"
    # (b) 锁被占用（模拟上一轮采样未完成 / 正常周期正在采）：跳过本次、
    #     快速返回当前状态，sample_count 不得增加——实时高频不堆积
    lock = _col37._lock_for("Srv")
    await lock.acquire()
    try:
        st2 = await _col37.sample_now("Srv")
        assert st2 is not None and st2["sample_count"] == 1, \
            "锁占用时跳过采样，sample_count 不得增加"
    finally:
        lock.release()
    # (c) 释放后恢复采样
    st3 = await _col37.sample_now("Srv")
    assert st3["sample_count"] == 2, st3
_asyncio37.run(_mutex37())
print("OK  锁空闲正常采样 / 锁占用跳过不堆积 / 释放后恢复 / 实时频率设置透传")

print("\n=== 38. 实时采样后端常驻任务（与正常周期同架构） ===")
import asyncio as _asyncio38
from astrbot_plugin_minecraft_queqiao.services.monitor import MonitorCollector as _MC38
from astrbot_plugin_minecraft_queqiao.services.monitor import MonitorSample as _MS38
import time as _time38

_mdir38 = pathlib.Path("/tmp/queqiao_test_monitor38")
if _mdir38.exists():
    _shutil35.rmtree(_mdir38)
_mdir38.mkdir(parents=True, exist_ok=True)
_sm38 = _SM35()
_sm38.add("Srv", _FakeInst35(
    connected=True, rcon_out="TPS from last 1m, 5m, 15m: 20.0, 20.0, 20.0"))
_col38 = _MC38(_mdir38, _sm38)
_col38._ping = _fake_ping_ok35


async def _rt38():
    # enabled=False 启动：实时任务常驻但空转（与 _loop 同架构）
    _col38.start({"Srv": _SC35.from_dict({"monitor": {"enabled": False}})})
    assert "Srv" in _col38._realtime_tasks and not _col38._realtime_tasks["Srv"].done(), \
        "实时采样任务应随 start 常驻"
    # 与正常周期共用同一把互斥锁（严格串行）
    assert _col38._lock_for("Srv") is _col38._lock_for("Srv")
    # realtime_interval 改动即时生效（任务循环内实时读取）
    _col38.apply_settings("Srv", {"enabled": True, "ping_host": "mc.example.com",
                                  "realtime_interval": 3})
    assert _col38.status("Srv")["realtime_interval"] == 3
    # 等后端实时任务自动采样（3s 间隔，最多等 7s）——不依赖任何前端循环
    for _ in range(7):
        await asyncio.sleep(1)
        if _col38.store.sample_count("Srv") > 0:
            break
    assert _col38.store.sample_count("Srv") > 0, "后端实时任务应在开启后自动采样"
    # 固定间隔调度：采样耗时被单调时钟补偿，相邻样本间隔 ≈ realtime_interval
    # （此前「采样+等待」的实际周期 = 采样耗时 + interval，60 秒窗口样本数
    # 永远到不了周期数，如 1s 设置 → 1.18s 实际周期 → 窗口约 51 个样本）
    _col38.apply_settings("Srv", {"realtime_interval": 1})
    _before38 = _col38.store.sample_count("Srv")
    for _ in range(8):
        await asyncio.sleep(1)
        if _col38.store.sample_count("Srv") >= _before38 + 4:
            break
    _recent38 = _col38.store._read_since("Srv", _time38.time() - 30)
    _gaps38 = [b.ts - a.ts for a, b in zip(_recent38, _recent38[1:])]
    _med38 = sorted(_gaps38)[len(_gaps38) // 2] if _gaps38 else 0.0
    assert 0.6 < _med38 < 1.2, \
        f"固定间隔调度应≈1s（旧行为≈1.18s），实际中位间隔 {_med38:.2f}s"
    # 尾部扫描（高频采样优化）：只返回 since_ts 之后的样本且保持旧→新
    _srv_dir = _mdir38 / "Srv"
    _srv_dir.mkdir(parents=True, exist_ok=True)
    _p38 = _srv_dir / (_time38.strftime("%Y-%m-%d") + ".jsonl")
    _base38 = _time38.time()
    with open(_p38, "a", encoding="utf-8") as _h38:
        for _i in range(2000):
            _h38.write(json.dumps({"ts": round(_base38 - 120 + _i * 0.06, 3),
                                   "online": 1, "tps1": 20.0, "tps5": None,
                                   "tps15": None, "latency_ms": 50.0}) + "\n")
    _since38 = _base38 - 60
    _tail38 = _col38.store._iter_tail_since(_p38, _since38)
    assert len(_tail38) > 0 and all(s.ts >= _since38 for s in _tail38), \
        "尾部扫描应只返回窗口内样本"
    assert _tail38 == sorted(_tail38, key=lambda s: s.ts), "尾部扫描输出应为旧→新"
    # 关停：正常 + 实时任务全部取消
    await _col38.stop()
    assert not _col38._realtime_tasks and not _col38._tasks


_asyncio38.run(_rt38())
print("OK  实时任务随 start 常驻 / 与正常周期同锁串行 / 设置即时生效 / 自动采样 / 尾部扫描窗口过滤与排序 / stop 全量取消")

print("\n=== 39. 面板级偏好长期存储（后端 panel_prefs.json） ===")
from astrbot_plugin_minecraft_queqiao.services.panel_prefs import PanelPrefsStore as _PP39

_mdir39 = pathlib.Path("/tmp/queqiao_test_prefs39")
if _mdir39.exists():
    _shutil35.rmtree(_mdir39)
_mdir39.mkdir(parents=True, exist_ok=True)
_pp39 = _PP39(_mdir39)
_pp39.update({"terminal_days": 5})
assert _pp39.get("terminal_days") == 5
assert _pp39.all() == {"terminal_days": 5}
# 重新加载（模拟插件重启）后仍在：权威数据落盘，不依赖浏览器 localStorage
_pp39b = _PP39(_mdir39)
assert _pp39b.get("terminal_days") == 5, "面板偏好应持久化到磁盘"

# Web API：注入 panel_prefs 的控制器提供 /panel/prefs 读写
_wac39 = _WAC35(_ctx35, _sm35, None, None, None,
                {"Srv": _cfg35_on}, None, None, _pp39b)
_res_prefs39 = _wac39.get_panel_prefs()  # 同步方法，直接调用
assert _res_prefs39["data"]["prefs"]["terminal_days"] == 5
# 合并写入 + 钳制：-1 → 0，99 → 30
_orig_json39 = _wa35.request.json
async def _fake_json_prefs39_a(default=None): return {"terminal_days": -1}
_wa35.request.json = _fake_json_prefs39_a
assert _asyncio35.run(_wac39.set_panel_prefs())["data"]["prefs"]["terminal_days"] == 0
async def _fake_json_prefs39_b(default=None): return {"terminal_days": 99}
_wa35.request.json = _fake_json_prefs39_b
assert _asyncio35.run(_wac39.set_panel_prefs())["data"]["prefs"]["terminal_days"] == 30
async def _fake_json_prefs39_c(default=None): return {"terminal_days": "abc"}
_wa35.request.json = _fake_json_prefs39_c
assert _asyncio35.run(_wac39.set_panel_prefs())["status_code"] == 400
async def _fake_json_prefs39_d(default=None): return {}
_wa35.request.json = _fake_json_prefs39_d
# 空字段：返回现有偏好不落盘
assert _asyncio35.run(_wac39.set_panel_prefs())["data"]["prefs"]["terminal_days"] == 30
# auto_refresh：布尔落盘、字符串 true/false 解析、非法值拒绝
async def _fake_json_prefs39_e(default=None): return {"auto_refresh": True}
_wa35.request.json = _fake_json_prefs39_e
assert _asyncio35.run(_wac39.set_panel_prefs())["data"]["prefs"]["auto_refresh"] is True
async def _fake_json_prefs39_f(default=None): return {"auto_refresh": "false"}
_wa35.request.json = _fake_json_prefs39_f
assert _asyncio35.run(_wac39.set_panel_prefs())["data"]["prefs"]["auto_refresh"] is False
async def _fake_json_prefs39_g(default=None): return {"auto_refresh": "yes"}
_wa35.request.json = _fake_json_prefs39_g
assert _asyncio35.run(_wac39.set_panel_prefs())["status_code"] == 400
# active_tab（服务器视图记忆）：字符串 strip 落盘、空串忽略、超长/非法类型拒绝
async def _fake_json_prefs39_h(default=None): return {"active_tab": "  Srv  "}
_wa35.request.json = _fake_json_prefs39_h
assert _asyncio35.run(_wac39.set_panel_prefs())["data"]["prefs"]["active_tab"] == "Srv"
async def _fake_json_prefs39_i(default=None): return {"active_tab": "   "}
_wa35.request.json = _fake_json_prefs39_i
assert _asyncio35.run(_wac39.set_panel_prefs())["data"]["prefs"]["active_tab"] == "Srv"
async def _fake_json_prefs39_j(default=None): return {"active_tab": "x" * 65}
_wa35.request.json = _fake_json_prefs39_j
assert _asyncio35.run(_wac39.set_panel_prefs())["status_code"] == 400
async def _fake_json_prefs39_k(default=None): return {"active_tab": 42}
_wa35.request.json = _fake_json_prefs39_k
assert _asyncio35.run(_wac39.set_panel_prefs())["status_code"] == 400
_wa35.request.json = _orig_json39
# 重启后仍为最后一次合法值
assert _PP39(_mdir39).get("terminal_days") == 30
assert _PP39(_mdir39).get("auto_refresh") is False
assert _PP39(_mdir39).get("active_tab") == "Srv"
print("OK  存储落盘重启可读 / GET 合并写入 / terminal_days 钳制与非法拒绝 / auto_refresh 布尔与非法拒绝 / active_tab 字符串落盘与空串忽略 / 空字段不落盘")

print("\n=== 40. 清除监控采集数据（store.clear + Web API） ===")
_mdir40 = pathlib.Path("/tmp/queqiao_test_monitor40")
if _mdir40.exists():
    _shutil35.rmtree(_mdir40)
_mdir40.mkdir(parents=True, exist_ok=True)
_sm40 = _SM35()
_sm40.add("Srv", _FakeInst35(
    connected=True, rcon_out="TPS from last 1m, 5m, 15m: 20.0, 20.0, 20.0"))
_col40 = _MC38(_mdir40, _sm40)
_col40._ping = _fake_ping_ok35
# 直接写 6 条采样（绕开任务竞争），验证 clear 计数与文件删除
for _i in range(6):
    _col40.store.append("Srv", _MS38(
        ts=_time38.time() - 60 + _i, online=1, tps1=19.0, tps5=None,
        tps15=None, latency_ms=50.0))
assert _col40.store.sample_count("Srv") == 6
_removed40 = _col40.clear_data("Srv")
assert _removed40 == 6, f"clear 应返回删除条数 6, 实际 {_removed40}"
assert _col40.store.sample_count("Srv") == 0, "清除后计数归零"
assert _col40.store.latest("Srv") is None, "清除后最新采样清空"
_srv_dir40 = _mdir40 / "monitor" / "Srv"
assert not list(_srv_dir40.glob("*.jsonl")), "清除后分片文件应删除"
assert _col40.status("Srv")["last_error"] is None, "清除后最近错误重置"
# 采集任务继续：再写一条，计数从 1 重新累计（模拟下一轮采样）
_col40.store.append("Srv", _MS38(
    ts=_time38.time(), online=1, tps1=20.0, tps5=None, tps15=None, latency_ms=51.0))
assert _col40.store.sample_count("Srv") == 1, "清除后从零重新累计"

# Web API 路由
_wac40 = _WAC35(_ctx35, _sm35, None, None, None,
                {"Srv": _cfg35_on}, None, _col40)
_res_clear40 = _asyncio35.run(_wac40.clear_monitor_data("Srv"))
assert _res_clear40["data"]["success"] is True
assert _res_clear40["data"]["removed"] == 1, "Web API 返回本次删除条数"
assert _asyncio35.run(_wac40.clear_monitor_data("ghost"))["status_code"] == 404
print("OK  计数/最新值/分片全清 / 错误重置 / 删除后从零重采 / Web API 返回删除条数与 404 校验")

print("\n=== 41. 实时窗口样本数稳定（60 秒窗口 = 最近 60 个点） ===")
_mdir41 = pathlib.Path("/tmp/queqiao_test_monitor41")
if _mdir41.exists():
    _shutil35.rmtree(_mdir41)
_mdir41.mkdir(parents=True, exist_ok=True)
_col41 = _MC38(_mdir41, _SM35())
_base41 = _time38.time()
# 61 个每秒点落在 60 秒窗口（含边界）：cap=60 后稳定 60
for _i in range(61):
    _col41.store.append("Srv", _MS38(
        ts=_base41 - 60 + _i, online=1, tps1=20.0, tps5=None,
        tps15=None, latency_ms=50.0))
_s41 = _col41.store.series("Srv", _base41 - 60, 1, cap_seconds=60)
assert _s41["latency"]["summary"]["count"] == 60, "60 秒窗口应稳定 60 个点"
assert len(_s41["latency"]["points"]) == 60, "曲线应 60 个桶"
assert _s41["latency"]["points"][0]["ts"] == int(_base41 - 60) + 1, "截断应保留最近 60 个点"
# 不足上限（采样慢/刚启动）时不截断：30 个样本（首条恰等于 since 边界，
# 应被 >= 语义包含）
_col41.store.clear("Srv")
for _i in range(30):
    _col41.store.append("Srv", _MS38(
        ts=_base41 - 30 + _i, online=1, tps1=19.0, tps5=None,
        tps15=None, latency_ms=49.0))
_raw41b = _col41.store._read_since("Srv", _base41 - 30)
assert len(_raw41b) == 30, "read_since 应含边界样本 30 条, 实际 %d" % len(_raw41b)
_s41b = _col41.store.series("Srv", _base41 - 30, 1, cap_seconds=60)
assert _s41b["latency"]["summary"]["count"] == 30, "样本不足上限时不截断"
# 正常长窗口（24h、cap=86400）不受影响
assert _col41.store.series("Srv", _base41 - 3600, 600, cap_seconds=86400)["latency"]["summary"]["count"] == 30
print("OK  61→稳定60 / 不足上限不截断 / 长窗口cap不误伤")

print("\n=== 42. 连接层运行观测（runtime_stats / 重连回调 / 超时计数 / API 暴露） ===")
from astrbot_plugin_minecraft_queqiao.core.queqiao_client import (
    QueQiaoClient as _QC42, QueQiaoTimeout as _QTO42,
    SharedReverseServer as _SRS42, reverse_servers_snapshot as _rss42,
)
from astrbot_plugin_minecraft_queqiao.core.server_manager import ServerManager as _SM42
from astrbot_plugin_minecraft_queqiao.services.metrics import MetricsCollector as _Metrics42

# (a) runtime_stats 字段齐全且只读反映内部状态
_cfg42 = _SC35.from_dict({"server": {"server_name": "Srv42", "ws_mode": "forward"},
    "reconnect": {"max_reconnect": 3, "reconnect_interval": 1}})
_qc42 = _QC42(_cfg42)
_s42 = _qc42.runtime_stats
assert _s42["connected"] is False and _s42["retry_count"] == 0
assert _s42["reconnect_stage"] == "" and _s42["reconnect_exhausted"] is False
assert _s42["pending_api_calls"] == 0 and _s42["api_timeouts"] == 0
assert _s42["last_disconnect_reason"] == ""
_qc42._retries = 5
_qc42._last_reconnect_stage = "低频"
_qc42._api_timeouts = 3
_qc42._pending["echo-x"] = object()  # len 只看长度，类型无关
_s42b = _qc42.runtime_stats
assert _s42b["retry_count"] == 5 and _s42b["reconnect_stage"] == "低频"
assert _s42b["pending_api_calls"] == 1 and _s42b["api_timeouts"] == 3

# (b) _backoff 触发 on_reconnect：退避段（threshold=0 关闭低频）且记录阶段
_ev42 = []
async def _onrc42(attempt, stage):
    _ev42.append((attempt, stage))
async def _fake_sleep42(*a, **k):
    return None
_cfg42b = _SC35.from_dict({"server": {"server_name": "Srv42b", "ws_mode": "forward"},
    "reconnect": {"reconnect_interval": 1, "low_frequency_threshold": 0}})
_qc42b = _QC42(_cfg42b, on_reconnect=_onrc42)
_qc42b._retries = 1
_orig_sleep42 = asyncio.sleep
asyncio.sleep = _fake_sleep42
asyncio.run(_qc42b._backoff())
assert _qc42b._retries == 2, f"退避段 retries 应 +1, 实际 {_qc42b._retries}"
assert _ev42 == [(2, "退避")], _ev42
assert _qc42b.runtime_stats["reconnect_stage"] == "退避"
assert _qc42b.runtime_stats["reconnect_exhausted"] is False

# (c) 达上限：max_reconnect=3，第 4 次停止并回调 stage=上限
_qc42c = _QC42(_cfg42, on_reconnect=_onrc42)
_qc42c._retries = 3
asyncio.run(_qc42c._backoff())
assert _qc42c._reconnect_exhausted is True and _qc42c._running is False
assert _ev42[-1] == (4, "上限"), _ev42
assert _qc42c.runtime_stats["reconnect_exhausted"] is True
asyncio.sleep = _orig_sleep42

# (d) call_api 超时 → api_timeouts+1 且仍抛 QueQiaoTimeout（禁止据此重发）
_qc42d = _QC42(_cfg42)
_qc42d._connected = True
async def _fake_send42d(payload):
    return True
_qc42d._send = _fake_send42d
_to42 = False
try:
    asyncio.run(_qc42d.call_api("broadcast", {"message": [{"text": "x"}]}, timeout=0.01))
except _QTO42:
    _to42 = True
assert _to42, "超时应抛 QueQiaoTimeout（语义：禁止据此重发）"
assert _qc42d.runtime_stats["api_timeouts"] == 1, "超时应累计 api_timeouts"
assert _qc42d.runtime_stats["pending_api_calls"] == 0, "超时后未决请求应清理"

# (e) Web API：/stats 重连汇总 + /servers 单服 client 观测字段
_sm42 = _SM42()
_sm42.add(_cfg42)  # Srv42：断线且重连中
_inst42 = _sm42.get("Srv42")
_inst42.client._retries = 2
_inst42.client._last_reconnect_stage = "退避"
_cfg42x = _SC35.from_dict({"server": {"server_name": "Srv42x", "ws_mode": "forward"},
    "reconnect": {"max_reconnect": 1}})
_sm42.add(_cfg42x)  # Srv42x：已达上限
_inst42x = _sm42.get("Srv42x")
_inst42x.client._reconnect_exhausted = True
_m42 = _Metrics42()
_wac42 = _WAC35(_ctx35, _sm42, None, None, _m42, {"Srv42": _cfg42}, None, None)
_r42 = asyncio.run(_wac42.get_stats())
assert _r42["data"]["total_servers"] == 2, _r42["data"]
assert _r42["data"]["reconnecting_servers"] == 1, _r42["data"]
assert _r42["data"]["exhausted_servers"] == 1, _r42["data"]
_r42s = asyncio.run(_wac42.get_servers())
_srv42s = [s for s in _r42s["data"]["servers"] if s["server_name"] == "Srv42"]
assert len(_srv42s) == 1, _r42s["data"]
assert _srv42s[0]["client"]["retry_count"] == 2
assert _srv42s[0]["client"]["reconnect_stage"] == "退避"
assert _srv42s[0]["client"]["reconnect_exhausted"] is False
assert _srv42s[0]["client"]["api_timeouts"] == 0

# (f) 反向共享 WS 服务端快照：单例 snapshot 与全局只读枚举
assert _rss42() == [], "测试环境不应有反向共享服务端"
_srs42 = _SRS42("127.0.0.1", 9999, "/mc/ws")
_snap42 = _srs42.snapshot()
assert _snap42 == {"host": "127.0.0.1", "port": 9999, "path": "/mc/ws",
                   "running": False, "clients": []}, _snap42
_srs42.register("B", object())
_srs42.register("A", object())
assert _srs42.snapshot()["clients"] == ["A", "B"], "clients 应排序"
_r42r = asyncio.run(_wac42.get_reverse_servers())
assert _r42r["data"]["servers"] == [], "Web API 反向快照应返回空列表"
print("OK  runtime_stats 只读观测 / 退避与上限回调 / 超时计数且禁止重发 / Web API 汇总与反向快照")

print("\n=== 43. 面板直接管理 conf 服务器条目（新建/启用/改/删 + 热重载） ===")
import copy as _copy43
import pathlib as _pl43
from astrbot_plugin_minecraft_queqiao.services.web_api import (
    WebApiController as _WAC43,
    _as_bool as _ab43,
    _as_int as _ai43,
    _as_str_list as _asl43,
    _schema_default as _sd43,
)
import astrbot_plugin_minecraft_queqiao.services.web_api as _wa43

# --- schema 默认值推导（与配置页前端 makeDefault 同语义） ---
assert _sd43({"type": "bool", "default": True}) is True
assert _sd43({"type": "bool"}) is False
assert _sd43({"type": "int", "default": 8080}) == 8080
assert _sd43({"type": "int", "default": True}) == 0, "int 字段的布尔默认值应回落 0"
assert _sd43({"type": "string", "default": "ai"}) == "ai"
assert _sd43({"type": "list", "default": ["a"]}) == ["a"]
assert _sd43({"type": "object", "items": {"a": {"type": "bool", "default": True}}}) == {"a": True}
assert _sd43({"type": "template_list"}) is None and _sd43(None) is None
# 防御式解析：WebUI 可能把布尔/数字写成字符串
assert _ab43("true", False) is True and _ab43("False", True) is False
assert _ab43(None, True) is True and _ab43("weird", True) is True and _ab43(1, False) is True
assert _ai43("8180", 8080) == 8180 and _ai43("x", 8080) == 8080 and _ai43(True, 8080) == 8080
assert _asl43("a, b ,,c") == ["a", "b", "c"]
assert _asl43(["a", "", " b "]) == ["a", "b"] and _asl43(None) == []


class _SM43:
    """最小 server_manager 桩：面板只需 get() 判连接态。"""

    def __init__(self):
        self._inst = {}

    def get(self, name):
        return self._inst.get(name)

    def put(self, name, connected):
        self._inst[name] = types.SimpleNamespace(connected=connected)


class _FakeConfig43(dict):
    """近似 AstrBotConfig：dict 语义 + 异步保存（记录落盘内容）。"""

    def __init__(self, conf):
        super().__init__(conf)
        self.saves = []

    async def save_config_async(self, replace_config=None, **kwargs):
        self.saves.append(_copy43.deepcopy(replace_config))
        if replace_config:
            self.update(replace_config)
        return True


class _FakePlugin43:
    def __init__(self, conf, data_dir):
        self.config = _FakeConfig43(conf)
        self._data_dir = data_dir
        self.reloads = 0

    async def reload_config(self):
        self.reloads += 1


class _Ctx43:
    def __init__(self):
        self.routes = []

    def register_web_api(self, path, handler, methods, desc):
        self.routes.append((path, handler, methods, desc))


_tmp43 = tempfile.mkdtemp(prefix="queqiao_conf43_")
_conf43 = {
    "enabled": True,
    "mc_servers": [
        {
            "__template_key": "server",
            "enabled": True,
            "target_sessions": ["default:GroupMessage:1"],
            "server": {
                "server_name": "Server",
                "display_name": "方可梦",
                "ws_mode": "forward",
                "ws_url": "ws://127.0.0.1:8080/minecraft/ws",
                "reverse_port": 8080,
                "access_token": "topsecret",
            },
        },
        {
            "__template_key": "server",
            "enabled": False,
            "target_sessions": [],
            "server": {
                "server_name": "Server1",
                "display_name": "",
                "ws_mode": "reverse",
                "reverse_port": "8180",
            },
        },
    ],
}
_plugin43 = _FakePlugin43(_conf43, _tmp43)
_sm43 = _SM43()
_sm43.put("Server", True)  # 仅 Server 有运行时实例（Server1 未启用 → main 层跳过）
_ctx43 = _Ctx43()
_wac43 = _WAC43(
    _ctx43, _sm43, None, None, None,
    {"Server": ServerConfig.from_dict({})}, None, None, None, _plugin43,
)
_wac43.register_routes()
_rp43 = [r[0] for r in _ctx43.routes]
for _p43 in (
    "/astrbot_plugin_minecraft_queqiao/config/servers",
    "/astrbot_plugin_minecraft_queqiao/config/server/create",
    "/astrbot_plugin_minecraft_queqiao/config/server/update",
    "/astrbot_plugin_minecraft_queqiao/config/server/delete",
):
    assert _p43 in _rp43, f"缺少路由 {_p43}"

# 列表：未启用条目必须返回（面板据此渲染灰色卡片），且不回传 token 明文
_res43 = asyncio.run(_wac43.get_config_servers())
_items43 = _res43["data"]["servers"]
assert len(_items43) == 2, _items43
_it0, _it1 = _items43
assert _it0["server_name"] == "Server" and _it0["label"] == "方可梦"
assert _it0["enabled"] is True and _it0["running"] is True and _it0["connected"] is True
assert _it0["access_token_set"] is True and "access_token" not in _it0, "不得回传 token 明文"
assert _it0["target_sessions"] == ["default:GroupMessage:1"]
assert _it1["enabled"] is False, "未启用的条目也必须出现在面板数据里"
assert _it1["running"] is False and _it1["connected"] is False
assert _it1["label"] == "Server1", "display_name 为空回落 server_name"
assert _it1["ws_mode"] == "reverse" and _it1["reverse_port"] == 8180, "字符串端口需解析为 int"

_orig_json43 = _wa43.request.json


def _set_payload43(payload):
    async def _fake(default=None):
        return payload

    _wa43.request.json = _fake


# 新建：仅显式字段覆盖，其余按 _conf_schema.json 模板补齐（与 WebUI 新建条目一致）
_set_payload43({
    "server_name": "Server2",
    "display_name": "新服",
    "ws_mode": "forward",
    "ws_url": "ws://127.0.0.1:8280/minecraft/ws",
    "target_sessions": ["default:GroupMessage:2"],
    "enabled": False,
})
_res43c = asyncio.run(_wac43.create_config_server())
assert _res43c["data"]["saved"] is True and _res43c["data"]["server_name"] == "Server2"
assert _plugin43.reloads == 1, "改配置必须落盘 + 热重载"
_entries43 = _plugin43.config["mc_servers"]
assert len(_entries43) == 3, _entries43
_new43 = _entries43[2]
assert _new43["__template_key"] == "server" and _new43["enabled"] is False
assert _new43["target_sessions"] == ["default:GroupMessage:2"]
assert _new43["server"]["server_name"] == "Server2"
assert _new43["server"]["display_name"] == "新服"
assert _new43["server"]["ws_url"] == "ws://127.0.0.1:8280/minecraft/ws"
assert _new43["prefix"]["game_to_ai"] == "#", "新建条目按新分组结构补默认值"
assert _new43["prefix"]["enabled_directions"] == [
    "group_to_game", "game_to_group", "game_to_ai"
], "新建条目默认三个方向都启用"
assert _new43["server"]["reverse_port"] == 8080, "未指定的连接参数回落 schema 默认值"
assert _new43["server"]["client_origin"] == "astrbot"
# 消息类配置已拆成 format / forward / image 三个分组，新建条目按新结构生成
assert isinstance(_new43["format"], dict) and _new43["format"]["forward_chat_format"]
assert isinstance(_new43["forward"], dict) and _new43["forward"]["forward_chat_to_astrbot"] is True
assert isinstance(_new43["image"], dict) and _new43["image"]["mc_image_mode"] == "chatimage"
assert _new43["server"]["display_name_default"] == "MC"
assert list((_pl43.Path(_tmp43) / "conf_backups").glob("*.json")), "改配置前必须留备份"

# 校验失败不得落盘/热重载
_set_payload43({"server_name": "Server2"})
assert asyncio.run(_wac43.create_config_server())["status_code"] == 400, "同名服务器必须拒绝"
_set_payload43({"server_name": "   "})
assert asyncio.run(_wac43.create_config_server())["status_code"] == 400, "空服务器名必须拒绝"
assert _plugin43.reloads == 1 and len(_plugin43.config["mc_servers"]) == 3

# 启用切换（用户核心诉求：点一下把未启用的服务器启用）
_set_payload43({"index": 1, "enabled": True})
_res43u = asyncio.run(_wac43.update_config_server())
assert _res43u["data"]["saved"] is True
assert _plugin43.config["mc_servers"][1]["enabled"] is True
assert _plugin43.reloads == 2

# 字段级更新：未传字段保持原值，字符串数字按 int 落盘
_set_payload43({"index": 2, "display_name": "二号服", "reverse_port": "9999"})
asyncio.run(_wac43.update_config_server())
_u43 = _plugin43.config["mc_servers"][2]
assert _u43["server"]["display_name"] == "二号服" and _u43["server"]["reverse_port"] == 9999
assert _u43["server"]["ws_url"] == "ws://127.0.0.1:8280/minecraft/ws", "未传字段不得被清空"

# 改名冲突 / 定位失败
_set_payload43({"index": 2, "new_server_name": "Server"})
assert asyncio.run(_wac43.update_config_server())["status_code"] == 400, "改名撞名必须拒绝"
_set_payload43({"index": 99, "enabled": True})
assert asyncio.run(_wac43.update_config_server())["status_code"] == 404
_set_payload43({"server_name": "ghost", "enabled": True})
assert asyncio.run(_wac43.update_config_server())["status_code"] == 404

# 不带 index 时按 server_name 兜底定位
_set_payload43({"server_name": "Server2", "enabled": False})
assert asyncio.run(_wac43.update_config_server())["status_code"] == 200
assert _plugin43.config["mc_servers"][2]["enabled"] is False

# 删除
_set_payload43({"index": 2})
_res43d = asyncio.run(_wac43.delete_config_server())
assert _res43d["data"]["removed"] == "Server2"
assert len(_plugin43.config["mc_servers"]) == 2
_set_payload43({"index": 5})
assert asyncio.run(_wac43.delete_config_server())["status_code"] == 404

# 插件实例未注入时降级（旧测试桩 / 非 AstrBot 环境）
_wac43n = _WAC43(_Ctx43(), _sm43, None, None, None, {}, None, None, None, None)
assert asyncio.run(_wac43n.get_config_servers())["data"]["servers"] == []
assert asyncio.run(_wac43n.create_config_server())["status_code"] == 503
assert asyncio.run(_wac43n.update_config_server())["status_code"] == 503
assert asyncio.run(_wac43n.delete_config_server())["status_code"] == 503
_wa43.request.json = _orig_json43
print("OK  条目列表(含未启用) / 新建按 schema 补齐 / 启用切换 / 字段级更新 / 改名冲突 / 删除 / 备份与热重载 / 未注入插件降级")


print("\n=== 44. 仪表盘「功能设置」面板（AI 对话开关 / 面板偏好 / 折叠状态） ===")
import shutil as _sh44
import pathlib as _pl44
from astrbot_plugin_minecraft_queqiao.services.panel_prefs import PanelPrefsStore as _PP44
from astrbot_plugin_minecraft_queqiao.services.web_api import WebApiController as _WAC44
import astrbot_plugin_minecraft_queqiao.services.web_api as _wa44

_mdir44 = _pl44.Path("/tmp/queqiao_test_settings44")
if _mdir44.exists():
    _sh44.rmtree(_mdir44)
_mdir44.mkdir(parents=True, exist_ok=True)
_pp44 = _PP44(_mdir44)

_conf44 = {
    "enabled": True,
    "mc_servers": [
        {
            "__template_key": "server",
            "enabled": True,
            "target_sessions": ["default:GroupMessage:1"],
            "server": {
                "server_name": "Server",
                "display_name": "方可梦",
                "ws_mode": "forward",
                "ws_url": "ws://127.0.0.1:8080/minecraft/ws",
            },
            "enable_ai_chat": True,
            "ai_chat_prefix": "ai",
        },
    ],
}
_plugin44 = _FakePlugin43(_conf44, str(_mdir44))
_sm44 = _SM43()
_sm44.put("Server", True)
_ctx44 = _Ctx43()
# 运行时实例（对应 main 层 self._configs 的值）：软更新就地改写这个对象
_cfg44_run = ServerConfig.from_dict({})
_wac44 = _WAC44(
    _ctx44, _sm44, None, None, None,
    {"Server": _cfg44_run}, None, None, _pp44, _plugin44,
)

from astrbot_plugin_minecraft_queqiao.core.models_config import _to_bool as _to_bool44
from astrbot_plugin_minecraft_queqiao.core.constants import (
    DEFAULT_CONNECT_NOTIFY_FORMAT as _DCN44,
    DEFAULT_CONNECT_FAIL_NOTIFY_FORMAT as _DCNF44,
    DEFAULT_CONNECT_FAIL_NOTIFY_DELAY as _DCFND44,
    DEFAULT_QUIET_HOURS_END as _DQHE44,
    DEFAULT_QUIET_HOURS_ITEMS as _DQHI44,
    DEFAULT_QUIET_HOURS_START as _DQHS44,
    QUIET_HOURS_ITEM_KEYS as _QIK44,
)

# 直接取真实类的软配置键表：硬编码副本会与 main.py 漂移，
# 面板新加的键就可能在这条测试里「看起来能存、实际触发热重载」而测不出来
from astrbot_plugin_minecraft_queqiao.main import (
    MinecraftQueQiaoPlugin as _MQP44,
)
_plugin44.SOFT_CONFIG_KEYS = _MQP44.SOFT_CONFIG_KEYS
_plugin44._SOFT_BOOL_DEFAULTS = _MQP44._SOFT_BOOL_DEFAULTS


def _apply_soft44(server_name, fields):
    """模拟 main.py apply_soft_config：只就地写「不影响连接」的开关。"""
    cfg = _wac44.configs.get(server_name)
    if cfg is None or not isinstance(fields, dict):
        return False
    _bool_keys44 = {
        "enable_ai_chat": True,
        "enable_local_translation": False,
        "forward_chat_to_astrbot": True,
        "enable_relay_to_mc": True,
        "forward_join_leave_to_astrbot": False,
        "forward_death_to_astrbot": False,
        "forward_achievement_to_astrbot": False,
        "forward_bot_self_messages": False,
        "notify_on_connect": False,
        "notify_on_connect_fail": False,
        "quiet_hours_enabled": False,
    }
    applied = False
    for _key in _plugin44.SOFT_CONFIG_KEYS:
        if _key not in fields:
            continue
        if _key in _bool_keys44:
            setattr(cfg, _key, _to_bool44(fields.get(_key), _bool_keys44[_key]))
        elif _key == "target_sessions":
            if isinstance(fields.get(_key), list):
                cfg.target_sessions = [
                    str(x).strip() for x in fields[_key] if str(x).strip()
                ]
            elif fields.get(_key) is None:
                cfg.target_sessions = []
            else:
                continue
        elif _key == "terminal_days":
            # 互通终端加载天数（每台服务器独立）：0~30 钳制，与 main.py 同口径
            try:
                _td44 = int(str(fields.get(_key)).strip())
            except (TypeError, ValueError):
                _td44 = int(getattr(cfg, _key, 2))
            setattr(cfg, _key, max(0, min(30, _td44)))
        elif _key == "connect_fail_notify_delay":
            # 断连静默期（秒）：0~3600 钳制，与 main.py 同口径
            try:
                _fd44 = int(str(fields.get(_key)).strip())
            except (TypeError, ValueError):
                _fd44 = int(getattr(cfg, _key, _DCFND44))
            setattr(cfg, _key, max(0, min(3600, _fd44)))
        elif _key in ("quiet_hours_start", "quiet_hours_end"):
            # 免打扰时段：留空回落默认时刻，与 main.py apply_soft_config 同口径
            _qb44 = _DQHS44 if _key == "quiet_hours_start" else _DQHE44
            setattr(cfg, _key, str(fields.get(_key) or "").strip() or _qb44)
        elif _key == "quiet_hours_items":
            # 免打扰项目：只认已知 key、顺序固定；非列表不应用
            _rawq44 = fields.get(_key)
            if not isinstance(_rawq44, list):
                continue
            _selq44 = {str(x).strip() for x in _rawq44 if str(x).strip()}
            cfg.quiet_hours_items = [k for k in _QIK44 if k in _selq44]
        elif _key == "platform_names":
            # 「原始平台名=显示名」列表 → 映射，与 main.py 同口径
            _rawp44 = fields.get(_key)
            _mapped44 = {}
            if isinstance(_rawp44, list):
                for _item44 in _rawp44:
                    _k44, _sep44, _v44 = str(_item44).partition("=")
                    if _sep44 and _k44.strip() and _v44.strip():
                        _mapped44[_k44.strip()] = _v44.strip()
            cfg.platform_names = _mapped44
        elif _key == "mark_option":
            _mo44 = str(fields.get(_key) or "").strip().lower()
            if _mo44 not in ("emoji", "text", "none"):
                continue
            cfg.mark_option = _mo44
        elif _key == "mark_emoji_id":
            try:
                cfg.mark_emoji_id = int(str(fields.get(_key)).strip())
            except (TypeError, ValueError):
                cfg.mark_emoji_id = 124
        elif _key == "e33chat_image_max_edge":
            try:
                _me44 = int(str(fields.get(_key)).strip())
            except (TypeError, ValueError):
                _me44 = int(getattr(cfg, _key, 320))
            cfg.e33chat_image_max_edge = max(64, min(2048, _me44))
        else:
            setattr(cfg, _key, str(fields.get(_key) or "").strip())
        applied = True
    return applied


_plugin44.apply_soft_config = _apply_soft44

from astrbot_plugin_minecraft_queqiao.core.models_config import (
    normalize_entry as _norm44,
)
def _stored44():
    """落盘条目按运行时视图读取：配置按分组嵌套，断言仍按扁平键写。"""
    return _norm44(_plugin44.config["mc_servers"][0])

# 列表：AI 字段取条目顶层（与 server 子对象平级，main 层用整条 entry 构造
# ServerConfig），并做防御式布尔 / 字符串解析
_it44 = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]
assert _it44["enable_ai_chat"] is True and _it44["ai_chat_prefix"] == "ai", _it44
_plugin44.config["mc_servers"][0]["enable_ai_chat"] = "false"
_plugin44.config["mc_servers"][0]["ai_chat_prefix"] = None
_it44b = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]
assert _it44b["enable_ai_chat"] is False and _it44b["ai_chat_prefix"] == ""
_plugin44.config["mc_servers"][0]["enable_ai_chat"] = True
_plugin44.config["mc_servers"][0]["ai_chat_prefix"] = "ai"

_orig_json44 = _wa44.request.json


def _set_payload44(payload):
    async def _fake(default=None):
        return payload

    _wa44.request.json = _fake


# 面板改 AI 开关：写条目顶层 + 落盘 + 就地生效，且不得污染 server 子对象。
# 只改 AI 开关属「软字段」：热重载会断开全部连接并重启监控 / 内置图床，
# 代价与收益不匹配，必须免重载
_set_payload44({"index": 0, "enable_ai_chat": False, "ai_chat_prefix": "小助手"})
_resp44 = asyncio.run(_wac44.update_config_server())
assert _resp44["data"]["saved"] is True
assert _resp44["data"]["reloaded"] is False, "只改 AI 开关不得热重载"
_entry44 = _norm44(_plugin44.config["mc_servers"][0])
assert _entry44["enable_ai_chat"] is False and _entry44["ai_chat_prefix"] == "小助手"
assert "enable_ai_chat" not in _entry44["server"], "AI 字段属条目顶层，不得写进 server 子对象"
assert _entry44["server"]["server_name"] == "Server", "未传字段不得被改动"
assert _entry44["enabled"] is True and _entry44["target_sessions"] == ["default:GroupMessage:1"]
assert _plugin44.reloads == 0, "AI 开关保存不得热重载（连接与监控保持不动）"
assert _cfg44_run.enable_ai_chat is False and _cfg44_run.ai_chat_prefix == "小助手", \
    "运行时 ServerConfig 必须就地更新，否则要等下次重载才生效"
# 回读与落盘一致（面板保存后 refreshAll 会重新拉这个接口）
_it44c = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]
assert _it44c["enable_ai_chat"] is False and _it44c["ai_chat_prefix"] == "小助手"

# 前缀置空 = 不触发 AI（合法路径，main 层据此不再走 AI 分支）
_set_payload44({"index": 0, "ai_chat_prefix": "   "})
asyncio.run(_wac44.update_config_server())
assert _stored44()["ai_chat_prefix"] == "", "空白前缀需 strip 成空串"
assert _cfg44_run.ai_chat_prefix == "" and _plugin44.reloads == 0, "运行时前缀同样需 strip"
# 字符串布尔写回（表单 / WebUI 可能传字符串）
_set_payload44({"index": 0, "enable_ai_chat": "true"})
asyncio.run(_wac44.update_config_server())
assert _stored44()["enable_ai_chat"] is True
assert _cfg44_run.enable_ai_chat is True and _plugin44.reloads == 0

# ---- 消息转发（conf 的 message 子对象）：面板「功能设置」读写 ----
# 列表接口回显 message 子对象，缺省值回落 schema 默认（面板首次打开即真实值）
_it44d = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]
_m44 = _it44d["message"]
assert _m44["forward_chat_to_astrbot"] is True
assert _m44["forward_chat_prefix"] == "", "面板缺省应回显空前缀"
assert _m44["forward_chat_format"] == "[{display_name}]{player}: {message}"
assert _m44["forward_join_leave_to_astrbot"] is False
assert _m44["forward_death_to_astrbot"] is False
assert _m44["forward_achievement_to_astrbot"] is False
assert _m44["auto_forward_prefix"] == ""
assert _it44d["target_sessions"] == ["default:GroupMessage:1"]

# 面板保存消息转发 + 目标会话：写 message 子对象 / 顶层 target_sessions +
# 落盘 + 就地生效（全属软字段，不得热重载）
_set_payload44({
    "index": 0,
    "message": {
        "forward_chat_to_astrbot": False,
        "forward_chat_prefix": "*",
        "forward_chat_format": "<{player}> {message}",
        "forward_join_leave_to_astrbot": True,
        "forward_death_to_astrbot": True,
        "forward_achievement_to_astrbot": True,
        "auto_forward_prefix": "!",
    },
    "target_sessions": ["umo:GroupMessage:9", "umo:GroupMessage:2"],
})
_resp44d = asyncio.run(_wac44.update_config_server())
assert _resp44d["data"]["saved"] is True
assert _resp44d["data"]["reloaded"] is False, "消息转发 / 目标会话属软字段，不得热重载"
_entry44m = _norm44(_plugin44.config["mc_servers"][0])
assert _entry44m["message"]["forward_chat_to_astrbot"] is False
assert _entry44m["message"]["forward_chat_format"] == "<{player}> {message}"
assert _entry44m["message"]["forward_join_leave_to_astrbot"] is True
assert _entry44m["message"]["forward_death_to_astrbot"] is True
assert _entry44m["message"]["forward_achievement_to_astrbot"] is True
assert _entry44m["message"]["auto_forward_prefix"] == "!"
assert _entry44m["message"]["forward_chat_prefix"] == "*", "游戏→群前缀应落盘"
assert _entry44m["target_sessions"] == ["umo:GroupMessage:9", "umo:GroupMessage:2"]
assert _plugin44.reloads == 0, "转发保存不得热重载（连接与监控保持不动）"
assert _cfg44_run.forward_chat_to_astrbot is False
assert _cfg44_run.forward_chat_format == "<{player}> {message}"
assert _cfg44_run.forward_join_leave_to_astrbot is True
assert _cfg44_run.forward_death_to_astrbot is True
assert _cfg44_run.forward_achievement_to_astrbot is True
assert _cfg44_run.auto_forward_prefix == "!"
assert _cfg44_run.forward_chat_prefix == "*", "游戏→群前缀应就地生效"
assert _cfg44_run.target_sessions == ["umo:GroupMessage:9", "umo:GroupMessage:2"], \
    "运行时 ServerConfig 必须就地更新，否则要等下次重载才生效"
# 字符串布尔兼容（表单 / WebUI 可能传字符串）
_set_payload44({"index": 0, "message": {"forward_chat_to_astrbot": "true"}})
asyncio.run(_wac44.update_config_server())
_entry44m2 = _norm44(_plugin44.config["mc_servers"][0])
assert _entry44m2["message"]["forward_chat_to_astrbot"] is True
assert _entry44m2["message"]["forward_chat_format"] == "<{player}> {message}", \
    "message 子对象漏传键不得清空既有值（合并语义）"
assert _entry44m2["message"]["auto_forward_prefix"] == "!"
assert _cfg44_run.forward_chat_to_astrbot is True and _plugin44.reloads == 0
# 本地翻译开关（message 子对象）：与转发开关同属软字段，开 / 关都要落盘
_set_payload44({"index": 0, "message": {"enable_local_translation": True}})
asyncio.run(_wac44.update_config_server())
_entry44n = _norm44(_plugin44.config["mc_servers"][0])
assert _entry44n["message"]["enable_local_translation"] is True, "本地翻译开启必须落盘"
assert _cfg44_run.enable_local_translation is True, "运行时 ServerConfig 必须就地更新"
assert _plugin44.reloads == 0, "本地翻译属软字段，不得热重载"
_set_payload44({"index": 0, "message": {"enable_local_translation": False}})
asyncio.run(_wac44.update_config_server())
assert _stored44()["message"]["enable_local_translation"] is False, \
    "本地翻译关闭同样必须落盘（false 不得被过滤）"
assert _cfg44_run.enable_local_translation is False
assert _plugin44.reloads == 0
# 回读与落盘一致（面板保存后 refreshAll 会重新拉这个接口）
_it44e = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]
assert _it44e["message"]["forward_chat_format"] == "<{player}> {message}"
assert _it44e["message"]["auto_forward_prefix"] == "!"
assert _it44e["target_sessions"] == ["umo:GroupMessage:9", "umo:GroupMessage:2"]
# 本地翻译开关回显：面板保存后必须原样返回，否则前端把复选框重置为取消
assert _it44e["message"]["enable_local_translation"] is False

# 「转发渠道」多选框 + prefix 分组前缀：面板保存后必须真正落盘。
# 此前后端根本没读 payload.prefix，三个前缀改完保存又被旧值覆盖回去
_set_payload44({
    "index": 0,
    "enabled_directions": ["group_to_game", "game_to_ai"],
    "prefix": {"group_to_game": "#g", "game_to_group": "#c", "game_to_ai": "#a"},
})
_resp44p = asyncio.run(_wac44.update_config_server())
assert _resp44p["data"]["saved"] is True
assert _resp44p["data"]["reloaded"] is False, "前缀 / 方向开关属软字段，不得热重载"
_stored44p = _stored44()
assert _stored44p["prefix"]["group_to_game"] == "#g", "群→游戏前缀必须落盘"
assert _stored44p["prefix"]["game_to_group"] == "#c", "游戏→群前缀必须落盘"
assert _stored44p["prefix"]["game_to_ai"] == "#a", "游戏→AI 前缀必须落盘"
assert _stored44p["prefix"]["enabled_directions"] == ["group_to_game", "game_to_ai"], \
    "转发渠道多选框必须按已知方向顺序落盘"
# 落盘的原始形态（未 normalize）里不能再有这三个独立布尔：
# 否则配置页会同时显示多选框和旧开关，改一处另一处仍是旧值
_raw44p = _plugin44.config["mc_servers"][0]
assert "enable_relay_to_mc" not in _raw44p.get("message", {}), \
    "方向开关已折进多选框，不得再残留独立布尔"
assert "forward_chat_to_astrbot" not in _raw44p.get("message", {})
assert "enable_ai_chat" not in _raw44p, "AI 开关已并入多选框，不得再残留"
assert "enable_group_to_game" not in _raw44p.get("prefix", {})
# 运行时同步：游戏→群方向被取消勾选，AI 方向保留
assert _cfg44_run.enable_relay_to_mc is True
assert _cfg44_run.forward_chat_to_astrbot is False, "取消勾选的方向必须即时静音"
assert _cfg44_run.enable_ai_chat is True
assert _cfg44_run.auto_forward_prefix == "#g" and _cfg44_run.forward_chat_prefix == "#c"
assert _cfg44_run.ai_chat_prefix == "#a"
assert _plugin44.reloads == 0
# 回读与落盘一致（否则面板刷新后又被旧值「变回来」）
_it44p = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]
assert _it44p["enabled_directions"] == ["group_to_game", "game_to_ai"]
assert _it44p["message"]["auto_forward_prefix"] == "#g"
assert _it44p["message"]["forward_chat_prefix"] == "#c"
assert _it44p["ai_chat_prefix"] == "#a"
# 三个方向全取消 = 三条链路全静音
_set_payload44({"index": 0, "enabled_directions": []})
asyncio.run(_wac44.update_config_server())
assert _stored44()["prefix"]["enabled_directions"] == []
assert _cfg44_run.enable_relay_to_mc is False
assert _cfg44_run.forward_chat_to_astrbot is False
assert _cfg44_run.enable_ai_chat is False
# 脏方向名只保留已知项
_set_payload44({"index": 0, "enabled_directions": ["game_to_ai", "bogus", 123]})
asyncio.run(_wac44.update_config_server())
assert _stored44()["prefix"]["enabled_directions"] == ["game_to_ai"]
# 恢复默认：三个方向全开，避免影响后续断言
_set_payload44({"index": 0, "enabled_directions": [
    "group_to_game", "game_to_group", "game_to_ai"]})
asyncio.run(_wac44.update_config_server())
assert _cfg44_run.enable_relay_to_mc and _cfg44_run.forward_chat_to_astrbot \
    and _cfg44_run.enable_ai_chat

# ---- 消息格式 / 图片 分组新增到面板的字段：回显 + 保存 + 就地生效 ----
# 这些键此前只能改配置文件（面板根本没有控件），是「web 少一个可配置模板」的根因
_m44f = _it44d["message"]
assert _m44f["broadcast_format"] == _DBF4, _m44f
assert _m44f["platform_names"] == ["aiocqhttp=QQ"], _m44f
assert _m44f["broadcast_color"] == "white"
assert _m44f["mark_option"] == "emoji"
assert _m44f["mark_emoji_id"] == 124
assert _m44f["chatimage_name"] == "图片"
assert _m44f["forward_bot_self_messages"] is False
assert _m44f["mc_image_mode"] == "chatimage"
assert _m44f["e33chat_media_dir"] == ""
assert _m44f["e33chat_image_max_edge"] == 320

_set_payload44({
    "index": 0,
    "message": {
        "broadcast_format": "<{sender}> {message}",
        "platform_names": ["aiocqhttp=QQ", " telegram = 电报 ", "", "bad-entry"],
        "broadcast_color": " aqua ",
        "mark_option": "text",
        "mark_emoji_id": 76,
        "chatimage_name": "图",
        "forward_bot_self_messages": True,
        "mc_image_mode": "e33chat",
        "e33chat_media_dir": " D:/mc/e33chat-media ",
        "e33chat_image_max_edge": 5000,
    },
})
_resp44f = asyncio.run(_wac44.update_config_server())
assert _resp44f["data"]["saved"] is True
assert _resp44f["data"]["reloaded"] is False, "格式 / 图片属软字段，不得热重载"
_stored44f = _norm44(_plugin44.config["mc_servers"][0])["message"]
assert _stored44f["broadcast_format"] == "<{sender}> {message}"
# 非法条目（空行 / 无分隔符）丢弃，键值两侧空白去掉
assert _stored44f["platform_names"] == ["aiocqhttp=QQ", "telegram=电报"], (
    _stored44f["platform_names"])
assert _stored44f["broadcast_color"] == "aqua"
assert _stored44f["mark_option"] == "text"
assert _stored44f["mark_emoji_id"] == 76
assert _stored44f["chatimage_name"] == "图"
assert _stored44f["forward_bot_self_messages"] is True
assert _stored44f["mc_image_mode"] == "e33chat"
assert _stored44f["e33chat_media_dir"] == "D:/mc/e33chat-media"
assert _stored44f["e33chat_image_max_edge"] == 2048, "越界边长必须钳制到上限"
# 运行时就地生效（不重新加载）
assert _cfg44_run.broadcast_format == "<{sender}> {message}"
assert _cfg44_run.platform_names["telegram"] == "电报"
assert _cfg44_run.broadcast_color == "aqua"
assert _cfg44_run.mark_option == "text"
assert _cfg44_run.mark_emoji_id == 76
assert _cfg44_run.chatimage_name == "图"
assert _cfg44_run.forward_bot_self_messages is True
assert _cfg44_run.mc_image_mode == "e33chat"
assert _cfg44_run.e33chat_media_dir == "D:/mc/e33chat-media"
assert _cfg44_run.e33chat_image_max_edge == 2048
assert _plugin44.reloads == 0
# 非法 mark_option 回落 emoji（面板 select 只给三个合法值，防脏提交）
_set_payload44({"index": 0, "message": {"mark_option": "bogus"}})
asyncio.run(_wac44.update_config_server())
assert _norm44(_plugin44.config["mc_servers"][0])["message"]["mark_option"] == "emoji"
assert _cfg44_run.mark_option == "emoji"
# 回读一致（面板刷新后不得变回旧值）
_m44fr = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]["message"]
assert _m44fr["broadcast_format"] == "<{sender}> {message}"
assert _m44fr["mc_image_mode"] == "e33chat"
assert _m44fr["e33chat_image_max_edge"] == 2048

# 服务器连通通知（条目顶层，与 enable_ai_chat 平级）：列表默认关闭 + 文案回落默认
assert _it44d["notify_on_connect"] is False
assert _it44d["notify_on_connect_format"] == _DCN44, _it44d
assert _it44d["notify_on_connect_fail"] is False
assert _it44d["notify_on_connect_fail_format"] == _DCNF44, _it44d
# 保存开关 + 自定义文案 → 落盘 + 运行时就地生效，且不得热重载
_set_payload44({"index": 0, "notify_on_connect": "true",
                "notify_on_connect_format": "  {display_name} 已启动  "})
_resp44n = asyncio.run(_wac44.update_config_server())
assert _resp44n["data"]["saved"] is True
assert _resp44n["data"]["reloaded"] is False, "连通通知属软字段，不得热重载"
_entry44n = _norm44(_plugin44.config["mc_servers"][0])
assert _entry44n["notify_on_connect"] is True
assert _entry44n["notify_on_connect_format"] == "{display_name} 已启动", \
    "文案需 strip 后落盘"
assert _cfg44_run.notify_on_connect is True
assert _cfg44_run.notify_on_connect_format == "{display_name} 已启动", \
    "运行时 ServerConfig 必须就地更新"
assert _plugin44.reloads == 0
# 回读与落盘一致
_it44n = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]
assert _it44n["notify_on_connect"] is True
assert _it44n["notify_on_connect_format"] == "{display_name} 已启动"
# 关闭同样落盘（false 不得被过滤）
_set_payload44({"index": 0, "notify_on_connect": False})
asyncio.run(_wac44.update_config_server())
assert _stored44()["notify_on_connect"] is False
assert _cfg44_run.notify_on_connect is False and _plugin44.reloads == 0

# 连接失败通知（条目顶层独立开关 + 文案）：同属软字段，开 / 关都落盘且不重载
_set_payload44({"index": 0, "notify_on_connect_fail": True,
                "notify_on_connect_fail_format": " {display_name} 连接失败 "})
_resp44f = asyncio.run(_wac44.update_config_server())
assert _resp44f["data"]["saved"] is True
assert _resp44f["data"]["reloaded"] is False, "连接失败通知属软字段，不得热重载"
_entry44f = _norm44(_plugin44.config["mc_servers"][0])
assert _entry44f["notify_on_connect_fail"] is True
assert _entry44f["notify_on_connect_fail_format"] == "{display_name} 连接失败"
assert _cfg44_run.notify_on_connect_fail is True
assert _cfg44_run.notify_on_connect_fail_format == "{display_name} 连接失败"
assert _plugin44.reloads == 0
_it44f = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]
assert _it44f["notify_on_connect_fail"] is True
assert _it44f["notify_on_connect_fail_format"] == "{display_name} 连接失败"
# 断连静默期（条目顶层整数秒）：列表缺省回显 60，保存后落盘 + 就地生效 + 钳制
assert _it44d["connect_fail_notify_delay"] == _DCFND44, _it44d
_set_payload44({"index": 0, "connect_fail_notify_delay": "90"})
_resp44d = asyncio.run(_wac44.update_config_server())
assert _resp44d["data"]["saved"] is True and _resp44d["data"]["reloaded"] is False, \
    "断连静默期属软字段，不得热重载"
assert _stored44()["connect_fail_notify_delay"] == 90
assert _cfg44_run.connect_fail_notify_delay == 90, "运行时 ServerConfig 必须就地更新"
_it44g = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]
assert _it44g["connect_fail_notify_delay"] == 90, _it44g
# 越界钳制到 0~3600；漏传不清空
_set_payload44({"index": 0, "connect_fail_notify_delay": 99999})
asyncio.run(_wac44.update_config_server())
assert _stored44()["connect_fail_notify_delay"] == 3600
assert _cfg44_run.connect_fail_notify_delay == 3600
_set_payload44({"index": 0, "connect_fail_notify_delay": -10})
asyncio.run(_wac44.update_config_server())
assert _stored44()["connect_fail_notify_delay"] == 0
assert _cfg44_run.connect_fail_notify_delay == 0
_set_payload44({"index": 0, "enable_ai_chat": True})
asyncio.run(_wac44.update_config_server())
assert _stored44()["connect_fail_notify_delay"] == 0, \
    "漏传该字段不得清空"
assert _cfg44_run.connect_fail_notify_delay == 0
# 状态探测地址（条目顶层字符串）：留空回显空串，保存后落盘 + 就地生效 + 不清空
assert _it44d["slp_address"] == "", _it44d
_set_payload44({"index": 0, "slp_address": " 127.0.0.1:25565 "})
_resp44s = asyncio.run(_wac44.update_config_server())
assert _resp44s["data"]["saved"] is True and _resp44s["data"]["reloaded"] is False, \
    "状态探测地址属软字段，不得热重载"
assert _stored44()["slp_address"] == "127.0.0.1:25565"
assert _cfg44_run.slp_address == "127.0.0.1:25565", "运行时 ServerConfig 必须就地更新"
_it44s = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]
assert _it44s["slp_address"] == "127.0.0.1:25565", _it44s
_set_payload44({"index": 0, "enable_ai_chat": True})
asyncio.run(_wac44.update_config_server())
assert _stored44()["slp_address"] == "127.0.0.1:25565", \
    "漏传该字段不得清空"
assert _cfg44_run.slp_address == "127.0.0.1:25565"
assert _plugin44.reloads == 0, "全程不得热重载"
# 复位成默认 60，避免影响后续断言
_set_payload44({"index": 0, "connect_fail_notify_delay": _DCFND44})
asyncio.run(_wac44.update_config_server())
assert _cfg44_run.connect_fail_notify_delay == _DCFND44

# 免打扰（条目顶层：开关 + 时段 + 项目多选）：软字段，保存即生效
_it44q = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]
assert _it44q["quiet_hours_enabled"] is False, "免打扰默认关闭"
assert _it44q["quiet_hours_start"] == _DQHS44 and _it44q["quiet_hours_end"] == _DQHE44
assert _it44q["quiet_hours_items"] == list(_DQHI44), _it44q["quiet_hours_items"]
_set_payload44({
    "index": 0,
    "quiet_hours_enabled": True,
    "quiet_hours_start": " 22:30 ",
    "quiet_hours_end": "07:15",
    "quiet_hours_items": ["death", "connect_fail", "unknown_key", "death"],
})
_resp44q = asyncio.run(_wac44.update_config_server())
assert _resp44q["data"]["saved"] is True
assert _resp44q["data"]["reloaded"] is False, "免打扰属软字段，不得热重载"
_entry44q = _norm44(_plugin44.config["mc_servers"][0])
assert _entry44q["quiet_hours_enabled"] is True
assert _entry44q["quiet_hours_start"] == "22:30", "时段需 strip"
assert _entry44q["quiet_hours_items"] == ["death", "connect_fail"], \
    "只保留已知 key、去重并按固定顺序"
assert "quiet_hours_enabled" not in _entry44q["server"], "免打扰属条目顶层"
assert _cfg44_run.quiet_hours_enabled is True, "运行时 ServerConfig 必须就地更新"
assert _cfg44_run.quiet_hours_items == ["death", "connect_fail"]
_it44q2 = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]
assert _it44q2["quiet_hours_start"] == "22:30"
assert _it44q2["quiet_hours_items"] == ["death", "connect_fail"]
# 时段留空回落默认，避免运行期出现「静默期永不生效」
_set_payload44({"index": 0, "quiet_hours_start": "", "quiet_hours_end": "  "})
asyncio.run(_wac44.update_config_server())
assert _stored44()["quiet_hours_start"] == _DQHS44
assert _cfg44_run.quiet_hours_end == _DQHE44
# 漏传不覆盖（合并语义）
_set_payload44({"index": 0, "ai_chat_prefix": "ai"})
asyncio.run(_wac44.update_config_server())
assert _stored44()["quiet_hours_enabled"] is True, \
    "漏传免打扰开关不得清空"
assert _plugin44.reloads == 0, "免打扰全程不得热重载"
# 复位，避免影响后续断言
_set_payload44({"index": 0, "quiet_hours_enabled": False,
                "quiet_hours_start": _DQHS44, "quiet_hours_end": _DQHE44})
asyncio.run(_wac44.update_config_server())
assert _cfg44_run.quiet_hours_enabled is False

# 连接类字段（display_name / ws_url / enabled 等）仍走完整热重载
_set_payload44({"index": 0, "enable_ai_chat": True, "display_name": "新名字"})
_resp44b = asyncio.run(_wac44.update_config_server())
assert _resp44b["data"]["reloaded"] is True, "带连接类字段必须热重载"
assert _plugin44.reloads == 1
# 运行时未命中（未启用的服务器 / 无实例）时回落热重载，保证配置与运行态一致
_prev_configs44 = _wac44.configs
_wac44.configs = {}
_set_payload44({"index": 0, "enable_ai_chat": False})
_resp44c = asyncio.run(_wac44.update_config_server())
assert _resp44c["data"]["reloaded"] is True and _plugin44.reloads == 2
_wac44.configs = _prev_configs44

# ---- 互通终端加载天数（conf 条目顶层，每台服务器独立）----
# 列表接口回显：未配置时回落默认 2（面板打开即真实生效值）
_it44f = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]
assert _it44f["terminal_days"] == 2, "未配置 terminal_days 应回落默认 2"
# 保存：显式提交 + 落盘 + 就地生效（软字段，不得热重载）
_set_payload44({"index": 0, "terminal_days": 5})
_resp44t = asyncio.run(_wac44.update_config_server())
assert _resp44t["data"]["saved"] is True
assert _resp44t["data"]["reloaded"] is False, "terminal_days 属软字段，不得热重载"
assert _stored44()["terminal_days"] == 5, "需落盘到条目顶层"
assert _cfg44_run.terminal_days == 5, "运行时 ServerConfig 必须就地更新"
# 钳制：0~30 硬边界 + 字符串整数兼容（表单 / WebUI 可能传字符串）
_set_payload44({"index": 0, "terminal_days": 99})
asyncio.run(_wac44.update_config_server())
assert _stored44()["terminal_days"] == 30, "超过上限需钳制"
assert _cfg44_run.terminal_days == 30 and _plugin44.reloads == 2
_set_payload44({"index": 0, "terminal_days": -3})
asyncio.run(_wac44.update_config_server())
assert _stored44()["terminal_days"] == 0, "低于下限需钳制"
assert _cfg44_run.terminal_days == 0
_set_payload44({"index": 0, "terminal_days": "7"})
asyncio.run(_wac44.update_config_server())
assert _stored44()["terminal_days"] == 7
assert _cfg44_run.terminal_days == 7
# 漏传不覆盖（合并语义）
_set_payload44({"index": 0, "ai_chat_prefix": "x"})
asyncio.run(_wac44.update_config_server())
assert _stored44()["terminal_days"] == 7, "漏传不得清空既有值"
# 回读与落盘一致（面板保存后 refreshAll 会重新拉这个接口）
_it44t = asyncio.run(_wac44.get_config_servers())["data"]["servers"][0]
assert _it44t["terminal_days"] == 7
assert _plugin44.reloads == 2, "terminal_days 全程不得触发热重载"


def _post_prefs44(payload):
    async def _fake(default=None):
        return payload

    _wa44.request.json = _fake
    return asyncio.run(_wac44.set_panel_prefs())


# 面板偏好：自动刷新间隔 10~3600 钳制（与前端 setupAutoRefresh 口径一致）
assert _post_prefs44({"auto_refresh_interval": 30})["data"]["prefs"]["auto_refresh_interval"] == 30
assert _post_prefs44({"auto_refresh_interval": 1})["data"]["prefs"]["auto_refresh_interval"] == 10
assert _post_prefs44({"auto_refresh_interval": 99999})["data"]["prefs"]["auto_refresh_interval"] == 3600
assert _post_prefs44({"auto_refresh_interval": "45"})["data"]["prefs"]["auto_refresh_interval"] == 45
assert _post_prefs44({"auto_refresh_interval": "abc"})["status_code"] == 400
assert _post_prefs44({"auto_refresh_interval": True})["status_code"] == 400, "布尔不是合法秒数"
# 折叠状态：布尔与字符串 true/false，其余拒绝
assert _post_prefs44({"settings_collapsed": True})["data"]["prefs"]["settings_collapsed"] is True
assert _post_prefs44({"settings_collapsed": "false"})["data"]["prefs"]["settings_collapsed"] is False
assert _post_prefs44({"settings_collapsed": "yes"})["status_code"] == 400
# 合并写入（前端「保存并生效」一次提交偏好 + 折叠状态）
_prefs44 = _post_prefs44(
    {"auto_refresh_interval": 60, "terminal_days": 3, "settings_collapsed": True}
)["data"]["prefs"]
assert _prefs44["auto_refresh_interval"] == 60 and _prefs44["terminal_days"] == 3
assert _prefs44["settings_collapsed"] is True
# 落盘重启可读（权威数据在后端，不依赖 localStorage）
assert _PP44(_mdir44).get("auto_refresh_interval") == 60
assert _PP44(_mdir44).get("settings_collapsed") is True
_wa44.request.json = _orig_json44

# 前端静态守卫：监控/总设置弹窗不再持有已迁出的控件，设置面板与前端方法必须存在
_web44 = _pl44.Path(__file__).resolve().parent / "views" / "dashboard"
_html44 = (_web44 / "index.html").read_text(encoding="utf-8")
_js44 = (_web44 / "app.js").read_text(encoding="utf-8")
_css44 = (_web44 / "style.css").read_text(encoding="utf-8")
for _need44 in ('id="settings-panel"', 'id="st-ai-enabled"', 'id="st-ai-prefix"',
                'id="st-fwd-chat"', 'id="st-fwd-chat-format"', 'id="st-fwd-joinleave"',
                'id="st-fwd-death"', 'id="st-fwd-achievement"', 'id="st-fwd-image"',
                'id="st-fwd-image-to-mc"', 'id="st-fwd-image-from-mc"',
                'id="st-fwd-mc-image-mode"', 'id="st-fwd-chatimage-name"',
                'id="st-fwd-e33chat-media-dir"', 'id="st-fwd-e33chat-image-max-edge"',
                'id="st-fwd-broadcast-format"', 'id="st-fwd-platform-names"',
                'id="st-fwd-broadcast-color"', 'id="st-fwd-mark-option"',
                'id="st-fwd-mark-emoji-id"', 'id="st-fwd-bot-self"',
                'id="st-fwd-prefix"',
                'id="st-fwd-sessions"',
                'id="auto-refresh-interval"', 'id="st-terminal-days"', 'id="settings-save"',
                'id="settings-toggle"'):
    assert _need44 in _html44, f"设置面板缺少 {_need44}"
assert 'id="tab-image-bed"' in _html44 and 'id="btn-config-view"' in _html44, (
    "顶部标签栏保留图床入口，配置管理入口为「⚙️ 设置」旁的按钮"
)
assert 'id="tab-config-view"' not in _html44, "配置管理不应再占标签栏，改由顶部按钮进入"
assert 'id="btn-open-config-view"' not in _html44, "右上角「📝 配置」按钮应已移除，配置入口改「⚙️ 设置」旁的「⚙️ 配置管理」按钮"
assert 'id="ms-auto-refresh"' not in _html44, "自动刷新间隔应迁出监控设置弹窗"
assert 'id="settings-modal"' not in _html44, "总设置弹窗只剩刷新间隔一项，已合并到顶部输入框"
assert 'id="btn-config-link"' not in _html44, "总设置入口应随弹窗一并移除"
assert 'applyRefreshIntervalInput' in _js44, "顶部刷新间隔输入框需要提交方法"
assert 'id="ms-terminal-days"' not in _html44, "互通终端加载天数应迁出监控设置弹窗"
for _need44 in ("renderSettingsPanel", "saveSettingsPanel", "bindSettingsActions",
                "setSettingsCollapsed"):
    assert _need44 in _js44, f"前端缺少 {_need44}"
assert "ms-auto-refresh" not in _js44 and "ms-terminal-days" not in _js44, (
    "监控设置不应再读写已迁出的控件"
)
assert "settings_collapsed" in _js44 and "auto_refresh_interval" in _js44
assert "forward_chat_to_astrbot" in _js44 and "target_sessions" in _js44, (
    "前端必须读写消息转发字段（message 子对象）"
)
assert "forward_image_to_mc" in _js44 and "forward_image_from_mc" in _js44, (
    "前端必须读写双向图片转发字段（转发图片总开关同时控制两个方向）"
)
assert "terminalDaysFor" in _js44, "前端必须按当前服务器读取 terminal_days"
assert "queqiao_terminal_days" not in _js44, "terminal_days 已迁 conf，不得再写 localStorage"
assert ".settings-panel" in _css44, "缺少设置面板样式"
# 配置视图守卫：独立 config 页已移除，完整配置管理收进 dashboard
# 顶部「⚙️ 设置」旁「⚙️ 配置管理」按钮三态循环进入的内嵌面板：
# ① 进入当前页面的表单配置（复用主页面 settings-* UI，只渲染对应部分）
# ② 全部 JSON（新 UI） ③ 返回进入前视图；保存后刷新联动
_cvjs44 = (_web44 / "config-view.js").read_text(encoding="utf-8")
for _need44 in ('id="config-view"', 'id="btn-json-toggle"',
                'id="btn-save"', 'id="cfg-json-text"'):
    assert _need44 in _html44, f"配置视图缺少 {_need44}"
assert 'id="cfg-nav"' not in _html44, "侧边分区导航已移除（表单按进入前视图只渲染对应部分）"
for _need44 in ("config/full", "config/save", "buildViewForm", "switchMode",
                "settings-row", "currentView",
                "queqiao:config-saved", "queqiao:config-view-open",
                "queqiao:config-toggle-json", "queqiao:config-view-return"):
    assert _need44 in _cvjs44, f"config-view.js 缺少 {_need44}"
assert "btn-config-view" in _js44 and "CONFIG_VIEW" in _js44, (
    "dashboard app.js 必须接管配置管理按钮的视图切换（activateServerTab）"
)
assert "_configReturnView" in _js44, "app.js 必须记录进入配置视图前的视图以三态返回"
assert "queqiao:config-saved" in _js44, "dashboard app.js 必须监听配置保存事件刷新面板"
assert "queqiao:config-view-open" in _js44, "dashboard app.js 必须派发配置视图打开事件"
assert "queqiao:config-toggle-json" in _js44, (
    "dashboard app.js 必须在配置表单态再点按钮时派发 JSON 切换事件"
)
assert "queqiao:config-view-return" in _js44, (
    "dashboard app.js 必须监听配置视图返回事件以回到进入前的视图"
)
assert 'id="btn-close-config-view"' not in _html44, "内嵌面板无需「返回监控」按钮，由标签切换离开"
assert ".config-view" in _css44, "缺少配置视图内嵌面板样式"
assert (_web44.parent / "config").exists() is False, "独立 config 页面目录应已移除"
# 配置 schema 守卫：terminal_days 用 JSON Schema 标准类型 integer 定义
# （_conf_schema.json），服务器模板渲染时必须与 int 同等对待
_cfgschema44 = json.loads(
    (_pl44.Path(__file__).resolve().parent / "_conf_schema.json").read_text(encoding="utf-8")
)
assert _cfgschema44["mc_servers"]["templates"]["server"]["items"][
    "terminal_days"
]["type"] == "int", "terminal_days 在 schema 中应是 int（AstrBot 只认 int）"
print("OK  AI 字段条目顶层读写(不污染 server 子对象) / 前缀置空与字符串布尔 / "
      "消息转发 message 子对象读写·漏传合并·运行时就地生效 / 目标会话软更新 / "
      "自动刷新间隔与折叠状态钳制·合并·落盘 / 监控弹窗控件迁移与前端静态守卫")


print("\n=== 29. 图床面板（路由 / 局部生效不重连 / 条目 CRUD / 内置运行态 / 状态视图） ===")
import shutil as _sh29
import pathlib as _pl29
from astrbot_plugin_minecraft_queqiao.services.web_api import WebApiController as _WAC29
from astrbot_plugin_minecraft_queqiao.services.image_bed import (
    BuiltinHttpUploader as _BH29,
    ImageBedUploaderGroup as _IBG29,
)
import astrbot_plugin_minecraft_queqiao.services.web_api as _wa29

class _Host29Stub:
    """内置服务生命周期桩：不真开端口，记录 start/stop 调用。"""
    def __init__(self, base_url=""):
        self.base_url = base_url
        self.started = None
    @property
    def enabled(self):
        return bool(self.base_url)
    async def start(self, host, port):
        self.started = (host, port)
    async def stop(self):
        pass

class _FakeConfig29(dict):
    def __init__(self, conf):
        super().__init__(conf)
        self.saves = []
    async def save_config_async(self, replace_config=None, **kwargs):
        self.saves.append(_copy43.deepcopy(replace_config))
        if replace_config:
            self.update(replace_config)
        return True

class _FakePlugin29:
    """插件桩：reload_config 与 apply_image_bed_config 各自计数。"""
    def __init__(self, conf, data_dir):
        self.config = _FakeConfig29(conf)
        self._data_dir = data_dir
        self.reloads = 0
        self.image_bed_applys = 0
    async def reload_config(self):
        self.reloads += 1
    async def apply_image_bed_config(self):
        self.image_bed_applys += 1

class _FakeImageBed29:
    """图床分组桩：upload 返回可注入结果，builtin_status 返回固定列表。"""
    def __init__(self, upload_result=("https://img.example/x.png", ""),
                 status_text="内置服务=开(本机)", service_names="本机, catbox",
                 uploaders=("本机", "catbox"), builtin=()):
        self._upload_result = upload_result
        self.status_text = status_text
        self.service_names = service_names
        self.uploaders = list(uploaders)
        self.enabled = True
        self._builtin = builtin
        self.upload_calls = 0
        self.stop_calls = 0
    async def upload(self, data):
        self.upload_calls += 1
        return self._upload_result
    async def stop_builtin(self):
        self.stop_calls += 1
    def builtin_status(self):
        return list(self._builtin)

class _SM29:
    def __init__(self):
        self._inst = {}
    def get(self, name):
        return self._inst.get(name)

class _Ctx29:
    def __init__(self):
        self.routes = []
    def register_web_api(self, path, handler, methods, desc):
        self.routes.append((path, handler, methods, desc))

_tmp29 = _pl29.Path(tempfile.mkdtemp(prefix="queqiao_ibed29_"))
_conf29 = {
    "image_upload": {
        "enabled": True,
        "timeout": "45",
        "services": [
            {"__template_key": "builtin_http", "enabled": True, "name": "本机",
             "host": "0.0.0.0", "port": 8765, "base_url": "http://1.2.3.4:8765"},
            {"__template_key": "custom", "enabled": True, "name": "catbox",
             "upload_url": "https://catbox.moe/user/api.php", "token": "",
             "response": "text", "file_field": "file", "headers": "", "form_fields": ""},
            {"__template_key": "custom", "enabled": True, "name": "坏条目",
             "upload_url": "not-a-url", "token": "", "response": "text",
             "file_field": "file", "headers": "", "form_fields": ""},
        ],
    },
    "mc_servers": [
        {"__template_key": "server", "enabled": True, "target_sessions": [],
         "server": {"server_name": "MC", "display_name": "", "ws_mode": "forward",
                    "ws_url": "ws://127.0.0.1:8080/minecraft/ws", "reverse_port": 8080}},
        {"__template_key": "server", "enabled": False, "target_sessions": [],
         "server": {"server_name": "MC2", "display_name": "", "ws_mode": "reverse",
                    "reverse_port": "8180"}},
    ],
}
_mc_before29 = _copy43.deepcopy(_conf29["mc_servers"])
_ibed_before29 = _copy43.deepcopy(_conf29["image_upload"]["services"])
_plugin29 = _FakePlugin29(_conf29, str(_tmp29))
_imagebed29 = _FakeImageBed29(
    builtin=[{"name": "本机", "host": "0.0.0.0", "port": 8765,
              "base_url": "http://1.2.3.4:8765", "running": True}],
)
_ctx29 = _Ctx29()
_wac29 = _WAC29(
    _ctx29, _SM29(), None, _imagebed29, None,
    {"MC": ServerConfig.from_dict({})}, None, None, None, _plugin29,
)
_wac29.register_routes()
_rp29 = [r[0] for r in _ctx29.routes]
for _p29 in (
    "/astrbot_plugin_minecraft_queqiao/image_bed/status",
    "/astrbot_plugin_minecraft_queqiao/image_bed/test",
    "/astrbot_plugin_minecraft_queqiao/image_bed/switch",
    "/astrbot_plugin_minecraft_queqiao/config/image_bed",
    "/astrbot_plugin_minecraft_queqiao/config/image_bed/create",
    "/astrbot_plugin_minecraft_queqiao/config/image_bed/update",
    "/astrbot_plugin_minecraft_queqiao/config/image_bed/delete",
    "/astrbot_plugin_minecraft_queqiao/config/image_bed/move",
):
    assert _p29 in _rp29, f"缺少图床路由 {_p29}"

# (a) 状态视图：既有 4 字段保留，新增 timeout/items/builtin_running
_res29 = asyncio.run(_wac29.get_image_bed_status())
for _old29 in ("enabled", "status_text", "service_names", "uploaders_count"):
    assert _old29 in _res29["data"], f"状态响应缺失既有字段 {_old29}"
assert _res29["data"]["timeout"] == 45, "timeout 应为 image_upload.timeout（字符串也应收敛为整数）"
assert _res29["data"]["builtin_running"][0]["running"] is True
_items29 = _res29["data"]["items"]
assert len(_items29) == 3, "含未启用/未生效条目必须返回"
assert _items29[0]["kind"] == "builtin" and _items29[0]["active"] is True and \
    _items29[0]["reason"] == "", _items29[0]
assert _items29[1]["kind"] == "third_party" and _items29[1]["active"] is True
assert _items29[2]["active"] is False and "upload_url" in _items29[2]["reason"], \
    "非法 upload_url 条目必须给出未生效原因: " + _items29[2]["reason"]
assert _items29[0]["detail"] == "http://1.2.3.4:8765" and \
    _items29[1]["detail"] == "https://catbox.moe/user/api.php"

# (b) 总开关关闭 → 全部条目 active=False + 原因说明
_plugin29.config["image_upload"]["enabled"] = False
_res29b = asyncio.run(_wac29.get_image_bed_status())
assert all(not it["active"] and it["reason"] == "总开关未开启"
           for it in _res29b["data"]["items"]), _res29b["data"]["items"]
_plugin29.config["image_upload"]["enabled"] = True

# (b2) 模板清单：/image_bed/templates 返回各模板 name/hint/defaults，
# 与后端 _new_image_entry 生成的新条目默认值同源（img402 的 file_field 应为
# image、upload_url 为官方接口；builtin_http 的 host/port 默认）
_res29t = asyncio.run(_wac29.get_image_bed_templates())
_tpl29 = _res29t["data"]
for _need29t in ("builtin_http", "custom", "img402"):
    assert _need29t in _tpl29, f"模板清单缺少 {_need29t}"
assert _tpl29["builtin_http"]["defaults"]["host"] == "0.0.0.0" and \
    _tpl29["builtin_http"]["defaults"]["port"] == 8765, _tpl29["builtin_http"]
assert _tpl29["img402"]["defaults"]["file_field"] == "image", \
    "img402 模板默认 file_field 应为 image"
assert _tpl29["img402"]["defaults"]["upload_url"] == "https://img402.dev/api/free", \
    "img402 模板默认 upload_url 应为官方接口"

# (c) 新建：默认值取自 schema 模板，且不得触碰 mc_servers
_orig_json29 = _wa29.request.json
async def _fake_json29(default=None):
    return {"template_key": "img402", "name": "猫盒"}
_wa29.request.json = _fake_json29
_res29c = asyncio.run(_wac29.create_config_image_bed())
assert _res29c["data"]["saved"] is True
assert _plugin29.config["image_upload"]["services"][3]["__template_key"] == "img402"
assert _plugin29.config["image_upload"]["services"][3]["file_field"] == "image", \
    "img402 模板默认值应取自 schema（file_field=image）"
assert _plugin29.reloads == 0 and _plugin29.image_bed_applys == 1, \
    "图床保存必须走 apply_image_bed_config（免重连），不得 reload_config"
assert _plugin29.config["mc_servers"] == _mc_before29, "图床 CRUD 不得触碰 mc_servers"

# (d) 更新：显式字段合并 / 切启用态 / index 越界与非数字 → 400
async def _fake_json29d(default=None):
    return {"index": 2, "enabled": False}
_wa29.request.json = _fake_json29d
asyncio.run(_wac29.update_config_image_bed())
assert _plugin29.config["image_upload"]["services"][2]["enabled"] is False
assert _plugin29.config["mc_servers"] == _mc_before29
async def _fake_json29e(default=None):
    return {"index": 99, "enabled": True}
_wa29.request.json = _fake_json29e
assert asyncio.run(_wac29.update_config_image_bed())["status_code"] == 400
async def _fake_json29f(default=None):
    return {"index": "abc", "enabled": True}
_wa29.request.json = _fake_json29f
assert asyncio.run(_wac29.update_config_image_bed())["status_code"] == 400
async def _fake_json29g(default=None):
    return {"index": True, "enabled": True}
_wa29.request.json = _fake_json29g
assert asyncio.run(_wac29.update_config_image_bed())["status_code"] == 400

# (e) 删除：按 index 删除且 mc_servers 不变；越界 → 400
async def _fake_json29h(default=None):
    return {"index": 2}
_wa29.request.json = _fake_json29h
_res29e = asyncio.run(_wac29.delete_config_image_bed())
assert _res29e["data"]["saved"] is True and len(_plugin29.config["image_upload"]["services"]) == 3
assert _plugin29.config["mc_servers"] == _mc_before29, "删除也不得触碰 mc_servers"
async def _fake_json29i(default=None):
    return {"index": 99}
_wa29.request.json = _fake_json29i
assert asyncio.run(_wac29.delete_config_image_bed())["status_code"] == 400
_wa29.request.json = _orig_json29

# (f) _new_image_entry 默认值 == schema 模板默认值
_schema29 = _wac29._read_schema()
_img29_schema = (_schema29.get("image_upload") or {}).get("items") or {}
_tpls29 = (_img29_schema.get("services") or {}).get("templates") or {}
_e29 = _wac29._new_image_entry("builtin_http")
assert _e29["__template_key"] == "builtin_http" and _e29["enabled"] is True
_tpl_items29 = _tpls29["builtin_http"]["items"]
for _k29, _spec29 in _tpl_items29.items():
    assert _k29 in _e29, f"新建条目缺少模板字段 {_k29}"
    assert _e29[_k29] == _sd43(_spec29), \
        f"字段 {_k29} 默认值须与 schema 一致"
_e29c = _wac29._new_image_entry("img402")
assert _e29c["file_field"] == "image" and _e29c["response"] == "json"
assert _wac29._new_image_entry("ghost")["__template_key"] == "custom", \
    "未知模板应回落 custom"

# (g) switch：分组开关/超时局部生效；非法超时 → 400
async def _fake_json29j(default=None):
    return {"enable_image_upload": False, "image_upload_timeout": 90}
_wa29.request.json = _fake_json29j
_res29g = asyncio.run(_wac29.switch_image_bed())
assert _plugin29.config["image_upload"]["enabled"] is False and \
    _plugin29.config["image_upload"]["timeout"] == 90
assert _plugin29.reloads == 0 and _plugin29.image_bed_applys == 4, \
    "switch 必须免重连（create/update/delete 三次成功 + 本次 switch）"
async def _fake_json29k(default=None):
    return {"image_upload_timeout": 0}
_wa29.request.json = _fake_json29k
assert asyncio.run(_wac29.switch_image_bed())["status_code"] == 400
async def _fake_json29l(default=None):
    return {"nonsense": 1}
_wa29.request.json = _fake_json29l
assert asyncio.run(_wac29.switch_image_bed())["status_code"] == 400
_wa29.request.json = _orig_json29

# (g2) 顺序移动：上移/下移交换相邻条目并局部生效（上传按列表顺序尝试），
# 边界（已在最前/最后）与非法 direction / index 一律 400，且不得触碰
# mc_servers。此时列表为 (c)(d)(e) 之后的三条：本机 / catbox / 猫盒。
async def _fake_json29q(default=None):
    return {"index": 2, "direction": "up"}
_wa29.request.json = _fake_json29q
_res29q = asyncio.run(_wac29.move_config_image_bed())
assert _res29q["data"]["saved"] is True and _res29q["data"]["index"] == 1, _res29q["data"]
assert _res29q["data"]["direction"] == "up" and _res29q["data"]["moved"] == "猫盒", \
    _res29q["data"]
assert [e["name"] for e in _plugin29.config["image_upload"]["services"]] == \
    ["本机", "猫盒", "catbox"], "上移必须与上一条目交换位置"
assert [it["entry"]["name"] for it in _res29q["data"]["items"]] == \
    ["本机", "猫盒", "catbox"], "响应 items 必须反映调整后的顺序"
assert _plugin29.config["mc_servers"] == _mc_before29, "移动图床条目不得触碰 mc_servers"

async def _fake_json29r(default=None):
    return {"index": 1, "direction": "down"}
_wa29.request.json = _fake_json29r
_res29r = asyncio.run(_wac29.move_config_image_bed())
assert _res29r["data"]["saved"] is True and _res29r["data"]["index"] == 2
assert [e["name"] for e in _plugin29.config["image_upload"]["services"]] == \
    ["本机", "catbox", "猫盒"], "下移必须与下一条目交换位置"
assert _plugin29.reloads == 0 and _plugin29.image_bed_applys == 6, \
    "移动必须走 apply_image_bed_config（免重连），且仅两次成功移动各生效一次"

async def _fake_json29s(default=None):
    return {"index": 0, "direction": "up"}
_wa29.request.json = _fake_json29s
assert asyncio.run(_wac29.move_config_image_bed())["status_code"] == 400, \
    "首个条目上移应返回 400"
async def _fake_json29t(default=None):
    return {"index": 2, "direction": "down"}
_wa29.request.json = _fake_json29t
assert asyncio.run(_wac29.move_config_image_bed())["status_code"] == 400, \
    "末个条目下移应返回 400"
async def _fake_json29u(default=None):
    return {"index": 1, "direction": "left"}
_wa29.request.json = _fake_json29u
assert asyncio.run(_wac29.move_config_image_bed())["status_code"] == 400, \
    "非法 direction 应返回 400"
async def _fake_json29v(default=None):
    return {"index": 1}
_wa29.request.json = _fake_json29v
assert asyncio.run(_wac29.move_config_image_bed())["status_code"] == 400, \
    "缺少 direction 应返回 400"
async def _fake_json29w(default=None):
    return {"index": "abc", "direction": "up"}
_wa29.request.json = _fake_json29w
assert asyncio.run(_wac29.move_config_image_bed())["status_code"] == 400, \
    "非数字 index 应返回 400"
async def _fake_json29x(default=None):
    return {"index": True, "direction": "up"}
_wa29.request.json = _fake_json29x
assert asyncio.run(_wac29.move_config_image_bed())["status_code"] == 400, \
    "布尔 index 应返回 400"
# 失败的移动不得改动配置顺序（(g2) 两次成功移动后的顺序为 本机/catbox/猫盒）
assert [e["name"] for e in _plugin29.config["image_upload"]["services"]] == \
    ["本机", "catbox", "猫盒"], "非法移动请求不得改动图床顺序"
_wa29.request.json = _orig_json29

# (h) test：全量逐条结果透传 {ok, level, url, counts, failures[], warnings[],
# results[]}——每条目只发一次 PNG 探针，再按回读到的产物格式分
# 绿(ok)/黄(warn)/红(fail) 三档；未生效条目只报原因不耗时。
# 产物格式回读走 HTTP，离线自检替换成桩（不得真发请求）
async def _fake_inspect29(url):
    return "png", ""
_wac29._inspect_served_image = _fake_inspect29
# (c)(d)(e) CRUD 与 (g) switch 已改动列表并关过总开关，此处显式重置
class _FakeUploader29:
    def __init__(self, name, result=("https://img.example/ok.png", "")):
        self.name = name
        self._result = result
    async def upload(self, data):
        return self._result

_plugin29.config["image_upload"]["enabled"] = True
_plugin29.config["image_upload"]["services"] = [
    {"__template_key": "builtin_http", "enabled": True, "name": "本机",
     "host": "0.0.0.0", "port": 8765, "base_url": "http://1.2.3.4:8765"},
    {"__template_key": "custom", "enabled": True, "name": "catbox",
     "upload_url": "https://catbox.moe/user/api.php", "token": "",
     "response": "text", "file_field": "file", "headers": "", "form_fields": ""},
    {"__template_key": "custom", "enabled": True, "name": "坏条目",
     "upload_url": "not-a-url", "token": "", "response": "text",
     "file_field": "file", "headers": "", "form_fields": ""},
]
_imagebed29.uploaders = [
    _FakeUploader29("本机", ("https://img.example/ok.png", "")),
    _FakeUploader29("catbox", (None, "HTTP 403")),
]
_res29h = asyncio.run(_wac29.test_image_bed_upload())
assert _res29h["data"]["ok"] is True, _res29h["data"]
assert _res29h["data"]["url"] == "https://img.example/ok.png", _res29h["data"]
assert _res29h["data"]["failures"] == ["catbox: HTTP 403"], \
    _res29h["data"]["failures"]  # 未生效条目只进 inactive 计数，不进 failures
assert _res29h["data"]["level"] == "ok", _res29h["data"]
assert _res29h["data"]["counts"] == {"ok": 1, "warn": 0, "fail": 1, "inactive": 1}, \
    _res29h["data"]["counts"]
assert _res29h["data"]["warnings"] == [], _res29h["data"]
_res29h_results = _res29h["data"]["results"]
assert len(_res29h_results) == 3, _res29h_results
assert _res29h_results[0] == {
    "name": "本机", "ok": True, "level": "ok", "url": "https://img.example/ok.png",
    "elapsed_ms": _res29h_results[0]["elapsed_ms"], "reason": "", "active": True,
    "format": "png", "note": "",
}
assert isinstance(_res29h_results[0]["elapsed_ms"], int) and \
    _res29h_results[0]["elapsed_ms"] >= 0, "耗时应为非负整数毫秒"
assert _res29h_results[1] == {
    "name": "catbox", "ok": False, "level": "fail", "url": "",
    "elapsed_ms": _res29h_results[1]["elapsed_ms"], "reason": "HTTP 403",
    "active": True, "format": "", "note": "",
}
assert _res29h_results[2] == {
    "name": "坏条目", "ok": False, "level": "fail", "url": "",
    "elapsed_ms": 0, "reason": "upload_url 需为 http(s):// 开头", "active": False,
    "format": "", "note": "",
}
# 全部失败场景：ok=false 且 failures 汇总每条
_imagebed29.uploaders = [
    _FakeUploader29("本机", (None, "超时")),
    _FakeUploader29("catbox", (None, "HTTP 500")),
]
_res29h2 = asyncio.run(_wac29.test_image_bed_upload())
assert _res29h2["data"]["ok"] is False, _res29h2["data"]
assert _res29h2["data"]["failures"] == ["本机: 超时", "catbox: HTTP 500"], \
    _res29h2["data"]["failures"]
assert _res29h2["data"]["level"] == "fail", _res29h2["data"]
assert _res29h2["data"]["counts"] == {"ok": 0, "warn": 0, "fail": 2, "inactive": 1}, \
    _res29h2["data"]

# (h2) 单条目测试：index 生效 → 复用运行时实例（uploaders[k]）走真实链路；
# index 未生效 → 直接返回未生效原因；index 越界/非整数 → 400。
# 列表已由 (h) 重置为 3 条（0 本机内置 / 1 catbox / 2 坏条目 upload_url 非法）
_plugin29.config["image_upload"]["enabled"] = True  # (g) 段 switch 测试关过总开关，此处恢复
_plugin29.config["image_upload"]["services"] = [
    {"__template_key": "builtin_http", "enabled": True, "name": "本机",
     "host": "0.0.0.0", "port": 8765, "base_url": "http://1.2.3.4:8765"},
    {"__template_key": "custom", "enabled": True, "name": "catbox",
     "upload_url": "https://catbox.moe/user/api.php", "token": "",
     "response": "text", "file_field": "file", "headers": "", "form_fields": ""},
    {"__template_key": "custom", "enabled": True, "name": "坏条目",
     "upload_url": "not-a-url", "token": "", "response": "text",
     "file_field": "file", "headers": "", "form_fields": ""},
]
class _FakeUploader29:
    def __init__(self, name, result=("https://img.example/ok.png", "")):
        self.name = name
        self._result = result
    async def upload(self, data):
        return self._result

_imagebed29.uploaders = [_FakeUploader29("本机"), _FakeUploader29("catbox")]
async def _fake_json29m(default=None):
    return {"index": 0}
_wa29.request.json = _fake_json29m
_res29m = asyncio.run(_wac29.test_image_bed_upload())
assert _res29m["data"]["ok"] is True and \
    _res29m["data"]["url"] == "https://img.example/ok.png", _res29m["data"]
async def _fake_json29n(default=None):
    return {"index": 2}  # 坏条目：upload_url 非法，未进入运行链路
_wa29.request.json = _fake_json29n
_res29n = asyncio.run(_wac29.test_image_bed_upload())
assert _res29n["data"]["ok"] is False and _res29n["data"]["failures"] == [], \
    _res29n["data"]["failures"]
assert _res29n["data"]["counts"] == {"ok": 0, "warn": 0, "fail": 0, "inactive": 1}, \
    _res29n["data"]["counts"]
assert _res29n["data"]["results"][0]["active"] is False and \
    "upload_url" in _res29n["data"]["results"][0]["reason"], _res29n["data"]
async def _fake_json29o(default=None):
    return {"index": 99}
_wa29.request.json = _fake_json29o
assert asyncio.run(_wac29.test_image_bed_upload())["status_code"] == 400
async def _fake_json29p(default=None):
    return {"index": "x"}
_wa29.request.json = _fake_json29p
assert asyncio.run(_wac29.test_image_bed_upload())["status_code"] == 400
_wa29.request.json = _orig_json29

# (i) builtin_status：未 start / start 后 / stop 后 running 翻转
_bh29 = _BH29(base_url="http://1.2.3.4:8765", name="本机")
_bh29._host = _Host29Stub("http://1.2.3.4:8765")
_g29 = _IBG29(); _g29.uploaders = [_bh29]
_st29 = _g29.builtin_status()
assert len(_st29) == 1 and _st29[0]["running"] is False, "未 start 时 running 应为 False"
assert _st29[0]["name"] == "本机" and _st29[0]["base_url"] == "http://1.2.3.4:8765"
asyncio.run(_bh29.start())
assert _g29.builtin_status()[0]["running"] is True, "start 成功后 running 应为 True"
asyncio.run(_bh29.stop())
assert _g29.builtin_status()[0]["running"] is False, "stop 后 running 应回 False"

# (j) 无 MC 服务器配置时图床仍启动（_apply_runtime_config 修复）
_p29x = _P28(_Ctx26(), {"enable_image_upload": True, "image_upload_services": [
    {"__template_key": "builtin_http", "enabled": True, "name": "裸内置",
     "host": "0.0.0.0", "port": 8765, "base_url": "http://1.2.3.4:8765"}]})
_p29x.image_bed.start_builtin = _start_builtin_noop_28
asyncio.run(_p29x._apply_runtime_config())
assert len(_p29x.image_bed.uploaders) == 1, "无 mc_servers 时图床也必须启动"
assert _p29x._configs == {}, "无服务器配置时不应产生运行时实例"

# (k) apply_image_bed_config 幂等：连续两次 uploaders 数量与 service_names 一致
_p29y = _P28(_Ctx26(), {"enable_image_upload": True, "image_upload_services": [
    {"__template_key": "builtin_http", "enabled": True, "name": "A",
     "host": "0.0.0.0", "port": 8765, "base_url": "http://1.2.3.4:8765"},
    {"__template_key": "custom", "enabled": True, "name": "B",
     "upload_url": "https://x/u", "response": "text"},
    {"__template_key": "custom", "enabled": False, "name": "C",
     "upload_url": "https://y/u", "response": "text"}]})
_p29y.image_bed.start_builtin = _start_builtin_noop_28
asyncio.run(_p29y.apply_image_bed_config())
_first29 = (len(_p29y.image_bed.uploaders), _p29y.image_bed.service_names)
asyncio.run(_p29y.apply_image_bed_config())
assert (len(_p29y.image_bed.uploaders), _p29y.image_bed.service_names) == _first29, \
    "apply_image_bed_config 必须幂等（不累积条目）"
assert len(_p29y.image_bed.uploaders) == 2, "关闭的条目不计入"

# (l) 前端静态守卫：图床标签必须挂在 #server-tabs 之外（每轮 innerHTML 重建
# 不清空它）；面板/表单关键控件与前端方法必须存在
_web29 = _pl29.Path(__file__).resolve().parent / "views" / "dashboard"
_html29 = (_web29 / "index.html").read_text(encoding="utf-8")
_js29 = (_web29 / "app.js").read_text(encoding="utf-8")
_css29 = (_web29 / "style.css").read_text(encoding="utf-8")
# 图床标签与服务器标签栏同级（不在 #server-tabs 容器内），HTML 文本顺序：
# server-tabs 开标签之后、tab-image-bed 出现在同一 <nav> 下
_ntabs29 = _html29.index('id="server-tabs"')
_npin29 = _html29.index('id="tab-image-bed"')
assert _npin29 > _ntabs29, "图床标签应在 #server-tabs 之后"
_servtab_div29 = _html29.index('<div class="server-tabs" id="server-tabs">')
_nav_end29 = _html29.index("</nav>", _servtab_div29)
assert _ntabs29 < _nav_end29 and _npin29 < _nav_end29, \
    "图床标签与 #server-tabs 必须同属 server-tabs-bar（否则每轮重建被清空）"
for _need29 in ('id="image-bed-panel"', 'id="ib-status"', 'id="ib-enabled"',
                'id="ib-timeout"', 'id="ib-test"', 'id="ib-new"',
                'id="ib-test-result"', 'id="ib-list"', 'id="image-bed-form-modal"',
                'id="ibf-template"', 'id="ibf-enabled"', 'id="ibf-name"',
                'id="ibf-host"', 'id="ibf-port"', 'id="ibf-base-url"',
                'id="ibf-upload-url"', 'id="ibf-token"', 'id="ibf-response"',
                'id="ibf-file-field"', 'id="ibf-headers"', 'id="ibf-form-fields"',
                'id="ibf-delete"', 'id="ibf-cancel"', 'id="ibf-save"'):
    assert _need29 in _html29, f"图床面板 HTML 缺少 {_need29}"
for _need29 in ("IMAGE_BED_VIEW", "isImageBedView", "loadImageBedStatus",
                "loadImageBedEntries", "renderImageBedList", "syncImageBedDot",
                "openImageBedForm", "closeImageBedForm", "fillImageBedForm",
                "submitImageBedForm", "deleteImageBedEntry", "toggleImageBedEntry",
                "toggleImageBed", "saveImageBedTimeout", "testImageBed",
                "testImageBedEntry", "_renderTestRows",
                "loadImageBedTemplates", "rebuildImageBedTemplateOptions",
                "bindImageBedActions"):
    assert _need29 in _js29, f"前端 JS 缺少 {_need29}"
# (l2) 图床面板渲染不能调用类上不存在的方法（escapeHtml 是模块级函数；
# 误用 this.escapeHtml 会抛 TypeError，列表永远停在「正在加载图床条目」loading）
assert "function escapeHtml(" in _js29, "前端 JS 缺少模块级 escapeHtml"
assert "this.escapeHtml(" not in _js29, "前端 JS 误用 this.escapeHtml（类上无此方法）"
for _need29 in (".server-tab-pinned", ".image-bed-panel", ".ib-item",
                ".ib-test-result", ".ib-item-reason", ".ib-item-running",
                ".ib-item-test-result", ".ib-test-row", ".ib-test-rows"):
    assert _need29 in _css29, f"前端 CSS 缺少 {_need29}"
# (l3) 单条目测试：条目卡片内要有「🧪 测试」按钮与其临时结果容器，
# JS 要有 testImageBedEntry 方法（右上角全量测试与新按钮共用后端 index 参数）
assert 'data-ib-action="test"' in _js29, "条目渲染缺少单条目测试按钮"
assert "testImageBedEntry" in _js29, "前端 JS 缺少 testImageBedEntry 方法"
assert "data-test-result" in _js29, "条目渲染缺少单条目测试结果容器"
assert "this.toast(" not in _js29, "dashboard 页 app.js 误用 this.toast（应为 this.showToast）"
# (l4) 删除图床条目后其余条目的单条目测试结果必须保留：conf 下标前移，
# 测试结果以 index 为键需同步迁移（否则删一个图床后其余测试结果全丢）
assert "_shiftImageBedTestResults" in _js29, "前端 JS 缺少删除后迁移测试结果键的方法"
assert "this._shiftImageBedTestResults(targetIndex)" in _js29, \
    "deleteImageBedEntry 删除成功后未迁移单条目测试结果键"
# (l5) 全量「测试上传」改为逐条串行：测完一条立即回填到该条目的结果容器
# （出一个展示一个），不再等全量接口一次性返回后再批量回填
for _need29 in ("_applyItemTestResult", "_applyFullImageBedTestResults"):
    assert _need29 in _js29, f"前端 JS 缺少 {_need29}"
assert "image_bed/test', { index: idx })" in _js29, \
    "testImageBed 未改为逐条串行测试（应逐条携带 index 调用单条目测试）"
assert "this._applyItemTestResult(idx, data, entryName)" in _js29, \
    "testImageBed 逐条测试后未立即回填该条目结果容器"
# (l6) 新建模式切换模板必须整体重置为新模板默认值（否则 name 等通用字段
# 残留第一个模板的值，如切到 catbox 时 name 仍停在「内置图片HTTP服务」）：
# syncImageBedFormTemplate 需带 force 参数，change 监听按模式传参
assert "syncImageBedFormTemplate(force)" in _js29, \
    "syncImageBedFormTemplate 缺少 force 整体重置参数"
assert "this.imageBedFormMode === 'create'" in _js29, \
    "模板切换未按新建/编辑模式决定是否整体重置默认值"
assert "const applyDefault" in _js29, "模板默认值回填缺少 applyDefault（force 感知赋值）"
# 模板默认 name 为空（如 custom）或模板清单未拉到（兜底路径）时，name 仍要
# 换成对应模板显示文本，不能停在上一个模板的名字（内置图片HTTP服务）上
assert "templateDisplayNames" in _js29, "syncImageBedFormTemplate 缺少模板显示名映射"
assert "const nameValue" in _js29, "模板 name 覆盖未使用模板默认名/显示文本兜底逻辑"
assert "nameEl.value = templateDisplayNames[key] || key" in _js29, \
    "模板清单缺失兜底路径未重置 name 为对应模板文本"
# (l7) 图床顺序调整：条目卡片必须展示序号徽标与「上移/下移」按钮，JS 必须
# 调用 /config/image_bed/move 并在重排后交换测试结果键（否则结果错位），
# 面板需有顺序说明，CSS 需有序号与提示样式
for _need29 in ('data-ib-action="up"', 'data-ib-action="down"',
                "moveImageBedEntry", "_swapImageBedTestResults",
                "config/image_bed/move"):
    assert _need29 in _js29, f"前端 JS 缺少图床顺序调整 {_need29}"
assert 'id="ib-order-hint"' in _html29, "图床面板缺少顺序调整提示"
assert ".ib-item-order" in _css29 and ".ib-order-hint" in _css29, \
    "前端 CSS 缺少序号徽标/顺序提示样式"
# 上移/下移单独成组放在操作行最右，与左侧 测试/编辑/启停/删除 分开
assert 'class="ib-item-actions-order"' in _js29, \
    "上移/下移按钮未单独成组（应置于操作行最右）"
assert ".ib-item-actions-order" in _css29 and "margin-left: auto" in _css29, \
    "前端 CSS 缺少顺序调整组右对齐样式"

print("OK  路由注册 / 状态视图4字段兼容+items+building_running / 总开关关闭原因 / "
      "CRUD 默认值取 schema·不动 mc_servers / index 越界非数字→400 / "
      "switch 免重连·非法超时400 / test 全链结果透传 / builtin_status 运行态翻转 / "
      "无MC配置图床仍启动 / apply_image_bed_config 幂等 / 图床顺序移动 / 前端静态守卫")

print("\n=== 45. main._on_queqiao_event 死亡/成就分支（as_text 幽灵方法回归） ===")
# 回归：曾调用不存在的 event.death.as_text() / event.achievement.as_text()，
# 导致 PlayerDeathEvent / PlayerAchievementEvent 一进入 _on_queqiao_event 就抛
# AttributeError，被 queqiao_client 捕获为「事件处理异常」，死亡/成就整体丢失
# （实测日志：'QueQiaoTranslate' object has no attribute 'as_text'）。
# 不实例化完整插件（需 AstrBot 环境），用 __new__ 绕过 __init__，
# 只注入该函数依赖的四个成员，验证分支不抛异常且事件有记录。
import astrbot_plugin_minecraft_queqiao.main as _m45
from astrbot_plugin_minecraft_queqiao.core.models_config import ServerConfig as _SC45
from astrbot_plugin_minecraft_queqiao.services.metrics import MetricsCollector as _MC45

class _TL45:
    def __init__(self):
        self.rows = []
    def append(self, server, kind, text):
        self.rows.append((server, kind, text))

class _BR45:
    async def forward_event(self, server_name, config, event):
        return False

_plugin45 = _m45.MinecraftQueQiaoPlugin.__new__(_m45.MinecraftQueQiaoPlugin)
_plugin45._configs = {"Server": _SC45.from_dict(
    {"server": {"server_name": "Server"},
     "message": {"target_sessions": ["umo:GroupMessage:9"]}})}
_plugin45.metrics = _MC45()
_plugin45.terminal_logs = _TL45()
_plugin45.message_bridge = _BR45()

_death45 = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerDeathEvent",
    "player": {"nickname": "Astrbot_Queqiao"},
    "death": {"text": "Astrbot_Queqiao was killed"},
})
_ach45 = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerAchievementEvent",
    "player": {"nickname": "Astrbot_Queqiao"},
    "achievement": {"translation": {
        "text": "Astrbot_Queqiao has made the advancement [Getting an Upgrade]"}},
})
_asch_bare45 = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerAchievementEvent",
    "player": {"nickname": "Astrbot_Queqiao"},
    "achievement": {"key": "minecraft:story/upgrade_tools", "display": {
        "title": {"key": "advancements.story.upgrade_tools.title", "args": [], "text": ""}}},
})

async def _run45():
    await _plugin45._on_queqiao_event("Server", _death45)
    await _plugin45._on_queqiao_event("Server", _ach45)
    await _plugin45._on_queqiao_event("Server", _asch_bare45)

asyncio.run(_run45())
_rows45 = _plugin45.terminal_logs.rows
_kinds45 = [r[1] for r in _rows45]
assert "death" in _kinds45, f"死亡事件未被记录: {_rows45}"
assert "achievement" in _kinds45, f"成就事件未被记录: {_rows45}"
assert any("Astrbot_Queqiao was killed" in r[2] for r in _rows45), \
    "死亡文本应取自 death.text"
assert any("Getting an Upgrade" in r[2] for r in _rows45), \
    "成就文本应取自 translation.text 降级链"
assert any("upgrade_tools" in r[2] for r in _rows45), \
    "翻译缺失时成就应降级到 display.title/key，而非丢消息或抛异常"
print("OK  死亡/成就事件不再抛 as_text AttributeError，且正确进入记录链路")

print("\n=== 46. 插件本地翻译（Translator：键/英文/模板/回退） ===")
from astrbot_plugin_minecraft_queqiao.services.translator import Translator as _T46

_t46 = _T46()
_t46._load_key2zh()  # 预热，避免误报数据文件缺失
assert len(_t46._key2zh) > 5000, f"翻译库过小: {len(_t46._key2zh)}"
assert _t46.key_to_zh("death.attack.mob") == "%1$s被%2$s杀死了", \
    f"死亡键翻译错误: {_t46.key_to_zh('death.attack.mob')}"
assert _t46.key_to_zh("advancements.story.upgrade_tools.title") == "获得升级", \
    "成就键翻译错误"
assert _t46.en_to_zh("Zombie") == "僵尸", f"英文实体名翻译错误: {_t46.en_to_zh('Zombie')}"
assert _t46.en_to_zh("Getting an Upgrade") == "获得升级", "英文成就名翻译错误"

# 死亡：key + args（实体名为翻译键）→ 中文模板替换
_d46 = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerDeathEvent",
    "player": {"nickname": "Astrbot_Queqiao"},
    "death": {"key": "death.attack.mob",
              "args": ["Astrbot_Queqiao", "entity.minecraft.zombie"],
              "text": "Astrbot_Queqiao was slain by Zombie"},
})
_zh46 = _t46.translate_death(_d46.death)
assert "被僵尸杀死了" in _zh46 and "Astrbot_Queqiao" in _zh46, \
    f"key+args 死亡翻译错误: {_zh46}"

# 死亡：args 为英文实体名 → en_zh 表兜底
_d46b = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerDeathEvent",
    "player": {"nickname": "Steve"},
    "death": {"key": "death.attack.mob", "args": ["Steve", "Zombie"],
              "text": "Steve was slain by Zombie"},
})
_zh46b = _t46.translate_death(_d46b.death)
assert "Steve被僵尸杀死了" in _zh46b, f"英文实体名参数翻译错误: {_zh46b}"

# 死亡：无 key，英文整句模板匹配（%1$s was killed → 被杀死了）
_d46c = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerDeathEvent",
    "player": {"nickname": "Astrbot_Queqiao"},
    "death": {"text": "Astrbot_Queqiao was killed"},
})
_zh46c = _t46.translate_death(_d46c.death)
assert "被杀死了" in _zh46c, f"英文整句模板匹配失败: {_zh46c}"

# 死亡：未命中任何翻译路径 → 原样回退
_d46d = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerDeathEvent",
    "player": {"nickname": "X"},
    "death": {"text": "X vanished into the void of mods"},
})
_zh46d = _t46.translate_death(_d46d.death)
assert _zh46d == "X vanished into the void of mods", f"未命中应回退原文: {_zh46d}"

# 死亡：已是中文 → 透传不二次翻译
_d46e = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerDeathEvent",
    "player": {"nickname": "Astrbot_Queqiao"},
    "death": {"text": "Astrbot_Queqiao被僵尸杀死了"},
})
assert _t46.translate_death(_d46e.death) == "Astrbot_Queqiao被僵尸杀死了", \
    "中文文本应透传"

# 死亡：args 为嵌套组件对象（鹊桥实测形态：{key,args,text} 壳包玩家名）
# 回归：曾把 str(dict) 字典字面量拼进模板 → `💀 {'key': None, ...}被杀死了`
_d46f = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerDeathEvent",
    "player": {"nickname": "Player_A"},
    "death": {"key": "death.attack.genericKill",
              "args": [{"key": None, "args": None, "text": "Player_A"}],
              "text": "Player_A was killed"},
})
_zh46f = _t46.translate_death(_d46f.death)
assert _zh46f == "Player_A被杀死了", f"嵌套组件 args 应提取纯文本: {_zh46f}"

# 死亡：args 为 translate 组件（实体名只给翻译键）→ 保留键供查库
_d46g = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerDeathEvent",
    "player": {"nickname": "Steve"},
    "death": {"key": "death.attack.mob",
              "args": [{"text": "Steve"},
                       {"translate": "entity.minecraft.zombie", "with": []}],
              "text": "Steve was slain by Zombie"},
})
_zh46g = _t46.translate_death(_d46g.death)
assert "Steve被僵尸杀死了" in _zh46g, f"translate 组件 args 应走查库: {_zh46g}"

# 成就：title_key → 翻译键查库
_a46 = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerAchievementEvent",
    "player": {"nickname": "Astrbot_Queqiao"},
    "achievement": {"key": "minecraft:story/upgrade_tools", "display": {
        "title": {"key": "advancements.story.upgrade_tools.title",
                  "args": [], "text": "Getting an Upgrade"}}},
})
assert _a46.achievement.title_key == "advancements.story.upgrade_tools.title", \
    "title_key 未保留 display.title.key"
assert _t46.translate_achievement(_a46.achievement) == "获得升级", \
    "成就 title_key 翻译错误"

# 成就：title 为英文名（无 title_key 时经 en_zh 表）
_a46b = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerAchievementEvent",
    "player": {"nickname": "Steve"},
    "achievement": {"display": {"title": {"text": "Getting an Upgrade"}}},
})
assert _t46.translate_achievement(_a46b.achievement) == "获得升级", \
    "成就英文名翻译错误"

# 成就：未开翻译、鹊桥只给空壳 key → display_name 回落键本身也能翻译
_a46c = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerAchievementEvent",
    "player": {"nickname": "Steve"},
    "achievement": {"key": "minecraft:story/upgrade_tools",
                    "display": {"title": {"key": "advancements.story.upgrade_tools.title",
                                          "args": [], "text": ""}}},
})
assert _t46.translate_achievement(_a46c.achievement) == "获得升级", \
    "空壳成就键回落翻译错误"
print("OK  Translator 键翻译 / 英文表 / 整句模板 / 回退 / 中文透传 / 成就 title_key 全通过")

print("\n=== 47. 本地翻译开关集成（_on_queqiao_event + format_event） ===")
from astrbot_plugin_minecraft_queqiao.services.message_bridge import MessageBridge as _MB46
from astrbot_plugin_minecraft_queqiao.core.models_config import ServerConfig as _SC46

class _TL46:
    def __init__(self):
        self.rows = []
    def append(self, server, kind, text):
        self.rows.append((server, kind, text))

_plugin46 = _m45.MinecraftQueQiaoPlugin.__new__(_m45.MinecraftQueQiaoPlugin)
_plugin46._configs = {"Server": _SC46.from_dict(
    {"server": {"server_name": "Server"},
     "message": {"target_sessions": ["umo:GroupMessage:9"],
                 "enable_local_translation": True}})}
_plugin46.metrics = _MC45()
_plugin46.terminal_logs = _TL46()
_plugin46.message_bridge = _BR45()  # 不转发，只看记录链路
_plugin46.translator = _t46

async def _run46():
    await _plugin46._on_queqiao_event("Server", _d46)   # key+args 死亡
    await _plugin46._on_queqiao_event("Server", _d46c)  # 英文整句死亡
    await _plugin46._on_queqiao_event("Server", _a46)   # title_key 成就

asyncio.run(_run46())
_rows46 = [r[2] for r in _plugin46.terminal_logs.rows]
assert any("被僵尸杀死了" in r for r in _rows46), f"死亡未走本地翻译: {_rows46}"
assert any("被杀死了" in r for r in _rows46), f"英文整句未走本地翻译: {_rows46}"
assert any("获得升级" in r for r in _rows46), f"成就未走本地翻译: {_rows46}"

# format_event：开关开启时死亡/成就转发文本为翻译后中文
_cfg46 = _plugin46._configs["Server"]
_bridge46 = MessageBridge(None, _t46)
_f46 = _bridge46.format_event(_cfg46, _d46)
assert "被僵尸杀死了" in _f46 and "💀" in _f46, f"format_event 死亡翻译错误: {_f46}"
_f46b = _bridge46.format_event(_cfg46, _a46)
assert "获得升级" in _f46b and "🏆" in _f46b, f"format_event 成就翻译错误: {_f46b}"

# format_event：开关关闭 → 保持原逻辑（英文原样）
_cfg46off = _SC46.from_dict(
    {"server": {"server_name": "Server"},
     "message": {"target_sessions": ["umo:GroupMessage:9"]}})
_f46c = _bridge46.format_event(_cfg46off, _d46)
assert "was slain by Zombie" in _f46c, f"开关关闭应保持原文: {_f46c}"

# format_event：args 嵌套组件（实测回归：禁止 {dict} 字面量进转发文本）
_f46d = _bridge46.format_event(_cfg46, _d46f)
assert _f46d == "[MC] 💀 Player_A被杀死了", f"format_event 嵌套组件回归: {_f46d}"
print("OK  开关开启走本地翻译（记录+转发），关闭保持原逻辑")

print("\n=== 48. 死亡消息 `%s` 无序占位符填充（互杀场景回归） ===")
# 回归：两个玩家互相击杀，mod 中文死亡键用无序号 `%s` 占位（实测外露为
# `%s的灵魂被%s烧掉了`），旧 `_fill` 只认 `%n$s` 导致占位符原样进群。

# 1) key 命中无序模板（翻译库实存键）+ args → 参数按顺序回填
_d48a = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerDeathEvent",
    "player": {"nickname": "Player_A"},
    "death": {"key": "death.attack.spirit_dinosaur_1.entity",
              "args": ["Player_A", "Player_B"],
              "text": "Player_A was killed"},
})
_zh48a = _t46.translate_death(_d48a.death)
assert _zh48a == "Player_A被Player_B操纵的史前恐龙灵魂杀死了", \
    f"无序 %s 模板回填失败: {_zh48a}"

# 2) 无 key、text 是未格式化的中文模板 + args（用户实测形态）
_d48b = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerDeathEvent",
    "player": {"nickname": "Player_A"},
    "death": {"key": "", "args": ["Player_A", "Player_B"],
              "text": "%s的灵魂被%s烧掉了"},
})
_zh48b = _t46.translate_death(_d48b.death)
assert _zh48b == "Player_A的灵魂被Player_B烧掉了", \
    f"中文模板占位符填充失败: {_zh48b}"

# 3) 中文文本已渲染（无占位符）→ 仍原样透传
_d48c = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerDeathEvent",
    "player": {"nickname": "Player_A"},
    "death": {"key": "", "args": ["Player_A", "Player_B"],
              "text": "Player_A的灵魂被Player_B烧掉了"},
})
assert _t46.translate_death(_d48c.death) == "Player_A的灵魂被Player_B烧掉了", \
    "已渲染中文文本应透传"

# 4) 中文模板但 args 缺失 → 原样透传，不误伤
_d48d = QueQiaoEvent.from_dict({
    "post_type": "notice", "event_name": "PlayerDeathEvent",
    "player": {"nickname": "Player_A"},
    "death": {"key": "", "args": [], "text": "%s的灵魂被%s烧掉了"},
})
assert _t46.translate_death(_d48d.death) == "%s的灵魂被%s烧掉了", \
    "无 args 时应原样透传"

# 5) 序号/无序混合：`%n$s` 优先，`%s` 用剩余参数
_zh48e = _t46._fill("%1$s把%s烧死了", ["A", "B"])
assert _zh48e == "A把B烧死了", f"混合占位符填充失败: {_zh48e}"

# 6) args 不足：残留占位符统一 `？`，不再外露模板
_zh48f = _t46._fill("%s的灵魂被%s烧掉了", ["A"])
assert _zh48f == "A的灵魂被？烧掉了", f"参数不足兜底失败: {_zh48f}"

# 7) 未开本地翻译：format_event 走 render_text，同样回填占位符
_f48 = _bridge46.format_event(_cfg46off, _d48b)
assert _f48 == "[MC] 💀 Player_A的灵魂被Player_B烧掉了", \
    f"未开翻译时 render_text 填充失败: {_f48}"
print("OK  `%s` 无序占位符填充 / 中文模板透传 / 混合占位符 / 参数不足兜底 全通过")

print("\n=== 49. 回复 Bot 消息（QQ 自动 @Bot）仍转发到 MC ===")
# 场景：群友「回复」Bot 发的游戏消息，QQ 客户端自动在消息前附带 @Bot。
# AstrBot 唤醒判定（core/pipeline/waking_check/stage.py）会把 At(@Bot) 或
# Reply(Bot) 标记为 is_at_or_wake_command=True；旧逻辑在 on_message 对唤醒
# 命令直接 return，导致这类回复永远无法转发到游戏。
# 修复：不再短路；message_str 里首个 @Bot 已由 aiocqhttp 适配器剥除，
# 转发到游戏的只是纯回复文本。
class _Ev49(_Ev26):
    """带 AstrBot 唤醒判定的外部消息事件（模拟 QQ 回复 Bot 消息的形态）。"""
    def __init__(self, text="", images=(), is_wake=True):
        super().__init__(text=text, images=images)
        self.is_at_or_wake_command = is_wake

def _run49(agen):
    """消费 on_message 这一 async generator 并返回 yield 结果列表。"""
    async def _drain():
        out = []
        async for item in agen:
            out.append(item)
        return out
    return asyncio.new_event_loop().run_until_complete(_drain())

from astrbot_plugin_minecraft_queqiao.main import MinecraftQueQiaoPlugin as _P49

# (a) 回复 Bot 的游戏消息（is_at_or_wake_command=True）→ 仍转发到 MC
_pi49 = _P49(_Ctx26(), {})
_cfg49 = SC.from_dict({"server": {"server_name": "S49"},
    "message": {"target_sessions": ["umo:GroupMessage:9"]}})
_pi49.message_bridge.register_server(_cfg49)
_inst49 = _Inst26()
_pi49.server_manager._servers["S49"] = _inst49
_ev49a = _Ev49(text="收到，马上来")
assert _run49(_pi49.on_message(_ev49a)) == []
assert _inst49.client.sent == [("[QQ]群友A: 收到，马上来", "white")], _inst49.client.sent
assert _ev49a.stopped is False, "转发只作监听，不再 stop 后续处理"

# (b) 纯 @Bot 无内容 → 不转发（空消息统一过滤，不是 wake 短路的结果）
_pi49b = _P49(_Ctx26(), {})
_pi49b.message_bridge.register_server(_cfg49)
_inst49b = _Inst26()
_pi49b.server_manager._servers["S49"] = _inst49b
_ev49b = _Ev49(text="")
assert _run49(_pi49b.on_message(_ev49b)) == []
assert _inst49b.client.sent == [], "纯 @Bot 空消息不得转发"

# (c) 配置 auto_forward_prefix 后，回复内容仍按前缀规则过滤
_cfg49p = SC.from_dict({"server": {"server_name": "S49"},
    "message": {"target_sessions": ["umo:GroupMessage:9"],
                "auto_forward_prefix": "!"}})
_pi49c = _P49(_Ctx26(), {})
_pi49c.message_bridge.register_server(_cfg49p)
_inst49c = _Inst26()
_pi49c.server_manager._servers["S49"] = _inst49c
_ev49c1 = _Ev49(text="收到，马上来")  # 未命中转发前缀 → 不转发
assert _run49(_pi49c.on_message(_ev49c1)) == []
assert _inst49c.client.sent == [], "回复内容未命中转发前缀不得转发"
_ev49c2 = _Ev49(text="!kick 小明")  # 命中前缀 → 转发且剥掉前缀
assert _run49(_pi49c.on_message(_ev49c2)) == []
assert _inst49c.client.sent == [("[QQ]群友A: kick 小明", "white")], _inst49c.client.sent
print("OK  回复 Bot 消息（wake=True）正常转发 / 纯 @Bot 空消息不转发 / 前缀过滤仍生效")

print("\n=== 50. 回复 Bot 的游戏消息 → 游戏内显示 @原玩家 ===")
# 场景：群友回复 Bot 转发的游戏消息（如 `[MC]Player_A: 1`），转发到游戏的
# 内容前拼 `@Player_A`，让游戏内玩家知道是谁在群里回复了他。
# 解析依据：Reply 组件的 message_str（被引用消息纯文本）按 forward_chat_format
# 结构反解玩家名；player 段须为合法 Minecraft 玩家名（3-16 位字母/数字/
# 下划线），格式含 display_name 段时还须与服务器显示名一致（防止把 QQ 聊天
# 等其它回复误判为游戏消息）。
from astrbot_plugin_minecraft_queqiao.main import MinecraftQueQiaoPlugin as _P50
from astrbot.api.message_components import Reply as _Reply50

class _Ev50(_Ev49):
    """带 Reply 组件的外部消息事件（模拟 QQ 回复 Bot 转发的游戏消息）。"""
    def __init__(self, text="", images=(), reply=None, is_wake=True):
        super().__init__(text=text, images=images, is_wake=is_wake)
        self._reply = reply
    def get_messages(self):
        msgs = list(self._images)
        if self._reply is not None:
            msgs.insert(0, self._reply)
        return msgs

def _mk50(cfg_dict):
    """构造独立插件实例 + 注册单台服务器，返回 (plugin, instance)。"""
    pi = _P50(_Ctx26(), {})
    cfg = SC.from_dict(cfg_dict)
    pi.message_bridge.register_server(cfg)
    inst = _Inst26()
    pi.server_manager._servers[cfg.server_name] = inst
    return pi, inst

# (a) 回复默认格式转发的游戏消息 → 转发文本前拼 @玩家名
_pi50, _inst50 = _mk50({"server": {"server_name": "S50"},
    "message": {"target_sessions": ["umo:GroupMessage:9"]}})
_ev50a = _Ev50(text="收到，马上来",
               reply=_Reply50(id=1, message_str="[MC]Player_A: 1"))
assert _run49(_pi50.on_message(_ev50a)) == []
assert _inst50.client.sent == [("[QQ]群友A: @Player_A 收到，马上来", "white")], \
    _inst50.client.sent
assert _ev50a.stopped is False, "转发只作监听，不再 stop 后续处理"

# (b) 普通消息（无 Reply 组件）→ 不加 @
_pi50b, _inst50b = _mk50({"server": {"server_name": "S50"},
    "message": {"target_sessions": ["umo:GroupMessage:9"]}})
_ev50b = _Ev49(text="收到，马上来")
assert _run49(_pi50b.on_message(_ev50b)) == []
assert _inst50b.client.sent == [("[QQ]群友A: 收到，马上来", "white")], \
    _inst50b.client.sent

# (c) 回复的是 QQ 聊天（display_name 段 != 服务器显示名）→ 不加 @
_pi50c, _inst50c = _mk50({"server": {"server_name": "S50"},
    "message": {"target_sessions": ["umo:GroupMessage:9"]}})
_ev50c = _Ev50(text="收到",
               reply=_Reply50(id=1, message_str="[QQ]XiaoMing: 你好"))
assert _run49(_pi50c.on_message(_ev50c)) == []
assert _inst50c.client.sent == [("[QQ]群友A: 收到", "white")], \
    _inst50c.client.sent

# (d) 自定义 forward_chat_format 结构同样能反解
_pi50d, _inst50d = _mk50({"server": {"server_name": "S50d"},
    "message": {"target_sessions": ["umo:GroupMessage:9"],
                "forward_chat_format": "[{display_name}]<{player}> {message}"}})
_ev50d = _Ev50(text="1", reply=_Reply50(id=1, message_str="[MC]<Player_B> 1"))
assert _run49(_pi50d.on_message(_ev50d)) == []
assert _inst50d.client.sent == [("[QQ]群友A: @Player_B 1", "white")], \
    _inst50d.client.sent

# (e) 玩家名非法（过短）→ 不加 @
_pi50e, _inst50e = _mk50({"server": {"server_name": "S50"},
    "message": {"target_sessions": ["umo:GroupMessage:9"]}})
_ev50e = _Ev50(text="收到", reply=_Reply50(id=1, message_str="[MC]P: 1"))
assert _run49(_pi50e.on_message(_ev50e)) == []
assert _inst50e.client.sent == [("[QQ]群友A: 收到", "white")], \
    _inst50e.client.sent

# (f) 被引用文本为空 → 不加 @
_pi50f, _inst50f = _mk50({"server": {"server_name": "S50"},
    "message": {"target_sessions": ["umo:GroupMessage:9"]}})
_ev50f = _Ev50(text="收到", reply=_Reply50(id=1, message_str=""))
assert _run49(_pi50f.on_message(_ev50f)) == []
assert _inst50f.client.sent == [("[QQ]群友A: 收到", "white")], \
    _inst50f.client.sent

# (g) 自定义服务器显示名（display_name）匹配 → 解析成功
_pi50g, _inst50g = _mk50({"server": {"server_name": "S50g", "display_name": "生存服"},
    "message": {"target_sessions": ["umo:GroupMessage:9"]}})
_ev50g = _Ev50(text="在吗", reply=_Reply50(id=1, message_str="[生存服]Player_C: 1"))
assert _run49(_pi50g.on_message(_ev50g)) == []
assert _inst50g.client.sent == [("[QQ]群友A: @Player_C 在吗", "white")], \
    _inst50g.client.sent

# (h) 格式不含 display_name 段 → 无显示名校验，直接反解玩家名
_pi50h, _inst50h = _mk50({"server": {"server_name": "S50h"},
    "message": {"target_sessions": ["umo:GroupMessage:9"],
                "forward_chat_format": "{player}: {message}"}})
_ev50h = _Ev50(text="1", reply=_Reply50(id=1, message_str="Player_D: 1"))
assert _run49(_pi50h.on_message(_ev50h)) == []
assert _inst50h.client.sent == [("[QQ]群友A: @Player_D 1", "white")], \
    _inst50h.client.sent
print("OK  回复游戏消息反解玩家名 / 非游戏消息不加 @ / 自定义格式与显示名 / 非法玩家名 全通过")

print("\n=== 51. 服务器连通通知（默认关闭 / 文案模板 / 连接回调发送） ===")
from astrbot_plugin_minecraft_queqiao.core.constants import (
    DEFAULT_CONNECT_NOTIFY_FORMAT as _DCN51,
    DEFAULT_CONNECT_FAIL_NOTIFY_FORMAT as _DCNF51,
    DEFAULT_CONNECT_FAIL_NOTIFY_DELAY as _DCFND51,
    CONNECT_FAIL_NOTIFY_DELAY_MAX as _CFNDMAX51,
    CONNECT_FAIL_NOTIFY_DELAY_MIN as _CFNDMIN51,
)
from astrbot_plugin_minecraft_queqiao.core.models_config import ServerConfig as _SC51

# (a) 默认值：关闭 + 默认文案（与 schema 默认一致由第 22 组守卫）
_cfg51_def = _SC51.from_dict({})
assert _cfg51_def.notify_on_connect is False
assert _cfg51_def.notify_on_connect_format == _DCN51
assert _DCN51 == "[{display_name}] 🟢 服务器已启动", _DCN51
assert _cfg51_def.render_connect_notice() == "[MC] 🟢 服务器已启动", \
    _cfg51_def.render_connect_notice()
assert _cfg51_def.notify_on_connect_fail is False
assert _cfg51_def.notify_on_connect_fail_format == _DCNF51
assert _DCNF51 == "[{display_name}] 🔴 服务器连接失败", _DCNF51
assert _cfg51_def.render_connect_fail_notice() == "[MC] 🔴 服务器连接失败", \
    _cfg51_def.render_connect_fail_notice()
# 断连静默期：默认 60 秒，非法/越界值钳制到 0~3600
assert _DCFND51 == 60, _DCFND51
assert _cfg51_def.connect_fail_notify_delay == _DCFND51
assert _SC51.from_dict({"connect_fail_notify_delay": "120"}).connect_fail_notify_delay == 120
assert _SC51.from_dict({"connect_fail_notify_delay": -5}).connect_fail_notify_delay == _CFNDMIN51
assert _SC51.from_dict(
    {"connect_fail_notify_delay": 99999}
).connect_fail_notify_delay == _CFNDMAX51
assert _SC51.from_dict(
    {"connect_fail_notify_delay": "abc"}
).connect_fail_notify_delay == _DCFND51

# (b2) 连接失败通知：独立开关（可与连通通知分开）+ 独立文案
_cfg51_failon = _SC51.from_dict({
    "notify_on_connect_fail": "1",
    "notify_on_connect_fail_format": "❌ {display_name}（{server_name}）连接失败",
    "server": {"server_name": "survival", "display_name": "生存服"},
})
assert _cfg51_failon.notify_on_connect_fail is True
assert _cfg51_failon.notify_on_connect is False, "两个开关必须互相独立"
assert _cfg51_failon.render_connect_fail_notice() == "❌ 生存服（survival）连接失败", \
    _cfg51_failon.render_connect_fail_notice()
assert _SC51.from_dict(
    {"notify_on_connect_fail_format": "   "}
).notify_on_connect_fail_format == _DCNF51

# (b) 显式开启（字符串布尔）+ 占位符替换
_cfg51 = _SC51.from_dict({
    "notify_on_connect": "true",
    "notify_on_connect_format": "✅ {display_name}（{server_name}）已启动",
    "server": {"server_name": "survival", "display_name": "生存服"},
})
assert _cfg51.notify_on_connect is True
assert _cfg51.render_connect_notice() == "✅ 生存服（survival）已启动", \
    _cfg51.render_connect_notice()
assert _SC51.from_dict({"notify_on_connect": "0"}).notify_on_connect is False

# (c) 模板空白 → 默认文案；未知花括号 / format 元字符不得抛异常
assert _SC51.from_dict({"notify_on_connect_format": "   "}).notify_on_connect_format == _DCN51
_cfg51_brace = _SC51.from_dict({"notify_on_connect_format": "已启动 {unknown} {} 100%"})
assert _cfg51_brace.render_connect_notice() == "已启动 {unknown} {} 100%", \
    _cfg51_brace.render_connect_notice()
# 显示名留空 → {display_name} 回落默认显示名 MC，{server_name} 保留原始 ID
_cfg51_label = _SC51.from_dict({
    "server": {"server_name": "raw_name"},
    "notify_on_connect_format": "[{display_name}|{server_name}] 已启动",
})
assert _cfg51_label.render_connect_notice() == "[MC|raw_name] 已启动", \
    _cfg51_label.render_connect_notice()

# (d) 连接回调：开关打开且配置目标会话 → 逐会话发送；开关关闭 / 无会话不发
class _Ctx51:
    def __init__(self):
        self.sent = []

    async def send_message(self, umo, chain):
        self.sent.append((umo, chain.chain[0].text))
        return True


class _TL51:
    def append(self, *a):
        pass


from astrbot_plugin_minecraft_queqiao.services.metrics import MetricsCollector as _MC51


def _make_plugin51(configs, ctx):
    pi = _m45.MinecraftQueQiaoPlugin.__new__(_m45.MinecraftQueQiaoPlugin)
    pi._configs = configs
    pi.context = ctx
    pi.metrics = _MC51()
    pi.terminal_logs = _TL51()
    # 连通通知走 _send_text_to_sessions，需要 message_bridge 登记回声标记
    from astrbot_plugin_minecraft_queqiao.services.message_bridge import (
        MessageBridge as _MB51,
    )
    pi.message_bridge = _MB51(ctx)
    return pi


_cfg51_on = _SC51.from_dict({
    "notify_on_connect": True,
    "notify_on_connect_format": "[{display_name}] 已启动",
    "server": {"server_name": "S51", "display_name": "生存服"},
    "target_sessions": ["umo:GroupMessage:1", "umo:GroupMessage:2"],
})
_ctx51 = _Ctx51()
_pi51 = _make_plugin51({"S51": _cfg51_on}, _ctx51)
asyncio.run(_pi51._make_connect_handler("S51")())
assert _ctx51.sent == [
    ("umo:GroupMessage:1", "[生存服] 已启动"),
    ("umo:GroupMessage:2", "[生存服] 已启动"),
], _ctx51.sent

# 开关关闭：即使有目标会话也不发
_ctx51_off = _Ctx51()
_pi51_off = _make_plugin51({"S51": _SC51.from_dict({
    "server": {"server_name": "S51"},
    "target_sessions": ["umo:GroupMessage:1"],
})}, _ctx51_off)
asyncio.run(_pi51_off._make_connect_handler("S51")())
assert _ctx51_off.sent == [], "关闭通知时不得发送"

# 开关打开但未配置目标会话：不发
_ctx51_no = _Ctx51()
_pi51_no = _make_plugin51({"S51": _SC51.from_dict({
    "notify_on_connect": True, "server": {"server_name": "S51"}})}, _ctx51_no)
asyncio.run(_pi51_no._make_connect_handler("S51")())
assert _ctx51_no.sent == [], "无目标会话时不得发送"

# (e) 单个会话发送失败不影响其余会话，也不向连接回调抛异常
class _Ctx51Fail(_Ctx51):
    async def send_message(self, umo, chain):
        if umo.endswith(":1"):
            raise RuntimeError("boom")
        return await super().send_message(umo, chain)


_ctx51_fail = _Ctx51Fail()
_pi51_fail = _make_plugin51({"S51": _cfg51_on}, _ctx51_fail)
asyncio.run(_pi51_fail._make_connect_handler("S51")())
assert _ctx51_fail.sent == [("umo:GroupMessage:2", "[生存服] 已启动")], _ctx51_fail.sent

# (f) 连接失败通知：同一轮故障只回调第一条，重连成功后复位
from astrbot_plugin_minecraft_queqiao.core.queqiao_client import (
    QueQiaoClient as _QQC51,
)
_fail_calls51 = []


async def _on_fail51(reason):
    _fail_calls51.append(reason)


_qc51 = _QQC51(_SC51.from_dict({"server": {"server_name": "S51f"}}),
               on_connect_fail=_on_fail51)
_qc51._running = True
asyncio.run(_qc51._notify_failure("首次连接失败"))
asyncio.run(_qc51._notify_failure("第 2 次重连失败"))
assert _fail_calls51 == ["首次连接失败"], _fail_calls51
# 重新连上后复位：下一轮故障重新通知
asyncio.run(_qc51._on_established(None))
assert _qc51._fail_notified is False, "重新连上后必须复位去重标志"
asyncio.run(_qc51._notify_failure("下一轮故障"))
assert _fail_calls51 == ["首次连接失败", "下一轮故障"], _fail_calls51
# 插件主动关闭 / 已停止不算故障，不通知
_qc51._closing = True
asyncio.run(_qc51._notify_failure("关闭中"))
_qc51._closing = False
_qc51._running = False
asyncio.run(_qc51._notify_failure("已停止"))
assert _fail_calls51 == ["首次连接失败", "下一轮故障"], _fail_calls51

# 主插件失败回调：按「连接失败通知」开关与文案发送；关闭时不发
_cfg51_fail = _SC51.from_dict({
    "notify_on_connect_fail": True,
    "notify_on_connect_fail_format": "❌ {display_name} 掉线了",
    "server": {"server_name": "S51", "display_name": "生存服"},
    "target_sessions": ["umo:GroupMessage:1", "umo:GroupMessage:2"],
})
_ctx51_failnotify = _Ctx51()
_pi51_failnotify = _make_plugin51({"S51": _cfg51_fail}, _ctx51_failnotify)
asyncio.run(_pi51_failnotify._make_connect_fail_handler("S51")("ConnectionRefused"))
assert _ctx51_failnotify.sent == [
    ("umo:GroupMessage:1", "❌ 生存服 掉线了"),
    ("umo:GroupMessage:2", "❌ 生存服 掉线了"),
], _ctx51_failnotify.sent

_ctx51_failoff = _Ctx51()
_pi51_failoff = _make_plugin51({"S51": _SC51.from_dict({
    "server": {"server_name": "S51"},
    "target_sessions": ["umo:GroupMessage:1"],
})}, _ctx51_failoff)
asyncio.run(_pi51_failoff._make_connect_fail_handler("S51")("boom"))
assert _ctx51_failoff.sent == [], "关闭失败通知时不得发送"

# 面板软更新：失败开关与文案即时生效（无需重建连接）
_cfg51_failsoft = _SC51.from_dict({
    "server": {"server_name": "S51"},
    "target_sessions": ["umo:GroupMessage:9"],
})
_ctx51_failsoft = _Ctx51()
_pi51_failsoft = _make_plugin51({"S51": _cfg51_failsoft}, _ctx51_failsoft)
assert _pi51_failsoft.apply_soft_config(
    "S51", {"notify_on_connect_fail": "true",
            "notify_on_connect_fail_format": "{server_name} 掉线"}
) is True
assert _cfg51_failsoft.notify_on_connect_fail is True
assert _cfg51_failsoft.render_connect_fail_notice() == "S51 掉线", \
    _cfg51_failsoft.render_connect_fail_notice()
asyncio.run(_pi51_failsoft._make_connect_fail_handler("S51")("x"))
assert _ctx51_failsoft.sent == [("umo:GroupMessage:9", "S51 掉线")], \
    _ctx51_failsoft.sent

# 反向模式：已建立连接断开 → 触发失败通知；重新连上后再次断开重新通知
class _Ws51:
    async def close(self, *a, **k):
        pass

    def __aiter__(self):
        return self

    async def __anext__(self):
        raise StopAsyncIteration


_fail_calls51r = []


async def _on_fail51r(reason):
    _fail_calls51r.append(reason)


_qc51r = _QQC51(
    _SC51.from_dict({
        "server": {"server_name": "S51r", "ws_mode": "reverse"},
        # 静默期 0 = 断线立即上报（旧行为），便于逐次断言回调
        "connect_fail_notify_delay": 0,
    }),
    on_connect_fail=_on_fail51r,
)
_qc51r._running = True
asyncio.run(_qc51r.attach_reverse_connection(_Ws51()))
assert _fail_calls51r == ["鹊桥连接已断开"], _fail_calls51r
asyncio.run(_qc51r.attach_reverse_connection(_Ws51()))
assert _fail_calls51r == ["鹊桥连接已断开", "鹊桥连接已断开"], _fail_calls51r

# 正向模式初次连不上：真实重连循环里也只在第一次失败时通知
import astrbot_plugin_minecraft_queqiao.core.queqiao_client as _qqmod51

_fail_calls51f = []


async def _on_fail51f(reason):
    _fail_calls51f.append(reason)


_qc51f = _QQC51(
    _SC51.from_dict({
        "server": {"server_name": "S51fwd"},
        "connect_fail_notify_delay": 0,
    }),
    on_connect_fail=_on_fail51f,
)
_attempts51f = []


async def _backoff51f():
    _attempts51f.append(1)
    if len(_attempts51f) >= 3:
        _qc51f._running = False


_qc51f._backoff = _backoff51f
_orig_connect51 = _qqmod51.websockets.connect


def _refused51(*a, **k):
    raise OSError("Connection refused")


_qqmod51.websockets.connect = _refused51
try:
    asyncio.run(_qc51f.start())
finally:
    _qqmod51.websockets.connect = _orig_connect51
assert len(_attempts51f) == 3, _attempts51f
assert _fail_calls51f == ["Connection refused"], _fail_calls51f

# ServerInstance 把 on_connect_fail 正确透传给底层客户端
from astrbot_plugin_minecraft_queqiao.core.server_manager import (
    ServerInstance as _SI51,
)
_inst_fail51 = []


async def _inst_on_fail51(reason):
    _inst_fail51.append(reason)


_si51 = _SI51(
    _SC51.from_dict({"server": {"server_name": "S51i"}}),
    on_connect_fail=_inst_on_fail51,
)
assert _si51.client.on_connect_fail is not None
_si51.client._running = True
asyncio.run(_si51.client._notify_failure("instance-wiring"))
assert _inst_fail51 == ["instance-wiring"], _inst_fail51

# (g) 面板软更新：开关与文案模板即时生效（无需重建连接）
_cfg51_soft = _SC51.from_dict({
    "server": {"server_name": "S51"},
    "target_sessions": ["umo:GroupMessage:9"],
})
_ctx51_soft = _Ctx51()
_pi51_soft = _make_plugin51({"S51": _cfg51_soft}, _ctx51_soft)
assert _pi51_soft.apply_soft_config(
    "S51", {"notify_on_connect": True, "notify_on_connect_format": "{server_name} 上线"}
) is True
assert _cfg51_soft.notify_on_connect is True
assert _cfg51_soft.render_connect_notice() == "S51 上线", \
    _cfg51_soft.render_connect_notice()
asyncio.run(_pi51_soft._make_connect_handler("S51")())
assert _ctx51_soft.sent == [("umo:GroupMessage:9", "S51 上线")], _ctx51_soft.sent

# (i) 断连静默期：期间连回完全不通知（不发失败、也不发恢复），超时才报一次
_deb_calls51 = []


async def _on_fail_deb51(reason):
    _deb_calls51.append(reason)


async def _debounce51():
    qc = _QQC51(
        _SC51.from_dict({
            "server": {"server_name": "S51deb"},
            "connect_fail_notify_delay": 1,
        }),
        on_connect_fail=_on_fail_deb51,
    )
    qc._running = True
    # 抖动：0.2 秒后连回 → 静默期内取消计时，过期也不得通知
    await qc._on_lost(ConnectionError("抖动"))
    await asyncio.sleep(0.2)
    await qc._on_established(None)
    await asyncio.sleep(1.1)
    assert _deb_calls51 == [], f"静默期内连回不得通知: {_deb_calls51}"
    # 真断：静默期内不得提前通知，到期后才报一次
    await qc._on_lost(ConnectionError("真断"))
    await asyncio.sleep(0.4)
    assert _deb_calls51 == [], f"静默期内不得提前通知: {_deb_calls51}"
    await asyncio.sleep(0.8)
    assert _deb_calls51 == ["真断"], _deb_calls51
    # 同一轮故障继续失败：不重复上报
    await qc._on_lost(ConnectionError("真断 again"))
    await asyncio.sleep(1.1)
    assert _deb_calls51 == ["真断"], f"同一轮故障只报一次: {_deb_calls51}"
    # 连回后下一轮重新计时、重新上报
    await qc._on_established(None)
    await qc._on_lost(ConnectionError("第二轮"))
    await asyncio.sleep(1.1)
    assert _deb_calls51 == ["真断", "第二轮"], _deb_calls51
    # 主动 stop()：取消计时，之后不得再报
    await qc._on_lost(ConnectionError("正在关闭"))
    await qc.stop()
    await asyncio.sleep(1.1)
    assert _deb_calls51 == ["真断", "第二轮"], f"stop 后不得通知: {_deb_calls51}"
    assert qc._fail_notice_task is None, "stop() 必须清空静默期计时任务"


asyncio.run(_debounce51())

# 静默期计时期间即使重连次数耗尽（_running=False）也仍应上报（确定长期离线）
_exh_calls51 = []


async def _on_fail_exh51(reason):
    _exh_calls51.append(reason)


async def _exhausted51():
    qc = _QQC51(
        _SC51.from_dict({
            "server": {"server_name": "S51exh"},
            "connect_fail_notify_delay": 1,
        }),
        on_connect_fail=_on_fail_exh51,
    )
    qc._running = True
    await qc._on_lost(ConnectionError("已放弃"))
    # 模拟重连耗尽：_backoff 达上限后置 _running=False 且 _reconnect_exhausted=True
    qc._running = False
    qc._reconnect_exhausted = True
    await asyncio.sleep(1.1)
    assert _exh_calls51 == ["已放弃"], f"重连耗尽仍须上报: {_exh_calls51}"


asyncio.run(_exhausted51())

# (j) 优雅关闭修复：对端正常 close frame 也按断线处理（旧实现会漏掉且挂住未决请求）
class _Ws51Grace:
    async def close(self, *a, **k):
        pass

    def __aiter__(self):
        return self

    async def __anext__(self):
        raise StopAsyncIteration


class _Ctx51Grace:
    def __init__(self, ws):
        self._ws = ws

    async def __aenter__(self):
        return self._ws

    async def __aexit__(self, *exc):
        return False


_disc_g51 = []
_fail_g51 = []


async def _on_disc_g51(reason):
    _disc_g51.append(reason)


async def _on_fail_g51(reason):
    _fail_g51.append(reason)


_qc51g = _QQC51(
    _SC51.from_dict({
        "server": {"server_name": "S51g"},
        "connect_fail_notify_delay": 0,
    }),
    on_disconnect=_on_disc_g51,
    on_connect_fail=_on_fail_g51,
)
_attempts_g51 = []


async def _backoff_g51():
    _attempts_g51.append(1)
    _qc51g._running = False


_qc51g._backoff = _backoff_g51
_fut_g51 = None


async def _run_g51():
    global _fut_g51
    _qc51g._running = True
    _fut_g51 = asyncio.get_running_loop().create_future()
    _qc51g._pending["echo-grace"] = _fut_g51
    await _qc51g._run_forward()


_orig_connect51g = _qqmod51.websockets.connect
_qqmod51.websockets.connect = lambda *a, **k: _Ctx51Grace(_Ws51Grace())
try:
    asyncio.run(_run_g51())
finally:
    _qqmod51.websockets.connect = _orig_connect51g
assert _fut_g51 is not None and _fut_g51.done(), "对端正常关闭后未决请求必须被清理"
assert isinstance(_fut_g51.exception(), ConnectionError), _fut_g51.exception()
assert _disc_g51 == ["对端关闭了连接"], _disc_g51
assert _fail_g51 == ["对端关闭了连接"], _fail_g51
assert _qc51g._connected is False and _qc51g._ws is None
assert _qc51g._pending == {}, _qc51g._pending
assert _attempts_g51 == [1], _attempts_g51

# (k) 反向替换竞态：被新连接替换的旧连接收尾不得误判断开
_disc_k51 = []
_fail_k51 = []


async def _on_disc_k51(reason):
    _disc_k51.append(reason)


async def _on_fail_k51(reason):
    _fail_k51.append(reason)


async def _replace_k51():
    qc = _QQC51(
        _SC51.from_dict({
            "server": {"server_name": "S51k", "ws_mode": "reverse"},
        }),
        on_disconnect=_on_disc_k51,
        on_connect_fail=_on_fail_k51,
    )
    qc._running = True
    new_ws, old_ws = _Ws51(), _Ws51()
    qc._ws = new_ws
    qc._connected = True
    fut = asyncio.get_running_loop().create_future()
    qc._pending["echo-replace"] = fut
    # 旧连接收尾：已被替换，必须完全忽略（不回调、不清未决请求、不唤醒等待者）
    await qc._finish_reverse_connection(old_ws)
    assert qc._connected is True, "旧连接收尾不得改动当前连接状态"
    assert qc._pending.get("echo-replace") is fut, "旧连接收尾不得判死新连接的未决请求"
    assert _disc_k51 == [] and _fail_k51 == []
    assert qc._client_gone.is_set() is False
    # 当前连接收尾：正常断线
    await qc._finish_reverse_connection(new_ws)
    assert qc._connected is False
    assert qc._pending == {}
    assert fut.done() and isinstance(fut.exception(), ConnectionError)
    assert qc._client_gone.is_set() is True
    assert _disc_k51 == ["鹊桥连接已断开"], _disc_k51
    return qc


_qc51k = asyncio.run(_replace_k51())
assert _qc51k._last_disconnect_reason == "鹊桥连接已断开", _qc51k._last_disconnect_reason

# (h) schema 守卫：四项在模板项顶层、默认值与代码一致、hint 说明占位符
_sh51 = json.loads(pathlib.Path(__file__).with_name("_conf_schema.json")
                   .read_text(encoding="utf-8"))
_items51 = _sh51["mc_servers"]["templates"]["server"]["items"]
_notify51 = _items51["notify"]
assert _notify51["type"] == "object", "连接通知应独立成一个对象（同类配置放一起）"
_n51 = _notify51["items"]
assert _n51["on_connect"]["type"] == "bool"
assert _n51["on_connect"]["default"] is False
assert _n51["on_connect_format"]["type"] == "text", \
    "多行文案在 AstrBot 配置页需用 text 类型渲染为多行输入框"
assert _n51["on_connect_format"]["default"] == _DCN51
assert "多行" in _n51["on_connect_format"]["hint"]
assert "{display_name}" in _n51["on_connect_format"]["hint"]
assert _n51["on_connect_fail"]["type"] == "bool"
assert _n51["on_connect_fail"]["default"] is False
assert _n51["on_connect_fail_format"]["type"] == "text", \
    "多行文案在 AstrBot 配置页需用 text 类型渲染为多行输入框"
assert _n51["on_connect_fail_format"]["default"] == _DCNF51
assert "多行" in _n51["on_connect_fail_format"]["hint"]
assert "{display_name}" in _n51["on_connect_fail_format"]["hint"]
# 断连静默期：整数秒，默认 60，与代码默认一致，hint 说明 0=立即通知
assert _n51["fail_delay"]["type"] == "int", \
    "AstrBot 配置页只认 int，写成 integer 会被当成文本输入框"
assert _n51["fail_delay"]["default"] == _DCFND51
assert "秒" in _n51["fail_delay"]["hint"]
assert "0" in _n51["fail_delay"]["hint"]
# 旧扁平位置不得残留同名键（迁移后只保留分组一处）
for _stale51 in ("notify_on_connect", "notify_on_connect_format",
                 "notify_on_connect_fail", "notify_on_connect_fail_format",
                 "connect_fail_notify_delay", "slp_address"):
    assert _stale51 not in _items51, f"旧扁平键 {_stale51} 应已迁入 notify 分组"
    assert _stale51 not in _msg_items(_items51)
print("OK  默认关闭 / 模板渲染防异常 / 连接回调逐会话发送 / 失败隔离 / "
      "同一轮故障只通知首次失败 / 断连静默期（期间连回不通知）/ "
      "优雅关闭按断线处理 / 反向替换不误报 / 软更新即时生效 / schema 同步")

print("\n=== 52. 图床检测三色分级（PNG 探针 + 产物格式嗅探） ===")
import pathlib as _pl52
import tempfile as _tf52
from astrbot_plugin_minecraft_queqiao.core.constants import (
    CHATIMAGE_SUPPORTED_FORMATS as _CIF52,
)
from astrbot_plugin_minecraft_queqiao.services.image_host import (
    sniff_image_format as _sniff52,
    guess_image_content_type as _ctype52,
)
from astrbot_plugin_minecraft_queqiao.services import image_bed as _ibmod52
from astrbot_plugin_minecraft_queqiao.services.image_bed import (
    TEST_IMAGE_PNG as _PNG52,
    format_from_url as _fmturl52,
    is_chatimage_compatible as _compat52,
)

# (a) 探针就是真正发出去的那张图：必须是 PNG；webp 探针已移除（灌进去的是
# webp 就说明测的不是真实链路）
assert _sniff52(_PNG52) == "png", "PNG 探针图魔数不对"
assert _ctype52(_PNG52) == "image/png"
assert not hasattr(_ibmod52, "TEST_IMAGE_WEBP"), \
    "检测只发一张 PNG，不应再保留 webp 探针"

# (b) 魔数嗅探：一张图是什么格式只认字节，不认后缀（图床常把图存成 .png 却
# 返回 webp 字节，也会把 PNG 转成 webp 后用 .webp 后缀）
assert _sniff52(b"\xff\xd8\xff\xe0" + b"\x00" * 8) == "jpeg"
assert _sniff52(b"GIF89a" + b"\x00" * 8) == "gif"
assert _sniff52(b"BM" + b"\x00" * 10) == "bmp"
assert _sniff52(b"\x00\x00\x01\x00" + b"\x00" * 8) == "ico"
assert _sniff52(b"RIFF\x00\x00\x00\x00WEBP" + b"\x00" * 8) == "webp"
assert _sniff52(b"RIFF\x00\x00\x00\x00AVIF" + b"\x00" * 8) == "avif"
assert _sniff52(b"not-an-image") == "", "无法识别的字节必须返回空串"
assert _ctype52(b"not-an-image") == "application/octet-stream"

# (c) URL 扩展名兜底：回读失败时靠它判断，忽略 query/fragment
assert _fmturl52("https://x/a.webp") == "webp"
assert _fmturl52("https://x/a.PNG?t=1") == "png"
assert _fmturl52("https://x/a.jpg") == "jpeg"
assert _fmturl52("https://x/a.jpeg#f") == "jpeg"
assert _fmturl52("https://x/img/ABCDEF") == "", "无扩展名（内置 HTTP 服务）必须返回空串"
assert _fmturl52("https://x/a/") == ""

# (d) ChatImage 支持清单：官方只认 png/jpg/jpeg/jfif/gif/ico/bmp
for _f52 in ("png", "jpeg", "jfif", "gif", "ico", "bmp"):
    assert _f52 in _CIF52, f"ChatImage 支持格式清单缺少 {_f52}"
assert "webp" not in _CIF52 and "avif" not in _CIF52, "webp/avif 不在 ChatImage 支持清单内"
assert _compat52("png") and _compat52("gif") and _compat52("bmp")
assert not _compat52("webp") and not _compat52("avif")
assert _compat52(""), "格式未知时不得判为不兼容（避免误报黄灯）"

# (e) 三档结论端到端：同一份条目列表里同时出现 绿/黄/红
_tmp52 = _pl52.Path(_tf52.mkdtemp(prefix="queqiao_ibed52_"))
_conf52 = {
    "enable_image_upload": True,
    "image_upload_timeout": 30,
    "mc_servers": [],
    "image_upload_services": [
        {"__template_key": "custom", "enabled": True, "name": "原样",
         "upload_url": "https://a.example/u", "response": "text"},
        {"__template_key": "custom", "enabled": True, "name": "转webp",
         "upload_url": "https://b.example/u", "response": "text"},
        {"__template_key": "custom", "enabled": True, "name": "无后缀",
         "upload_url": "https://c.example/u", "response": "text"},
        {"__template_key": "custom", "enabled": True, "name": "宕机",
         "upload_url": "https://d.example/u", "response": "text"},
    ],
}

class _Up52:
    """按 mode 模拟四类图床：原样存 PNG / 转成 webp / 无扩展名产物 / 宕机。"""

    def __init__(self, mode):
        self.mode = mode
        self.seen = []

    async def upload(self, data):
        self.seen.append(data[:4])
        if self.mode == "ok":
            return "https://img.example/ok.png", ""
        if self.mode == "webp":
            return "https://img.example/a.webp", ""
        if self.mode == "noext":
            return "https://img.example/nox", ""
        return None, "HTTP 500"

async def _fake_inspect52(url):
    """产物格式回读桩：按 URL 给格式（离线自检不得真发 HTTP）。"""
    if url.endswith(".webp"):
        return "webp", ""
    if url.endswith(".png"):
        return "png", ""
    return "", "未能回读产物格式（未知图片格式）"

_plugin52 = _FakePlugin29(_conf52, str(_tmp52))
_imagebed52 = _FakeImageBed29(uploaders=("原样", "转webp", "无后缀", "宕机"))
_imagebed52.uploaders = [_Up52("ok"), _Up52("webp"), _Up52("noext"), _Up52("down")]
_wac52 = _WAC29(
    _Ctx29(), _SM29(), None, _imagebed52, None,
    {}, None, None, None, _plugin52,
)
_wac52._inspect_served_image = _fake_inspect52
_data52 = asyncio.run(_wac52.test_image_bed_upload())["data"]
assert _data52["counts"] == {"ok": 2, "warn": 1, "fail": 1, "inactive": 0}, _data52["counts"]
assert _data52["level"] == "ok" and _data52["ok"] is True, _data52
_rows52 = {r["name"]: r for r in _data52["results"]}
# 绿：产物是 PNG，ChatImage 能显示
assert _rows52["原样"]["level"] == "ok" and _rows52["原样"]["ok"] is True
assert _rows52["原样"]["format"] == "png" and _rows52["原样"]["reason"] == ""
# 黄：图床把 PNG 转成了 webp → 传得上去，但游戏里显示不出来
assert _rows52["转webp"]["level"] == "warn" and _rows52["转webp"]["ok"] is True
assert _rows52["转webp"]["url"] == "https://img.example/a.webp", _rows52["转webp"]
assert _rows52["转webp"]["format"] == "webp"
_reason52 = _rows52["转webp"]["reason"]
assert "传入的是 PNG" in _reason52 and "输出为 webp" in _reason52, _reason52
assert "ChatImage 不支持 webp" in _reason52 and "显示不出来" in _reason52, _reason52
# 绿：产物无扩展名、回读不到格式 → 按「未知即兼容」处理，不误报黄灯
assert _rows52["无后缀"]["level"] == "ok" and _rows52["无后缀"]["ok"] is True
assert _rows52["无后缀"]["format"] == ""
assert "未能回读" in _rows52["无后缀"]["note"], _rows52["无后缀"]
# 红：上传直接失败
assert _rows52["宕机"]["level"] == "fail" and _rows52["宕机"]["ok"] is False
assert _rows52["宕机"]["format"] == ""
assert _data52["failures"] == ["宕机: HTTP 500"], _data52["failures"]
assert len(_data52["warnings"]) == 1 and "转webp: " in _data52["warnings"][0], \
    _data52["warnings"]

# 每条目只上传一次，且发出去的确实是 PNG 探针字节
for _u52 in _imagebed52.uploaders:
    assert _u52.seen == [b"\x89PNG"], f"每条目应只发一次 PNG 探针，实际 {_u52.seen}"

# 汇总额外口径：未启用/未生效条目单独计入 inactive，不得混进「不可用」
_plugin52.config["image_upload_services"][3]["enabled"] = False  # 「宕机」关掉
_data52_off = asyncio.run(_wac52.test_image_bed_upload())["data"]
assert _data52_off["counts"] == {"ok": 2, "warn": 1, "fail": 0, "inactive": 1}, \
    _data52_off["counts"]
assert _data52_off["failures"] == [], "未启用条目不得进 failures"
assert _data52_off["results"][3]["active"] is False
_plugin52.config["image_upload_services"][3]["enabled"] = True

# 单条目（index）路径必须给出同构的结论：黄灯条目 ok=True 但 level=warn
async def _fake_json52(default=None):
    return {"index": 1}
_wa52mod = __import__(
    "astrbot_plugin_minecraft_queqiao.services.web_api", fromlist=["*"]
)
_orig_json52 = _wa52mod.request.json
_wa52mod.request.json = _fake_json52
try:
    _one52 = asyncio.run(_wac52.test_image_bed_upload())["data"]
finally:
    _wa52mod.request.json = _orig_json52
assert _one52["level"] == "warn" and _one52["ok"] is True, _one52
assert _one52["counts"] == {"ok": 0, "warn": 1, "fail": 0, "inactive": 0}, _one52["counts"]
assert _one52["results"][0]["name"] == "转webp"
assert _one52["results"][0]["level"] == "warn"

# (f) 前端三色渲染：状态文案/CSS 类/汇总计数必须齐活
_dash52 = _pl52.Path(__file__).with_name("views") / "dashboard"
_js52 = (_dash52 / "app.js").read_text(encoding="utf-8")
_css52 = (_dash52 / "style.css").read_text(encoding="utf-8")
_html52 = (_dash52 / "index.html").read_text(encoding="utf-8")
assert "_testRowLevel" in _js52, "前端缺少档位归一方法（旧响应 ok 兜底）"
assert "row-${level}" in _js52, "状态徽章未按档位着色"
assert "产物受限" in _js52, "状态文案缺少「产物受限」"
assert "webp 受限" not in _js52, "旧文案「webp 受限」应已改为产物口径"
assert "ib-item-test-result ${level}" in _js52, "条目结果容器未按档位着色"
assert "counts.warn" in _js52, "全量测试汇总未统计黄灯"
assert "ib-test-result warn" in _js52, "全量汇总容器未支持黄灯样式"
for _c52 in (".ib-test-result.warn", ".ib-item-test-result.warn",
             ".ib-test-row-status.row-warn"):
    assert _c52 in _css52, f"CSS 缺少黄灯样式 {_c52}"
assert "--mc-yellow" in _css52, "黄灯样式必须走主题的 mc-yellow 变量"
assert "黄=图床把图片转成了 webp" in _html52, \
    "「🧪 测试上传」按钮提示未说明三色含义"

# (g) README 双向同步：中文权威版写清 webp 限制与三色，英文版跟随
_readme52 = _pl52.Path(__file__).with_name("README.md").read_text(encoding="utf-8")
_readme_en52 = _pl52.Path(__file__).with_name("README_en.md").read_text(encoding="utf-8")
assert "webp" in _readme52.lower(), "README 未说明 ChatImage 不支持 webp"
assert "绿" in _readme52 and "黄" in _readme52 and "红" in _readme52, \
    "README 未说明图床检测三色含义"
assert "只传一张 PNG" in _readme52, "README 未说明检测只发 PNG 探针"
assert "webp" in _readme_en52.lower() and "yellow" in _readme_en52.lower(), \
    "README_en 未同步 webp 限制与三色说明"

# (h) 版本号五处同步：metadata / register / 两份 README 徽章 / CHANGELOG 标题
_ver52 = next(
    line.split(":", 1)[1].strip()
    for line in _pl52.Path(__file__).with_name("metadata.yaml")
    .read_text(encoding="utf-8").splitlines()
    if line.startswith("version:")
)
assert f'"{_ver52}"' in _pl52.Path(__file__).with_name("main.py").read_text(encoding="utf-8"), \
    f"main.py register() 版本号未与 metadata 同步（{_ver52}）"
assert f"version-{_ver52}" in _readme52 and f"version-{_ver52}" in _readme_en52, \
    f"README 版本徽章未同步（{_ver52}）"
_chg52 = _pl52.Path(__file__).with_name("CHANGELOG.md").read_text(encoding="utf-8")
assert f"## {_ver52} (" in _chg52, f"CHANGELOG 缺少 {_ver52} 版本段"

print("OK  探针图真伪(PNG·无 webp 探针) / 魔数嗅探(含 avif·未知) / URL 扩展名兜底 / "
      "ChatImage 支持清单 / 三档端到端(绿·黄·红·未知不误报) / 每条目只发一次 PNG / "
      "单条目同构 / 前端三色与 README 同步")

print("\n=== 58. 免打扰（安静时段 + 项目多选框） ===")
from datetime import datetime as _dt58, timedelta as _td58

from astrbot_plugin_minecraft_queqiao.core.constants import (
    DEFAULT_QUIET_HOURS_ENABLED as _DQHE_EN58,
    DEFAULT_QUIET_HOURS_END as _DQHE58,
    DEFAULT_QUIET_HOURS_ITEMS as _DQHI58,
    DEFAULT_QUIET_HOURS_START as _DQHS58,
    QUIET_HOURS_ITEM_KEYS as _QIK58,
    QUIET_ITEM_ACHIEVEMENT as _QIA58,
    QUIET_ITEM_CHAT as _QIC58,
    QUIET_ITEM_CONNECT as _QICON58,
    QUIET_ITEM_CONNECT_FAIL as _QICONF58,
    QUIET_ITEM_DEATH as _QID58,
    QUIET_ITEM_JOIN_LEAVE as _QIJL58,
)

# (a) 默认值：关闭 + 23:00~08:00 + 只静音通知类（与 schema 默认一致，第 22 组另查）
_c58a = ServerConfig.from_dict({})
assert _DQHE_EN58 is False
assert _c58a.quiet_hours_enabled is False
assert _c58a.quiet_hours_start == _DQHS58 == "23:00"
assert _c58a.quiet_hours_end == _DQHE58 == "08:00"
assert _QIK58 == ("chat", "join_leave", "death", "achievement", "connect", "connect_fail")
assert _c58a.quiet_hours_items == list(_DQHI58) == list(_QIK58[2:]), \
    "默认只勾通知类，聊天/进出默认不静音"
assert _c58a.quiet_window() is None, "默认关闭时不应返回时段"

# 字符串布尔 / 空白 strip / 逗号分隔与 JSON 列表 / 未知 key 丢弃 / 固定顺序
_c58b = ServerConfig.from_dict({
    "quiet_hours_enabled": "true",
    "quiet_hours_start": " 22:30 ",
    "quiet_hours_end": "6:05",
    "quiet_hours_items": "connect_fail, death, bogus",
})
assert _c58b.quiet_hours_enabled is True
assert _c58b.quiet_hours_start == "22:30" and _c58b.quiet_hours_end == "6:05"
assert _c58b.quiet_hours_items == ["death", "connect_fail"], _c58b.quiet_hours_items
_c58c = ServerConfig.from_dict({"quiet_hours_items": '["achievement","chat"]'})
assert _c58c.quiet_hours_items == ["chat", "achievement"], "顺序必须按 QUIET_HOURS_ITEMS"
_c58d = ServerConfig.from_dict({"quiet_hours_items": ["bogus"]})
assert _c58d.quiet_hours_items == [], "全未知项目应清空"
_c58e = ServerConfig.from_dict({"quiet_hours_items": []})
assert _c58e.quiet_hours_items == [], "显式清空 = 什么都不静音"
assert ServerConfig.from_dict({"quiet_hours_start": None}).quiet_hours_start == _DQHS58
assert ServerConfig.from_dict({"quiet_hours_end": "   "}).quiet_hours_end == _DQHE58

# (b) 时间解析与窗口判定
assert ServerConfig.parse_hhmm("23:00") == 1380
assert ServerConfig.parse_hhmm("7:30") == 450
assert ServerConfig.parse_hhmm("00:00") == 0
for _bad58 in ("25:00", "12:60", "abc", "", "12", "12:5", None):
    assert ServerConfig.parse_hhmm(_bad58) is None, _bad58
# 非跨零点 12:00~14:00
_c58day = ServerConfig.from_dict({
    "quiet_hours_enabled": True,
    "quiet_hours_start": "12:00",
    "quiet_hours_end": "14:00",
})
assert _c58day.quiet_window() == (720, 840)
assert _c58day.is_quiet_now(_dt58(2026, 10, 19, 12, 0)) is True, "起点含"
assert _c58day.is_quiet_now(_dt58(2026, 10, 19, 13, 59)) is True
assert _c58day.is_quiet_now(_dt58(2026, 10, 19, 14, 0)) is False, "终点不含"
assert _c58day.is_quiet_now(_dt58(2026, 10, 19, 11, 59)) is False
# 跨零点 23:00~08:00
_c58night = ServerConfig.from_dict({
    "quiet_hours_enabled": "true",
    "quiet_hours_start": "23:00",
    "quiet_hours_end": "08:00",
})
assert _c58night.is_quiet_now(_dt58(2026, 10, 19, 23, 30)) is True
assert _c58night.is_quiet_now(_dt58(2026, 10, 19, 0, 30)) is True
assert _c58night.is_quiet_now(_dt58(2026, 10, 19, 7, 59)) is True
assert _c58night.is_quiet_now(_dt58(2026, 10, 19, 8, 0)) is False
assert _c58night.is_quiet_now(_dt58(2026, 10, 19, 22, 59)) is False
# 关闭 / 起止相同 / 非法时间 = 永不静音（不静默失败，也不误伤全天）
_c58off = ServerConfig.from_dict({"quiet_hours_enabled": False,
                                  "quiet_hours_start": "00:00",
                                  "quiet_hours_end": "23:59"})
assert _c58off.is_quiet_now(_dt58(2026, 10, 19, 12, 0)) is False
_c58same = ServerConfig.from_dict({"quiet_hours_enabled": True,
                                   "quiet_hours_start": "08:00",
                                   "quiet_hours_end": "08:00"})
assert _c58same.quiet_window() is None and _c58same.is_quiet_now() is False, \
    "起止相同视为未配置"
_c58bad = ServerConfig.from_dict({"quiet_hours_enabled": True,
                                  "quiet_hours_start": "25:00",
                                  "quiet_hours_end": "08:00"})
assert _c58bad.quiet_window() is None and _c58bad.is_quiet_now() is False

# (c) quiet_suppresses：未勾选的类型不受时段影响
_c58s = ServerConfig.from_dict({
    "quiet_hours_enabled": True,
    "quiet_hours_start": "12:00",
    "quiet_hours_end": "14:00",
    "quiet_hours_items": ["chat", "connect"],
})
_mid58 = _dt58(2026, 10, 19, 13, 0)
assert _c58s.quiet_suppresses(_QIC58, _mid58) is True
assert _c58s.quiet_suppresses(_QICON58, _mid58) is True
assert _c58s.quiet_suppresses(_QID58, _mid58) is False, "未勾选的类型不得被静音"
assert _c58s.is_quiet_now(_mid58) is True

# (d) 事件 → 免打扰项目 key
assert MessageBridge.quiet_item_for_event(chat) == _QIC58
assert MessageBridge.quiet_item_for_event(join) == _QIJL58
quit_ev58 = QueQiaoEvent.from_dict({"event_name": "PlayerQuitEvent",
                                    "player": {"nickname": "Alice"}})
assert MessageBridge.quiet_item_for_event(quit_ev58) == _QIJL58
death_ev58 = QueQiaoEvent.from_dict({"event_name": "PlayerDeathEvent",
                                     "player": {"nickname": "Alice"}})
assert MessageBridge.quiet_item_for_event(death_ev58) == _QID58
ach_ev58 = QueQiaoEvent.from_dict({"event_name": "PlayerAchievementEvent",
                                   "player": {"nickname": "Alice"},
                                   "title": "Stone Age"})
assert MessageBridge.quiet_item_for_event(ach_ev58) == _QIA58
assert MessageBridge.quiet_item_for_event(
    QueQiaoEvent.from_dict({"event_name": "PlayerCommandEvent",
                            "player": {"nickname": "Alice"}})) is None, \
    "覆盖不到的事件不受免打扰影响"


def _window58():
    """构造一个覆盖「此刻」的时段，避免测试依赖具体执行时间。"""
    _now = _dt58.now()
    return (
        (_now - _td58(hours=1)).strftime("%H:%M"),
        (_now + _td58(hours=1)).strftime("%H:%M"),
    )


class _Ctx58:
    def __init__(self):
        self.sent = []

    async def send_message(self, umo, chain):
        self.sent.append(umo)
        return True


_ws58, _we58 = _window58()
_cfgf58 = ServerConfig.from_dict({
    "server": {"server_name": "S58"},
    "quiet_hours_enabled": True,
    "quiet_hours_start": _ws58,
    "quiet_hours_end": _we58,
    "quiet_hours_items": ["chat", "death", "join_leave"],
    "message": {
        "target_sessions": ["umo:GroupMessage:58"],
        "forward_chat_to_astrbot": True,
        "forward_death_to_astrbot": True,
        "forward_join_leave_to_astrbot": True,
    },
})
_br58 = MessageBridge(_Ctx58())
_br58.register_server(_cfgf58)
# 聊天 / 死亡 / 进出：时段内命中勾选类型 → 不转发（返回 False 且一条都没发）
assert asyncio.run(_br58.forward_event("S58", _cfgf58, chat)) is False
assert asyncio.run(_br58.forward_event("S58", _cfgf58, death_ev58)) is False
assert asyncio.run(_br58.forward_event("S58", _cfgf58, join)) is False
assert _br58.context.sent == [], "免打扰时段内不得发到任何会话"
# 未勾选的类型（成就）照常转发
_cfgf58.quiet_hours_items = ["chat"]
assert asyncio.run(_br58.forward_event("S58", _cfgf58, death_ev58)) is True
assert len(_br58.context.sent) == 1
# 关闭免打扰 → 聊天恢复转发
_cfgf58.quiet_hours_enabled = False
assert asyncio.run(_br58.forward_event("S58", _cfgf58, chat)) is True
assert len(_br58.context.sent) == 2

# (e) 连接通知门禁（main._notify_server_online / _notify_server_fail）
from astrbot_plugin_minecraft_queqiao.main import (
    MinecraftQueQiaoPlugin as _P58,
)

_dum58 = _P58.__new__(_P58)
_sent58 = []


async def _fake_send58(config, text):
    _sent58.append(text)
    return 1


_dum58._send_text_to_sessions = _fake_send58
_cfgn58 = ServerConfig.from_dict({
    "server": {"server_name": "S58n"},
    "notify_on_connect": True,
    "notify_on_connect_fail": True,
    "quiet_hours_enabled": True,
    "quiet_hours_start": _ws58,
    "quiet_hours_end": _we58,
    "quiet_hours_items": ["connect"],
})
_dum58._configs = {"S58n": _cfgn58}
asyncio.run(_P58._notify_server_online(_dum58, "S58n"))
assert _sent58 == [], "免打扰时段内连通通知应静音"
asyncio.run(_P58._notify_server_fail(_dum58, "S58n"))
assert len(_sent58) == 1, "连接失败通知未勾选，应照常发送"
assert "🔴" in _sent58[0] and "连接失败" in _sent58[0], _sent58
_cfgn58.quiet_hours_items = ["connect", "connect_fail"]
asyncio.run(_P58._notify_server_fail(_dum58, "S58n"))
assert len(_sent58) == 1, "勾选后连接失败通知同样静音"
_cfgn58.quiet_hours_items = []
asyncio.run(_P58._notify_server_online(_dum58, "S58n"))
assert len(_sent58) == 2 and "🟢" in _sent58[1], "未勾选项目不得拦连通通知"
# 开关关闭时依旧不发送（免打扰不改原有开关语义）
_cfgn58.notify_on_connect = False
asyncio.run(_P58._notify_server_online(_dum58, "S58n"))
assert len(_sent58) == 2

# (f) schema：4 个条目 + 类型/默认值/hint，且不得落进 message 子对象
_schema58 = json.loads(
    pathlib.Path(__file__).with_name("_conf_schema.json").read_text(encoding="utf-8")
)
_items58 = _schema58["mc_servers"]["templates"]["server"]["items"]
_qh58 = _items58["quiet_hours"]
assert _qh58["type"] == "object", "免打扰应独立成一个对象（同类配置放一起）"
_qh_items58 = _qh58["items"]
for _k58, _t58 in (
    ("enabled", "bool"),
    ("start", "string"),
    ("end", "string"),
    ("items", "list"),
):
    assert _k58 in _qh_items58, f"schema 缺少 quiet_hours.{_k58}"
    assert _qh_items58[_k58]["type"] == _t58, f"quiet_hours.{_k58} 类型错误"
    assert _qh_items58[_k58]["default"] == getattr(
        ServerConfig.from_dict({}), "quiet_hours_" + _k58
    ), f"quiet_hours.{_k58} 默认值与代码不一致"
    assert _qh_items58[_k58]["hint"].strip(), f"quiet_hours.{_k58} 缺少 hint"
for _stale58 in ("quiet_hours_enabled", "quiet_hours_start",
                 "quiet_hours_end", "quiet_hours_items"):
    assert _stale58 not in _items58, f"旧扁平键 {_stale58} 应已迁入 quiet_hours 分组"
    assert _stale58 not in _msg_items(_items58)
assert "23:00" in _qh_items58["start"]["hint"]
assert _qh_items58["items"]["default"] == list(_DQHI58)
# AstrBot 插件配置页据 render_type=checkbox + options/labels 渲染多选框，
# 三者必须与 QUIET_HOURS_ITEMS 顺序一一对应，否则前端会串位
_qitems58 = _qh_items58["items"]
assert _qitems58.get("render_type") == "checkbox", _qitems58.get("render_type")
assert _qitems58.get("options") == list(_QIK58), _qitems58.get("options")
assert isinstance(_qitems58.get("labels"), list) and len(_qitems58["labels"]) == len(
    _QIK58
), _qitems58.get("labels")

print("OK  默认值/解析/跨零点窗口/事件映射/转发门禁/通知门禁/schema 全部通过")

# ---- 第 59 组：连通通知的「真启动」判定（抖动不误报）----
print("\n=== 59. 连通通知的真启动判定（抖动静默） ===")

from astrbot_plugin_minecraft_queqiao.services import connect_watch as _cw59
from astrbot_plugin_minecraft_queqiao.services.connect_watch import (
    VERDICT_DOWNTIME as _VD59,
    VERDICT_FIRST_CONNECT as _VF59,
    VERDICT_SERVER_ALIVE as _VA59,
    VERDICT_SERVER_DOWN as _VDN59,
    ConnectWatch as _CW59,
)
from astrbot_plugin_minecraft_queqiao.services.slp_ping import (
    parse_host_port as _php59,
)

# (a) 探测地址解析：容忍空白 / scheme / 路径 / 方括号 IPv6，非法返回 None
assert _php59("") is None and _php59("   ") is None and _php59(":25565") is None
assert _php59("127.0.0.1:25565") == ("127.0.0.1", 25565)
assert _php59("  mc.example.com  ") == ("mc.example.com", 25565)
assert _php59("http://mc.example.com:25570/") == ("mc.example.com", 25570)
assert _php59("[::1]:25566") == ("::1", 25566)
assert _php59("::1") == ("::1", 25565)
assert _php59("host:abc") == ("host", 25565), "端口非数字应按默认端口处理"

# (b) 未配置探测地址：首次连接算真启动，之后按断线时长（<30s 判抖动）
_w59 = _CW59()
assert _w59.verdict("s59") == (True, _VF59, 0.0), "首次连接应发通知"
_w59.outage_started("s59", None)
assert not _w59._tasks, "无探测地址时不得启动探测任务"
_w59._lost_at["s59"] = _cw59.time.monotonic() - 5
_real59, _basis59, _down59 = _w59.verdict("s59")
assert _real59 is False and _basis59 == _VD59, "断线 5 秒应判为抖动"
assert _down59 >= 5
_w59.outage_started("s59", None)
_w59._lost_at["s59"] = _cw59.time.monotonic() - 120
_real59, _basis59, _down59 = _w59.verdict("s59")
assert _real59 is True and _basis59 == _VD59 and _down59 >= 120, "断线超 30 秒应判为真启动"

# (c) SLP 探测结论优先于时长：探到服务器仍在响应 → 抖动；探到连不上 → 真启动
_orig_mcping59 = _cw59.mc_ping
_orig_interval59 = _cw59.CONNECT_NOTIFY_PROBE_INTERVAL
_cw59.CONNECT_NOTIFY_PROBE_INTERVAL = 0  # 测试内不等真实间隔


async def _probe_alive59():
    async def _alive59(host, port, timeout=0.0):
        return object()

    _cw59.mc_ping = _alive59
    _w = _CW59()
    _w.outage_started("s59", ("127.0.0.1", 25565))
    for _ in range(20):
        await asyncio.sleep(0)
    return _w.verdict("s59")


_real59, _basis59, _ = asyncio.run(_probe_alive59())
assert _real59 is False and _basis59 == _VA59, "服务器仍在响应时应判为抖动，不发通知"


async def _probe_down59():
    async def _dead59(host, port, timeout=0.0):
        return None

    _cw59.mc_ping = _dead59
    _w = _CW59()
    _w.outage_started("s59", ("127.0.0.1", 25565))
    for _ in range(10):
        await asyncio.sleep(0)
    return _w.verdict("s59")


_real59, _basis59, _ = asyncio.run(_probe_down59())
assert _real59 is True and _basis59 == _VDN59, "探到服务器失联说明确实重启过"
_cw59.mc_ping = _orig_mcping59
_cw59.CONNECT_NOTIFY_PROBE_INTERVAL = _orig_interval59
# close() 取消未完成的探测任务，不留僵尸
async def _close59():
    async def _hang59(host, port, timeout=0.0):
        await asyncio.sleep(3600)
        return object()

    _cw59.mc_ping = _hang59
    _w = _CW59()
    _w.outage_started("s59", ("127.0.0.1", 25565))
    assert "s59" in _w._tasks, "有探测地址时应启动探测任务"
    _w.close()
    for _ in range(5):
        await asyncio.sleep(0)
    return _w


assert not asyncio.run(_close59())._tasks, "close() 应清空探测任务"
_cw59.mc_ping = _orig_mcping59

# (d) main 侧接线：断线登记断线时刻，连通时按判定结果决定是否发通知
from astrbot_plugin_minecraft_queqiao.main import (
    MinecraftQueQiaoPlugin as _P59,
)


class _M59:
    def record_event(self, *args, **kwargs):
        pass


class _T59:
    def append(self, *args, **kwargs):
        pass


_dum59 = _P59.__new__(_P59)
_sent59 = []


async def _fake_send59(config, text):
    _sent59.append(text)
    return 1


_dum59.metrics = _M59()
_dum59.terminal_logs = _T59()
_dum59._send_text_to_sessions = _fake_send59
_cfg59 = ServerConfig.from_dict({
    "server": {"server_name": "S59n"},
    "notify_on_connect": True,
    "message": {"target_sessions": ["umo:GroupMessage:59"]},
})
_dum59._configs = {"S59n": _cfg59}
_dum59.connect_watch = _CW59()
assert "slp_address" in _P59.SOFT_CONFIG_KEYS, "面板需能热更新探测地址"

asyncio.run(_P59._make_disconnect_handler(_dum59, "S59n")("测试断开"))
assert "S59n" in _dum59.connect_watch._lost_at, "断线回调必须登记断线时刻"
assert not _dum59.connect_watch._tasks, "未配置探测地址时不得起探测任务"
# 抖动重连（5 秒）→ 不发通知
asyncio.run(_P59._notify_server_online(_dum59, "S59n"))
assert _sent59 == [], "断线 5 秒的重连不得发「服务器已启动」"
# 真重启（断线 140 秒）→ 发通知
_dum59.connect_watch.outage_started("S59n", None)
_dum59.connect_watch._lost_at["S59n"] = _cw59.time.monotonic() - 140
asyncio.run(_P59._notify_server_online(_dum59, "S59n"))
assert len(_sent59) == 1 and "🟢" in _sent59[0], _sent59
# 首次连接（无断线记录）→ 仍发通知，保持升级前行为
asyncio.run(_P59._notify_server_online(_dum59, "S59n"))
assert len(_sent59) == 2, "首次连接应发通知"
# 未配置探测地址（空串）也不该崩：slp_target 返回 None
assert _P59._slp_target(_dum59, "S59n") is None
_cfg59.slp_address = " 127.0.0.1:25599 "
assert _P59._slp_target(_dum59, "S59n") == ("127.0.0.1", 25599)

# (e) schema：slp_address 为条目顶层字符串，默认值与代码一致
_schema59 = json.loads(
    pathlib.Path(__file__).with_name("_conf_schema.json").read_text(encoding="utf-8")
)
_items59 = _schema59["mc_servers"]["templates"]["server"]["items"]
_slp59 = _items59["notify"]["items"]["slp_address"]
assert _slp59["type"] == "string"
assert _slp59["default"] == ServerConfig.from_dict({}).slp_address == ""
assert "25565" in _slp59["hint"]
assert "slp_address" not in _items59, "应已迁入 notify 分组"
assert "slp_address" not in _msg_items(_items59)
assert ServerConfig.from_dict({"slp_address": " 1.2.3.4:25566 "}).slp_address == (
    "1.2.3.4:25566"
)

print("OK  探测地址解析/抖动静默/真启动通知/schema 全部通过")


print("\n=== 60. 游戏内 AI 会话（UMO 归属 / 上下文读写 / 重置指令） ===")

from astrbot_plugin_minecraft_queqiao.services import ai_session as _ai60
from astrbot_plugin_minecraft_queqiao.main import (
    MinecraftQueQiaoPlugin as _P60,
)
from astrbot_plugin_minecraft_queqiao.core.constants import (
    AI_SESSION_MODE_GROUP as _MODE_G60,
    AI_SESSION_MODE_PLAYER as _MODE_P60,
    AI_SESSION_MODE_SERVER as _MODE_S60,
)

# (a) 三种 UMO 归属：server 每服一份、group 复用首个目标会话、player 每玩家一份
_cfg60 = SC.from_dict({"server": {"server_name": "S60"},
    "message": {"target_sessions": ["aiocqhttp:GroupMessage:123"]}})
_umo_s = _ai60.resolve_session_umo(_cfg60, "S60", "uuid-a")
assert _umo_s.endswith(":server_S60"), _umo_s
# 同一台服务器的两个玩家在 server 模式下共用一个会话
assert _ai60.resolve_session_umo(_cfg60, "S60", "uuid-b") == _umo_s

_cfg60g = SC.from_dict({"server": {"server_name": "S60"},
    "message": {"target_sessions": ["aiocqhttp:GroupMessage:123"]},
    "ai": {"session_mode": "group"}})
assert _ai60.resolve_session_umo(_cfg60g, "S60", "uuid-a") == "aiocqhttp:GroupMessage:123"

_cfg60p = SC.from_dict({"server": {"server_name": "S60"},
    "message": {"target_sessions": ["aiocqhttp:GroupMessage:123"]},
    "ai": {"session_mode": "player"}})
_umo_p1 = _ai60.resolve_session_umo(_cfg60p, "S60", "uuid-a")
_umo_p2 = _ai60.resolve_session_umo(_cfg60p, "S60", "uuid-b")
assert _umo_p1 != _umo_p2, "player 模式下不同玩家必须落到不同会话"
assert _umo_p1 != "aiocqhttp:GroupMessage:123", "player 模式不得复用群会话"

# group 模式但没配目标会话 → 退回 server，不凭空造群会话
_cfg60g2 = SC.from_dict({"server": {"server_name": "S60"},
    "ai": {"session_mode": "group"}})
assert _ai60.resolve_session_umo(_cfg60g2, "S60", "uuid-a").endswith(":server_S60")

# (b) 历史裁剪：按轮数保留最近 N 轮，且首条必须是 user
_hist60 = []
for _i in range(10):
    _hist60.append({"role": "user", "content": f"q{_i}"})
    _hist60.append({"role": "assistant", "content": f"a{_i}"})
_trim60 = _ai60.truncate_history(_hist60, 2)
assert [m["content"] for m in _trim60] == ["q8", "a8", "q9", "a9"], _trim60
assert _ai60.truncate_history(_hist60, 0) == _hist60, "0 = 不限制"
assert _ai60.truncate_history(_hist60, 99) == _hist60, "轮数足够时原样返回"
assert _hist60 and _hist60[0]["role"] == "user", "裁剪不得改动原列表"
# 切在半轮上（首条是 assistant）时继续丢弃，避免把应答当开场
_half60 = [{"role": "assistant", "content": "orphan"}] + _hist60[-3:]
_trim_half60 = _ai60.truncate_history(_half60, 2)
assert _trim_half60 and _trim_half60[0]["role"] == "user", _trim_half60

# (c) 重置指令匹配：整句匹配，`new 帮我写诗` 不得被当成重置
assert _P60._match_ai_reset(_cfg60, "new") == "new"
assert _P60._match_ai_reset(_cfg60, " RESET ") == "reset", "大小写与空白应被忽略"
assert _P60._match_ai_reset(_cfg60, "new 帮我写首诗") == "", "带内容的句子是正常提问"
# 两个入口独立配置：关掉哪个就只有那个词失效
_cfg60_none = SC.from_dict({"server": {"server_name": "S60"},
    "ai": {"new_command": "", "reset_command": ""}})
assert _P60._match_ai_reset(_cfg60_none, "new") == "", "留空 = 关闭新建对话"
assert _P60._match_ai_reset(_cfg60_none, "reset") == "", "留空 = 关闭清空历史"
_cfg60_half = SC.from_dict({"server": {"server_name": "S60"},
    "ai": {"new_command": "新对话", "reset_command": ""}})
assert _P60._match_ai_reset(_cfg60_half, "新对话") == "new", "可自定义任意词"
assert _P60._match_ai_reset(_cfg60_half, "reset") == "", "只关掉 reset 不应影响 new"

# (d) 配置解析：默认值、非法值回落、轮数钳制、重置指令清洗
_c60 = SC.from_dict({})
assert _c60.ai_session_mode == _MODE_S60 == "server", "默认按服务器独立"
assert _c60.ai_history_turns == 20
assert _c60.ai_new_command == "new" and _c60.ai_reset_command == "reset"
assert SC.from_dict({"ai": {"session_mode": "GROUP"}}).ai_session_mode == _MODE_G60
assert SC.from_dict({"ai": {"session_mode": "bogus"}}).ai_session_mode == "server"
assert SC.from_dict({"ai": {"session_mode": "player"}}).ai_session_mode == _MODE_P60
assert SC.from_dict({"ai_history_turns": 999}).ai_history_turns == 200
assert SC.from_dict({"ai_history_turns": -5}).ai_history_turns == 0
assert SC.from_dict({"ai": {"new_command": " /New "}}).ai_new_command == "new", \
    "去空白、去前导斜杠、小写"
assert SC.from_dict({"ai": {"reset_command": ""}}).ai_reset_command == "", \
    "空串是合法值（关闭入口）"
assert SC.from_dict({"ai": {"new_command": None}}).ai_new_command == "new", \
    "未配置才回落默认"

# (e) schema：三个新键的类型/默认值与代码一致，且落在 ai 分组
_schema60 = json.loads(
    pathlib.Path(__file__).with_name("_conf_schema.json").read_text(encoding="utf-8")
)
_ai_items60 = _schema60["mc_servers"]["templates"]["server"]["items"]["ai"]["items"]
assert _ai_items60["session_mode"]["default"] == _MODE_S60
assert _ai_items60["session_mode"]["options"] == list(_MODE_S60 and (
    "server", "group", "player"))
assert _ai_items60["history_turns"]["default"] == 20
assert _ai_items60["history_turns"]["type"] == "int"
assert _ai_items60["new_command"]["type"] == "string"
assert _ai_items60["new_command"]["default"] == "new"
assert _ai_items60["reset_command"]["type"] == "string"
assert _ai_items60["reset_command"]["default"] == "reset"
# 两个入口分开配置，不再是一个列表 / 勾选框
assert "reset_commands" not in _ai_items60, "旧的列表式配置应已删除"
# 面板「功能设置」不提供这两个字段（保持精简），只在配置页编辑
_dash60 = pathlib.Path(__file__).with_name("views").joinpath("dashboard").joinpath("index.html")
_dash60_html = _dash60.read_text(encoding="utf-8")
for _stale60 in ("st-ai-reset-commands", "st-ai-new-command", "st-ai-reset-command"):
    assert _stale60 not in _dash60_html, f"面板不应出现 {_stale60}"
for _k60 in ("session_mode", "history_turns", "new_command", "reset_command"):
    assert _ai_items60[_k60]["hint"], f"{_k60} 缺少 hint"

# (f) 软更新键与代码默认值对齐（面板改完即时生效，无需重载）
assert "ai_session_mode" in _P60.SOFT_CONFIG_KEYS
assert "ai_history_turns" in _P60.SOFT_CONFIG_KEYS
assert "ai_new_command" in _P60.SOFT_CONFIG_KEYS
assert "ai_reset_command" in _P60.SOFT_CONFIG_KEYS
print("OK  UMO 三档归属 / 历史裁剪 / 重置整句匹配 / 配置与 schema 对齐 / 软更新键 全通过")

print("\n=== 64. AGENTS.md 入口预算与 docs/ 细则页完整性 ===")

# AGENTS.md 会被当作工作区指令加载，超过 65536 字节时尾部会被静默截断
# （实测发生过：检查清单与附录直接消失）。v0.3.2 起入口只放硬规则与索引、
# 细则正文在 docs/，所以这里同时守三件事：入口预算、细则页齐全、链接不悬挂
# ——缺页或死链都等于那一类规则静默失效（对齐上游 check-anchors 的口径）。
_agents64 = pathlib.Path(__file__).with_name("AGENTS.md")
_agents_bytes64 = len(_agents64.read_bytes())
# 名义预算是 65536，但实测在 65300~65400 之间就开始被截断（65308 未截、65369 已截），
# 所以这里按实测安全线 65300 守，而不是按名义值——否则守卫放行、截断照旧发生。
_AGENTS_LIMIT = 65300
assert _agents_bytes64 <= _AGENTS_LIMIT, (
    f"AGENTS.md 已 {_agents_bytes64} 字节，超过 {_AGENTS_LIMIT} 的安全线（实测此线以上"
    "会被截断，入口尾部的索引表静默消失）；请把细则下移到 docs/ 而不是删规则"
)
_agents_text64 = _agents64.read_text(encoding="utf-8")
assert "## 7. 文档维护规范（强制）" in _agents_text64, "AGENTS.md 细则索引缺失"
assert "## 9. 最终检查清单" in _agents_text64, "AGENTS.md 检查清单缺失"

# docs/ 必须整套带走：少一页 = 那一页承载的规则静默失效
_DOCS_REQUIRED = (
    "structure", "code", "config", "metadata", "readme", "changelog",
    "changelog-format", "commit", "notes", "checklist", "views", "queqiao",
    "llm", "llm-tools",
)
_docs_dir64 = _agents64.with_name("docs")
_docs_missing64 = [n for n in _DOCS_REQUIRED if not (_docs_dir64 / f"{n}.md").is_file()]
assert not _docs_missing64, f"docs/ 缺页：{_docs_missing64}（缺页 = 那一类规则静默失效）"

# 相对链接悬挂 = 索引指向的规则读不到；只校验本地相对链接，外链不探测
import re as _re64

_docs_dangling64 = []
for _doc64 in [_agents64, *sorted(_docs_dir64.glob("*.md"))]:
    for _hit64 in _re64.finditer(r"\[[^\]]*\]\(([^)\s]+)\)", _doc64.read_text(encoding="utf-8")):
        _link64 = _hit64.group(1).split("#")[0]
        if not _link64 or _link64.startswith(("http://", "https://", "mailto:")):
            continue
        if not (_doc64.parent / _link64).exists():
            _docs_dangling64.append(f"{_doc64.name} -> {_link64}")
assert not _docs_dangling64, "文档相对链接悬挂：" + "; ".join(_docs_dangling64)

print(
    f"OK  AGENTS.md {_agents_bytes64} 字节（安全线 {_AGENTS_LIMIT}）、"
    f"docs/ {len(_DOCS_REQUIRED)} 页齐全、相对链接无悬挂"
)

print("\n=== 65. metadata.yaml 的平台列表 ===")

# 只校验「有平台列表且格式正确」，不校验具体平台标识：适配器可以由第三方
# 插件注册任意标识（本项目用到的 wechatpadpro 就不是内置的），拿一份内置
# 名单去比对既会误报也会随 AstrBot 版本过期。
import yaml as _yaml65

_meta65 = _yaml65.safe_load(
    pathlib.Path(__file__).with_name("metadata.yaml").read_text(encoding="utf-8")
)
_platforms65 = _meta65.get("support_platforms") or _meta65.get("platform")
assert isinstance(_platforms65, list) and _platforms65, \
    "metadata.yaml 应有非空的平台列表（support_platforms 或 platform）"
assert all(isinstance(x, str) and x.strip() for x in _platforms65), \
    "平台列表里每项都必须是非空字符串"
print(f"OK  平台列表 {len(_platforms65)} 项：{_platforms65}")
