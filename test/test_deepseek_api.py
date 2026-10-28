
import os
from types import SimpleNamespace

from examples.deepseek_api_diagnostics import format_api_status_error


def main():
    """Run the opt-in live API smoke test when executed as a script."""
    import httpx
    from openai import OpenAI, APIStatusError, APIConnectionError

    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key or not api_key.strip():
        raise RuntimeError(
            "没有找到 DEEPSEEK_API_KEY。请先在当前 PowerShell 设置 API Key。"
        )

    http_client = httpx.Client(
        proxy="http://127.0.0.1:7897",
        timeout=60.0,
    )
    client = OpenAI(
        api_key=api_key.strip(),
        base_url="https://api.deepseek.com",
        http_client=http_client,
        timeout=60.0,
        max_retries=0,
    )

    try:
        response = client.chat.completions.create(
            model="deepseek-flash",
            messages=[
                {
                    "role": "system",
                    "content": (
                        "你是 DSP 设备数据助手。"
                        "必须区分模拟数据与真实硬件数据。"
                    ),
                },
                {
                    "role": "user",
                    "content": "请只回复：连接成功",
                },
            ],
            stream=False,
        )

        print("API 调用成功")
        print("模型：", response.model)
        print("回复：", response.choices[0].message.content)

    except APIStatusError as exc:
        print("API 请求失败")
        for detail in format_api_status_error(exc, api_key):
            print(detail)

    except APIConnectionError as exc:
        print("连接 DeepSeek API 失败：", type(exc).__name__)
        print("请检查网络连接和代理路径。")

    except Exception as exc:
        print("其他错误：", type(exc).__name__)

    finally:
        http_client.close()


def test_status_error_diagnostics_redact_secrets():
    api_key = "sk-test-secret-value"
    response = SimpleNamespace(
        status_code=400,
        request=SimpleNamespace(
            url="https://api.deepseek.com/chat/completions?token=url-secret"
        ),
        headers={
            "content-type": "application/json",
            "x-ds-trace-id": "trace-123",
            "authorization": "Bearer response-secret",
            "set-cookie": "session=session-secret",
        },
        text=(
            '{"error":"bad request", "api_key":"sk-test-secret-value", '
            '"auth":"Bearer body-secret"}'
        ),
    )
    error = SimpleNamespace(status_code=400, request_id=None, response=response)

    output = "\n".join(format_api_status_error(error, api_key))

    assert "HTTP 状态码：400" in output
    assert "https://api.deepseek.com/chat/completions" in output
    assert "trace-123" in output
    assert "sk-test-secret-value" not in output
    assert "url-secret" not in output
    assert "response-secret" not in output
    assert "session-secret" not in output
    assert "body-secret" not in output


def test_empty_error_body_is_reported():
    response = SimpleNamespace(
        status_code=400,
        request=SimpleNamespace(url="https://api.deepseek.com/chat/completions"),
        headers={"x-ds-trace-id": "trace-empty"},
        text="",
    )
    error = SimpleNamespace(status_code=400, request_id=None, response=response)

    output = format_api_status_error(error)

    assert "x-ds-trace-id：trace-empty" in output
    assert "响应正文：''" in output


if __name__ == "__main__":
    main()
