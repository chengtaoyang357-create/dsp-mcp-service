
import os
import httpx
from deepseek_api_diagnostics import format_api_status_error
from openai import (
    OpenAI,
    APIStatusError,
    APIConnectionError,
    APITimeoutError,
)

# 1. 读取环境变量中的 API Key
api_key = os.getenv("DEEPSEEK_API_KEY")

if not api_key or not api_key.strip():
    raise RuntimeError(
        "没有找到有效的 DEEPSEEK_API_KEY，请先设置 API Key。"
    )

# 2. 配置本地代理
# Odcloud 本地代理端口：7897
http_client = httpx.Client(
    proxy="http://127.0.0.1:7897",
    timeout=30.0,
)

# 3. 初始化 DeepSeek 客户端
client = OpenAI(
    api_key=api_key.strip(),
    base_url="https://api.deepseek.com",
    http_client=http_client,
    timeout=30.0,
    max_retries=1,
)

# 4. 构造对话消息
messages = [
    {
        "role": "system",
        "content": (
            "你是 DSP 设备数据助手。"
            "回答时必须区分模拟数据与真实硬件数据。"
            "不能把模拟数据说成真实测量值。"
        ),
    },
    {
        "role": "user",
        "content": "请用一句话介绍你能怎样帮助我分析 DSP 数据。",
    },
]

# 5. 请求 DeepSeek API
try:
    response = client.chat.completions.create(
        model="deepseek-flash",
        messages=messages,
        stream=False,
    )

    answer = response.choices[0].message.content

    print("模型：", response.model)

    if answer and answer.strip():
        print("DeepSeek 回复：")
        print(answer)
    else:
        print("模型返回了空文本。")

except APIStatusError as exc:
    print("API 请求失败")
    for detail in format_api_status_error(exc, api_key):
        print(detail)

    if exc.status_code == 400:
        print("提示：请求可能存在格式、参数或网关处理问题。")
    elif exc.status_code == 401:
        print("提示：请检查 API Key 和认证信息。")
    elif exc.status_code == 402:
        print("提示：请检查账户余额或可用额度。")
    elif exc.status_code == 403:
        print("提示：请求可能被权限策略或访问规则拒绝。")
    elif exc.status_code == 429:
        print("提示：请求频率或可用额度可能受到限制。")

except APITimeoutError as exc:
    print("API 请求超时：", type(exc).__name__)
    print("请检查网络连接、代理节点和服务响应情况。")

except APIConnectionError as exc:
    print("连接 API 失败：", type(exc).__name__)
    print("请检查网络、代理和防火墙。")

except Exception as exc:
    print("发生未预期的错误")
    print("错误类型：", type(exc).__name__)
    
finally:
    # 释放 HTTP 连接资源
    http_client.close()
