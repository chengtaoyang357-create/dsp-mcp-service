"""Local browser client for the project's read-only DSP MCP tools."""

from __future__ import annotations

import argparse
import asyncio
import json
import logging
import os
import shutil
import sys
import threading
import time
import webbrowser
from contextlib import AsyncExitStack
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

from mcp import ClientSession
from mcp.client.stdio import StdioServerParameters, stdio_client


PROJECT_ROOT = Path(__file__).resolve().parent
ALLOWED_TOOLS = {
    "get_dsp_status",
    "read_displacement",
    "read_temperature",
    "read_recent_logs",
    "analyze_displacement_window",
}
TOOL_LABELS = {
    "get_dsp_status": "DSP 状态查询",
    "read_displacement": "位移数据读取",
    "read_temperature": "温度数据读取",
    "read_recent_logs": "服务日志读取",
    "analyze_displacement_window": "波形摘要与人工调参依据",
}
PAGE_TITLE = "DSP MCP 控制与监测客户端"
HTML_PAGE = r'''<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>DSP MCP 控制与监测客户端</title>
<style>
:root{color-scheme:dark;--bg:#101820;--panel:#182630;--panel2:#1e303b;--line:#304550;--text:#e7eef2;--muted:#9aafb9;--cyan:#43c8d5;--green:#43c981;--yellow:#e4b84d;--red:#f06f6f;--blue:#288eaa}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);font:14px/1.5 "Segoe UI","Microsoft YaHei",sans-serif}header{height:74px;padding:12px 24px;border-bottom:1px solid var(--line);display:flex;align-items:center;justify-content:space-between;background:#131f27}h1{font-size:20px;margin:0;font-weight:650}.sub{font-size:12px;color:var(--muted)}.statusbar{display:flex;gap:10px;flex-wrap:wrap}.status{background:var(--panel);border:1px solid var(--line);border-radius:7px;padding:8px 12px;min-width:124px}.status small{display:block;color:var(--muted);font-size:11px}.state{font-weight:600}.dot{display:inline-block;width:8px;height:8px;border-radius:50%;margin-right:7px;background:var(--yellow)}.ok .dot{background:var(--green)}.bad .dot{background:var(--red)}.warn .dot{background:var(--yellow)}main{display:grid;grid-template-columns:220px minmax(300px,1fr) minmax(340px,1.15fr);gap:14px;padding:16px 20px;max-width:1600px;margin:auto;min-height:calc(100vh - 240px)}.panel{background:var(--panel);border:1px solid var(--line);border-radius:9px;min-width:0}.panel-head{padding:13px 15px;border-bottom:1px solid var(--line);font-weight:650;display:flex;justify-content:space-between;align-items:center}.panel-body{padding:15px}.tool-list{display:grid;gap:8px}.tool{width:100%;text-align:left;background:var(--panel2);border:1px solid var(--line);color:var(--text);border-radius:7px;padding:11px;cursor:pointer}.tool:hover,.tool.active{border-color:var(--cyan);background:#203943}.tool strong{display:block;font-size:13px}.tool code{font-size:11px;color:var(--muted)}.muted{color:var(--muted)}.description{margin:0 0 16px;color:#c4d2d8}.schema{border:1px solid var(--line);border-radius:7px;padding:12px;margin:12px 0}.field{margin:0 0 12px}.field label{display:flex;gap:6px;align-items:center;font-weight:600;margin-bottom:5px}.field input,.field select,.field textarea{width:100%;padding:9px;background:#101a20;color:var(--text);border:1px solid #3a535f;border-radius:5px}.field small{display:block;color:var(--muted);margin-top:4px}.required{color:var(--yellow)}button.primary{background:var(--blue);border:0;color:white;border-radius:6px;padding:10px 16px;font-weight:650;cursor:pointer}button.primary:hover{background:#33a8c5}button:disabled{opacity:.55;cursor:wait}.loading{display:inline-block;width:13px;height:13px;border:2px solid #ffffff66;border-top-color:white;border-radius:50%;animation:spin .7s linear infinite;vertical-align:-2px;margin-right:7px}@keyframes spin{to{transform:rotate(360deg)}}pre{white-space:pre-wrap;word-break:break-word;background:#101a20;border:1px solid var(--line);border-radius:6px;padding:12px;max-height:430px;overflow:auto;font:12px/1.55 Consolas,monospace}.result-empty{min-height:180px;display:grid;place-items:center;color:var(--muted)}.badge{padding:3px 8px;border-radius:20px;font-size:11px;font-weight:700}.badge.success{color:#8fe1b2;background:#1d4635}.badge.error{color:#ffaaaa;background:#512d32}.badge.pending{color:#f4d887;background:#493f24}.result-fields{display:flex;flex-wrap:wrap;gap:7px;margin-bottom:10px}.metric{background:var(--panel2);padding:6px 9px;border-radius:5px;font-size:12px}.metric b{color:var(--cyan);margin-right:5px}.copy{background:transparent;border:1px solid var(--line);color:var(--text);padding:5px 9px;border-radius:5px;cursor:pointer}footer{max-width:1600px;margin:0 auto 20px;padding:0 20px}.history{max-height:220px;overflow:auto}.history table{width:100%;border-collapse:collapse;font-size:12px}.history th,.history td{text-align:left;padding:8px;border-bottom:1px solid var(--line)}.history th{color:var(--muted);font-weight:500;position:sticky;top:0;background:var(--panel)}.error-text{color:#ffaaaa}.mode-pill{color:var(--cyan)}@media(max-width:1050px){main{grid-template-columns:190px 1fr}.results{grid-column:1/-1}}@media(max-width:650px){header{height:auto;align-items:flex-start;gap:12px;flex-direction:column}main{grid-template-columns:1fr;padding:10px}.results{grid-column:auto}.statusbar{width:100%}.status{flex:1;min-width:110px}}
</style>
</head><body>
<header><div><h1>DSP MCP 控制与监测客户端</h1><div class="sub">只读工具 · 本地 MCP stdio 会话</div></div><div class="statusbar">
<div id="mcpStatus" class="status warn"><small>MCP 客户端连接</small><span class="state"><i class="dot"></i>连接中</span></div>
<div id="serverStatus" class="status warn"><small>MCP Server 子进程</small><span class="state"><i class="dot"></i>启动中</span></div>
<div id="dspStatus" class="status warn"><small>DSP 设备状态</small><span class="state"><i class="dot"></i>查询中</span></div>
<div class="status"><small>运行模式</small><span id="mode" class="state mode-pill">读取中</span></div>
<div class="status"><small>最近工具调用</small><span id="lastCall" class="state">—</span></div></div></header>
<main><section class="panel"><div class="panel-head">工具列表 <span id="toolCount" class="muted"></span></div><div class="panel-body"><div id="toolList" class="tool-list"><span class="muted">等待 MCP 工具发现…</span></div></div></section>
<section class="panel"><div class="panel-head">工具调用</div><div class="panel-body" id="callPanel"><div class="result-empty">从左侧选择一个 MCP 工具</div></div></section>
<section class="panel results"><div class="panel-head">调用结果 <div><span id="resultBadge" class="badge pending">尚无结果</span> <button id="copyButton" class="copy" disabled>复制 JSON</button></div></div><div class="panel-body"><div id="resultFields" class="result-fields"></div><div id="resultMessage" class="result-empty">调用结果将显示在这里</div><pre id="resultJson" hidden></pre></div></section></main>
<footer><section class="panel"><div class="panel-head">本地调用历史 <span class="muted">仅保存在当前客户端内存中</span></div><div class="history"><table><thead><tr><th>时间</th><th>工具</th><th>耗时</th><th>结果</th><th>错误信息</th></tr></thead><tbody id="history"><tr><td colspan="5" class="muted">暂无调用记录</td></tr></tbody></table></div></section></footer>
<script>
const list=document.querySelector('#toolList'), panel=document.querySelector('#callPanel'), historyBody=document.querySelector('#history');let tools=[],selected=null,busy=false,lastRaw='';
function esc(s){return String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))}
function setStatus(id,kind,text){const e=document.getElementById(id);e.className='status '+kind;e.querySelector('.state').innerHTML='<i class="dot"></i>'+esc(text)}
async function api(path,opts={}){const r=await fetch(path,{...opts,headers:{'Content-Type':'application/json',...(opts.headers||{})}});const data=await r.json();if(!r.ok){const error=Error(data.error||r.statusText);error.payload=data;throw error}return data}
function renderTools(){list.replaceChildren();for(const t of tools){const b=document.createElement('button');b.className='tool'+(selected?.name===t.name?' active':'');b.innerHTML='<strong>'+esc(t.label||t.name)+'</strong><code>'+esc(t.name)+'</code>';b.onclick=()=>selectTool(t);list.append(b)}document.querySelector('#toolCount').textContent=tools.length+' 个';if(!selected&&tools.length)selectTool(tools[0])}
function selectTool(t){selected=t;renderTools();const schema=t.inputSchema||{};const props=schema.properties||{};const required=new Set(schema.required||[]);let fields='';for(const [name,p] of Object.entries(props)){const typ=p.type||'unknown', req=required.has(name), title=p.title||name, desc=p.description||'', base=req?' required':' optional';let input='';if(typ==='boolean'){input='<select name="'+esc(name)+'"><option value="true">true</option><option value="false">false</option></select>'}else if(typ==='object'||typ==='array'){input='<textarea name="'+esc(name)+'" rows="3" placeholder="JSON"></textarea>'}else{input='<input name="'+esc(name)+'" type="'+(typ==='integer'||typ==='number'?'number':'text')+'" '+(typ==='integer'?'step="1"':typ==='number'?'step="any"':'')+(p.default!==undefined?' value="'+esc(p.default)+'"':'')+(req?' required':'')+'>'}fields+='<div class="field"><label>'+esc(title)+' <span class="muted">'+esc(name)+' · '+esc(typ)+'</span><span class="'+(req?'required':'muted')+'">'+(req?'必填':'可选')+'</span></label>'+input+(desc?'<small>'+esc(desc)+'</small>':'')+'</div>'}
panel.innerHTML='<h2 style="font-size:17px;margin:0 0 5px">'+esc(t.name)+'</h2><p class="description">'+esc(t.description||'服务端未提供描述')+'</p><div class="schema">'+(fields||'<div class="muted">无需输入参数</div>')+'</div><button id="invoke" class="primary">调用工具</button><span id="callHint" class="muted" style="margin-left:10px"></span>';document.querySelector('#invoke').onclick=invoke}
function formatMetrics(o){const keys=['value','unit','timestamp','status','simulated','source','error'],out=[];for(const obj of [o,o?.data])if(obj&&typeof obj==='object')for(const k of keys)if(Object.hasOwn(obj,k)&&obj[k]!==null&&obj[k]!==undefined)out.push('<span class="metric"><b>'+esc(k)+'</b>'+esc(typeof obj[k]==='object'?JSON.stringify(obj[k]):obj[k])+'</span>');return out.join('')}
function showResult(result){lastRaw=JSON.stringify(result,null,2);const pre=document.querySelector('#resultJson'),msg=document.querySelector('#resultMessage'),badge=document.querySelector('#resultBadge');pre.textContent=lastRaw;pre.hidden=false;msg.hidden=true;document.querySelector('#resultFields').innerHTML=formatMetrics(result.result);badge.className='badge '+(result.ok?'success':'error');badge.textContent=result.ok?'成功':'错误';document.querySelector('#copyButton').disabled=false}
function addHistory(row){if(historyBody.querySelector('td[colspan]'))historyBody.replaceChildren();const tr=document.createElement('tr');if(row.id)tr.dataset.id=row.id;for(const v of [row.time,row.tool,row.duration+' ms',row.status,row.error||'—']){const td=document.createElement('td');td.textContent=v;tr.append(td)}historyBody.prepend(tr);while(historyBody.children.length>100)historyBody.lastChild.remove();document.querySelector('#lastCall').textContent=row.time}
async function invoke(){if(busy||!selected)return;const form=panel.querySelector('.schema'),args={};for(const input of form.querySelectorAll('[name]')){const key=input.name,v=input.value,prop=selected.inputSchema?.properties?.[key]||{};if(v===''&&!new Set(selected.inputSchema?.required||[]).has(key))continue;try{args[key]=prop.type==='integer'?parseInt(v,10):prop.type==='number'?Number(v):prop.type==='boolean'?v==='true':(prop.type==='object'||prop.type==='array')?JSON.parse(v):v}catch(e){document.querySelector('#callHint').textContent=key+': '+e.message;return}}
busy=true;const button=document.querySelector('#invoke');button.disabled=true;button.innerHTML='<i class="loading"></i>调用中';document.querySelector('#callHint').textContent='MCP 请求处理中';const start=performance.now(),time=new Date().toLocaleString();try{const result=await api('/api/call',{method:'POST',body:JSON.stringify({name:selected.name,arguments:args})});const ms=Math.round(performance.now()-start);showResult(result);addHistory({id:result.history_id,time,tool:selected.name,duration:ms,status:result.ok?'成功':'错误',error:result.error||''});document.querySelector('#callHint').textContent='耗时 '+ms+' ms'}catch(e){const ms=Math.round(performance.now()-start);const result={ok:false,error:e.message};showResult(result);addHistory({time,tool:selected.name,duration:ms,status:'错误',error:e.message});document.querySelector('#callHint').textContent=e.message}finally{busy=false;button.disabled=false;button.textContent='调用工具';refreshStatus()}}
document.querySelector('#copyButton').onclick=async()=>{if(lastRaw)await navigator.clipboard.writeText(lastRaw)};
async function refreshStatus(){try{const s=await api('/api/status');setStatus('mcpStatus',s.connected?'ok':'bad',s.connected?'已连接':'已断开');setStatus('serverStatus',s.server_running?'ok':'bad',s.server_running?'运行中':'已停止');document.querySelector('#mode').textContent=s.mode==='udp'?'UDP':s.mode==='simulated'?'模拟模式':'未知';tools=s.tools||[];if(!selected)renderTools();if(s.history?.length){for(const r of s.history.slice().reverse())if(![...historyBody.children].some(x=>x.dataset?.id===r.id)){const tr=document.createElement('tr');tr.dataset.id=r.id;for(const v of [r.time,r.tool,r.duration+' ms',r.status,r.error||'—']){const td=document.createElement('td');td.textContent=v;tr.append(td)}historyBody.prepend(tr);if(historyBody.querySelector('td[colspan]'))historyBody.querySelector('td[colspan]').parentElement.remove()}}if(s.last_call)document.querySelector('#lastCall').textContent=s.last_call}catch(e){setStatus('mcpStatus','bad','不可用');setStatus('serverStatus','bad','不可用')}}
async function loadTools(){try{const d=await api('/api/tools');tools=d.tools;renderTools()}catch(e){list.textContent='工具发现失败：'+e.message}}
let deviceStatusBusy=false;
async function refreshDeviceStatus(){if(deviceStatusBusy)return;deviceStatusBusy=true;try{const response=await api('/api/device-status'),r=response.result||{};if(r.simulated===true){setStatus('dspStatus','warn','模拟数据')}else if(r.source==='dsp_udp'&&r.connected===true&&r.status==='success'){setStatus('dspStatus','ok','真实 UDP 数据新鲜')}else{setStatus('dspStatus','bad',r.state||r.receiver_state||'未连接')}}catch(e){setStatus('dspStatus','bad','查询失败：'+e.message)}finally{deviceStatusBusy=false}}
document.addEventListener('DOMContentLoaded',async()=>{await refreshStatus();await loadTools();refreshDeviceStatus();setInterval(refreshStatus,3000);setInterval(refreshDeviceStatus,5000)});
</script></body></html>'''


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def json_safe(value: Any) -> Any:
    return json.loads(json.dumps(value, ensure_ascii=False, default=str))


def result_to_json(result: Any) -> dict[str, Any]:
    """Keep all server-returned fields and content blocks intact."""
    structured = getattr(result, "structured_content", None)
    if structured is not None:
        payload: Any = json_safe(structured)
    else:
        blocks = getattr(result, "content", [])
        text_parts = [
            getattr(block, "text", None)
            for block in blocks
            if getattr(block, "text", None) is not None
        ]
        try:
            payload = json.loads("\n".join(text_parts)) if text_parts else None
        except json.JSONDecodeError:
            payload = None
        if payload is not None:
            payload = json_safe(payload)
        else:
            payload = {
                "content": [
                    {
                        "type": getattr(block, "type", None),
                        "text": getattr(block, "text", None),
                        "data": getattr(block, "data", None),
                        "mimeType": getattr(block, "mimeType", None),
                    }
                    for block in blocks
                ]
            }
    error_flag = bool(getattr(result, "is_error", False))
    business_error = isinstance(payload, dict) and payload.get("status") == "error"
    error_text = None
    if error_flag or business_error:
        error_text = payload.get("error") if isinstance(payload, dict) else None
    return {"ok": not (error_flag or business_error), "error": error_text, "result": payload}


class MCPBridge:
    """Own one stdio child and one serialized MCP session for the web server."""

    def __init__(self, timeout: float = 15.0, startup_timeout: float = 15.0):
        self.timeout = timeout
        self.startup_timeout = startup_timeout
        self.loop: asyncio.AbstractEventLoop | None = None
        self.thread: threading.Thread | None = None
        self.ready = threading.Event()
        self.stop_requested: asyncio.Event | None = None
        self.session: ClientSession | None = None
        self.tools: list[dict[str, Any]] = []
        self.lock: asyncio.Lock | None = None
        self.connected = False
        self.server_running = False
        self.error: str | None = None
        self.mode = self._read_mode()
        self.history: list[dict[str, Any]] = []
        self.last_call: str | None = None

    @staticmethod
    def _read_mode() -> str:
        try:
            config = json.loads((PROJECT_ROOT / "config.json").read_text(encoding="utf-8"))
            mode = config.get("mode")
            return mode if mode in ("udp", "simulated") else "unknown"
        except (OSError, json.JSONDecodeError, AttributeError):
            return "unknown"

    def start(self) -> None:
        self.thread = threading.Thread(target=self._thread_main, name="dsp-mcp-client", daemon=True)
        self.thread.start()
        if not self.ready.wait(self.startup_timeout):
            self.error = "Timed out while starting MCP Server subprocess"
            self.stop()
            raise RuntimeError(self.error)
        if not self.connected:
            message = self.error or "MCP connection could not be established"
            self.stop()
            raise RuntimeError(message)

    def _thread_main(self) -> None:
        self.loop = asyncio.new_event_loop()
        asyncio.set_event_loop(self.loop)
        try:
            self.loop.run_until_complete(self._run_session())
        except Exception as exc:  # session startup and transport failures
            self.error = f"{type(exc).__name__}: {exc}"
            self.connected = False
            self.ready.set()
        finally:
            pending = asyncio.all_tasks(self.loop)
            for task in pending:
                task.cancel()
            if pending:
                self.loop.run_until_complete(asyncio.gather(*pending, return_exceptions=True))
            self.loop.close()

    async def _run_session(self) -> None:
        cli_name = "mcp.exe" if os.name == "nt" else "mcp"
        cli_path = Path(sys.executable).resolve().with_name(cli_name)
        command = str(cli_path) if cli_path.is_file() else shutil.which("mcp")
        if not command:
            raise RuntimeError("MCP CLI executable was not found in the active Python environment")
        params = StdioServerParameters(
            command=command,
            args=["run", "mcp_server.py", "--transport", "stdio"],
            cwd=str(PROJECT_ROOT),
        )
        self.stop_requested = asyncio.Event()
        self.lock = asyncio.Lock()
        try:
            async with AsyncExitStack() as stack:
                read_stream, write_stream = await stack.enter_async_context(stdio_client(params))
                self.server_running = True
                self.session = await stack.enter_async_context(ClientSession(read_stream, write_stream))
                try:
                    await asyncio.wait_for(self.session.initialize(), timeout=self.startup_timeout)
                    discovered = await asyncio.wait_for(self.session.list_tools(), timeout=self.startup_timeout)
                    self.tools = [
                        {
                            "name": tool.name,
                            "label": TOOL_LABELS.get(tool.name, tool.name),
                            "description": tool.description or "",
                            "inputSchema": json_safe(getattr(tool, "input_schema", {}) or {}),
                        }
                        for tool in discovered.tools
                        if tool.name in ALLOWED_TOOLS
                    ]
                    self.connected = True
                    self.ready.set()
                    monitor = asyncio.create_task(self._monitor_session())
                    try:
                        await self.stop_requested.wait()
                    finally:
                        monitor.cancel()
                        await asyncio.gather(monitor, return_exceptions=True)
                finally:
                    self.connected = False
                    self.session = None
        finally:
            self.server_running = False

    async def _monitor_session(self) -> None:
        """Notice an idle server subprocess exit without waiting for a tool call."""
        assert self.session is not None and self.lock is not None
        while self.connected and self.stop_requested and not self.stop_requested.is_set():
            await asyncio.sleep(3)
            if not self.connected or self.stop_requested.is_set():
                return
            try:
                async with self.lock:
                    await asyncio.wait_for(self.session.send_ping(), timeout=3)
            except Exception as exc:
                self.error = f"MCP Server connection lost: {type(exc).__name__}: {exc}"
                self.connected = False
                self.stop_requested.set()
                return

    async def call(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if not self.connected or self.session is None or self.lock is None:
            raise RuntimeError(self.error or "MCP session is disconnected")
        if name not in ALLOWED_TOOLS or name not in {tool["name"] for tool in self.tools}:
            raise ValueError("Tool is not in the discovered read-only tool allowlist")
        schema = next(tool["inputSchema"] for tool in self.tools if tool["name"] == name)
        properties = schema.get("properties", {}) if isinstance(schema, dict) else {}
        required = schema.get("required", []) if isinstance(schema, dict) else []
        if not isinstance(properties, dict) or not isinstance(required, list):
            raise RuntimeError(f"The discovered input schema for {name} is invalid")
        unknown = set(arguments) - set(properties)
        missing = set(required) - set(arguments)
        if unknown:
            raise ValueError(f"Unknown argument(s) for {name}: {', '.join(sorted(unknown))}")
        if missing:
            raise ValueError(f"Missing required argument(s) for {name}: {', '.join(sorted(missing))}")
        type_checks = {
            "string": lambda value: isinstance(value, str),
            "integer": lambda value: type(value) is int,
            "number": lambda value: type(value) in (int, float),
            "boolean": lambda value: type(value) is bool,
            "object": lambda value: isinstance(value, dict),
            "array": lambda value: isinstance(value, list),
        }
        for key, value in arguments.items():
            definition = properties[key]
            expected = definition.get("type") if isinstance(definition, dict) else None
            if expected in type_checks and not type_checks[expected](value):
                raise ValueError(f"Argument {key} must be {expected}")
        async with self.lock:
            try:
                result = await asyncio.wait_for(
                    self.session.call_tool(name, arguments=arguments), timeout=self.timeout
                )
            except asyncio.TimeoutError as exc:
                self.error = f"Tool call timed out after {self.timeout:g} seconds"
                self.connected = False
                if self.stop_requested:
                    self.stop_requested.set()
                raise TimeoutError(self.error) from exc
            except Exception as exc:
                self.error = f"MCP call failed: {type(exc).__name__}: {exc}"
                self.connected = False
                if self.stop_requested:
                    self.stop_requested.set()
                raise RuntimeError(self.error) from exc
        return result_to_json(result)

    def call_blocking(self, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
        if self.loop is None:
            raise RuntimeError("MCP event loop is not running")
        future = asyncio.run_coroutine_threadsafe(self.call(name, arguments), self.loop)
        return future.result(timeout=self.timeout + 3)

    def stop(self) -> None:
        if self.loop and self.loop.is_running() and self.stop_requested:
            self.loop.call_soon_threadsafe(self.stop_requested.set)
        if self.thread and self.thread.is_alive():
            self.thread.join(timeout=self.startup_timeout + 3)
        self.connected = False

    def status(self) -> dict[str, Any]:
        return {
            "connected": self.connected,
            "server_running": self.server_running,
            "mode": self.mode,
            "tools": self.tools,
            "last_call": self.last_call,
            "history": self.history[-100:],
            "error": self.error,
        }


class LocalHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True

    def __init__(self, address: tuple[str, int], bridge: MCPBridge):
        self.bridge = bridge
        super().__init__(address, LocalRequestHandler)


class LocalRequestHandler(BaseHTTPRequestHandler):
    server: LocalHTTPServer

    def log_message(self, format: str, *args: Any) -> None:
        logging.getLogger("web_client.http").info("%s - %s", self.address_string(), format % args)

    def _send(self, code: int, payload: Any, content_type: str = "application/json; charset=utf-8") -> None:
        body = payload.encode("utf-8") if isinstance(payload, str) else json.dumps(
            payload, ensure_ascii=False, default=str
        ).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; connect-src 'self'")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        if path == "/":
            self._send(200, HTML_PAGE, "text/html; charset=utf-8")
        elif path == "/api/status":
            self._send(200, self.server.bridge.status())
        elif path == "/api/tools":
            self._send(200, {"tools": self.server.bridge.tools})
        elif path == "/api/device-status":
            try:
                self._send(200, self.server.bridge.call_blocking("get_dsp_status", {}))
            except TimeoutError as exc:
                self._send(504, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self._send(503, {"ok": False, "error": str(exc)})
        elif path == "/api/scope-snapshot":
            try:
                query = parse_qs(parsed_url.query)
                max_samples = int(query.get("max_samples", ["5000"])[0])
                fields = query.get("fields", [
                    "pwm_cnt,disp_x1,disp_y1,disp_x2,disp_y2,disp_z"
                ])[0].split(",")
                response = self.server.bridge.call_blocking(
                    "get_dsp_status",
                    {
                        "include_window": True,
                        "max_samples": max_samples,
                        "fields": fields,
                    },
                )
                self._send(200, response)
            except TimeoutError as exc:
                self._send(504, {"ok": False, "error": str(exc)})
            except Exception as exc:
                self._send(503, {"ok": False, "error": str(exc)})
        else:
            self._send(404, {"error": "Not found"})

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/call":
            self._send(404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 1 or length > 16_384:
                raise ValueError("Request body must be between 1 and 16384 bytes")
            body = json.loads(self.rfile.read(length))
            name, arguments = body.get("name"), body.get("arguments", {})
            if not isinstance(name, str) or not isinstance(arguments, dict):
                raise ValueError("name must be a string and arguments must be an object")
            started = time.perf_counter()
            response = self.server.bridge.call_blocking(name, arguments)
            duration = round((time.perf_counter() - started) * 1000)
            stamp = utc_now()
            bridge = self.server.bridge
            bridge.last_call = stamp
            entry = {
                "id": f"{time.time_ns()}", "time": stamp, "tool": name,
                "duration": duration,
                "status": "成功" if response["ok"] else "错误",
                "error": response.get("error"),
            }
            bridge.history.append(entry)
            bridge.history = bridge.history[-100:]
            self._send(200, {**response, "duration_ms": duration, "timestamp": stamp, "history_id": entry["id"]})
        except (ValueError, json.JSONDecodeError) as exc:
            self._send(400, {"ok": False, "error": str(exc)})
        except TimeoutError as exc:
            self._send(504, {"ok": False, "error": str(exc)})
        except Exception as exc:
            self._send(503, {"ok": False, "error": str(exc)})


def main() -> int:
    parser = argparse.ArgumentParser(description=PAGE_TITLE)
    parser.add_argument("--port", type=int, default=8765, help="Local HTTP port (default: 8765)")
    parser.add_argument("--timeout", type=float, default=15.0, help="MCP tool call timeout in seconds")
    parser.add_argument("--no-browser", action="store_true", help="Do not open a browser automatically")
    args = parser.parse_args()
    if not 0 < args.port < 65536 or args.timeout <= 0:
        parser.error("port and timeout must be positive; port must be less than 65536")

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    bridge = MCPBridge(timeout=args.timeout)
    try:
        bridge.start()
    except Exception as exc:
        logging.error("MCP Server startup failed: %s", exc)
        return 1

    try:
        httpd = LocalHTTPServer(("127.0.0.1", args.port), bridge)
    except OSError as exc:
        bridge.stop()
        logging.error("Could not bind local web server: %s", exc)
        return 1

    url = f"http://127.0.0.1:{args.port}/"
    print(f"{PAGE_TITLE} 已启动：{url}")
    print("按 Ctrl+C 停止网页服务并清理 MCP Server 子进程。")
    if not args.no_browser:
        webbrowser.open(url)
    try:
        httpd.serve_forever(poll_interval=0.25)
    except KeyboardInterrupt:
        print("正在关闭网页服务和 MCP 会话…")
    finally:
        httpd.server_close()
        bridge.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
