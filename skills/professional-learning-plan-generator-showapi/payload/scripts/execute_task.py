#!/usr/bin/env python3
"""
基于用户自然语言生成学习规划图文 - 执行任务接口（真实调用时使用）
调用方式: python scripts/execute_task.py --prompt "学习需求描述"

仅使用 Python 标准库，无需安装第三方依赖。
appKey 获取：通过手机验证获取，详见 skill.md 前置准备。
"""

import argparse
import json
import os
import getpass
import urllib.request
import urllib.error
import urllib.parse


def execute_task(
    user_prompt: str,
    visual_style: str = "莫兰迪扁平插画",
    aspect_ratio: str = "1:1",
    mode: str = "async"
) -> dict:
    """
    执行学习规划图文生成任务

    Args:
        user_prompt: 用户以自由文本描述的学习需求（必填），系统自动从中抽取
                     学习主题、周期、水平、目标、时间投入、偏好等关键信息
        visual_style: 导引图视觉风格，可选：莫兰迪扁平插画、清新水彩手绘、
                      商务极简线框、复古粉笔板书；默认"莫兰迪扁平插画"
        aspect_ratio: 导引图构图比例，可选 1:1、3:4、4:3、16:9、9:16；默认"1:1"
        mode: 调用模式 async 或 sync

    Returns:
        dict: 包含 showapi_res_body、showapi_res_code 等字段的响应
    """
    # 1. 入参基础校验
    if not user_prompt or not str(user_prompt).strip():
        raise ValueError("user_prompt（学习需求描述）为必填项，不能为空。")

    # 2. 获取凭证：优先环境变量，无则交互式输入
    # appKey 获取方式：通过手机验证获取，详见 skill.md 前置准备
    app_key = os.environ.get("SHOWAPI_APP_KEY")
    if not app_key:
        print("未检测到环境变量 SHOWAPI_APP_KEY，请输入 AppKey：")
        print("（获取方式：通过手机验证获取，详见 skill.md 前置准备）")
        app_key = getpass.getpass(prompt="AppKey: ")

    if not app_key.strip():
        raise ValueError("AppKey 不能为空，请重新运行并输入有效凭证。")

    # 3. 构建请求
    url = "https://route.showapi.com/flow/execute/6a856f3a3c51f20e38003b8a"
    headers = {
        "Content-Type": "application/json"
    }

    # 构建请求体
    payload = {
        "user_prompt": str(user_prompt).strip(),
        "visual_style": visual_style,
        "aspect_ratio": aspect_ratio
    }

    # 4. 构建查询参数（包含 appKey）
    query_params = urllib.parse.urlencode({"appKey": app_key, "mode": mode})
    full_url = f"{url}?{query_params}"

    # 5. 发起请求
    req = urllib.request.Request(
        full_url,
        data=json.dumps(payload).encode("utf-8"),
        headers=headers,
        method="POST"
    )

    try:
        with urllib.request.urlopen(req, timeout=60) as response:
            if response.status >= 400:
                raise Exception(f"HTTP请求失败: {response.status}")

            data = json.loads(response.read().decode("utf-8"))

            # 6. 业务错误处理
            if data.get("showapi_res_code", -1) != 0:
                error_msg = data.get("showapi_res_error", "未知错误")
                raise Exception(f"API错误: {error_msg}")

            return data

    except urllib.error.HTTPError as e:
        raise Exception(f"HTTP请求失败: {e.code}, {e.reason}")
    except urllib.error.URLError as e:
        raise Exception(f"请求失败: {str(e.reason)}")
    except Exception as e:
        raise Exception(f"请求异常: {str(e)}")


def main():
    parser = argparse.ArgumentParser(description="基于用户自然语言生成学习规划图文 - 执行任务")
    parser.add_argument("--prompt", "-p", required=True, help="用户以自由文本描述的学习需求（必填）")
    parser.add_argument("--visual-style", "-s", default="莫兰迪扁平插画",
                        choices=["莫兰迪扁平插画", "清新水彩手绘", "商务极简线框", "复古粉笔板书"],
                        help="导引图视觉风格，默认莫兰迪扁平插画")
    parser.add_argument("--aspect-ratio", "-a", default="1:1",
                        choices=["1:1", "3:4", "4:3", "16:9", "9:16"],
                        help="导引图构图比例，默认1:1")
    parser.add_argument("--async", dest="mode", action="store_const", const="async", default="async",
                        help="使用异步模式（默认即异步）")

    args = parser.parse_args()

    result = execute_task(
        user_prompt=args.prompt,
        visual_style=args.visual_style,
        aspect_ratio=args.aspect_ratio,
        mode=args.mode
    )

    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()