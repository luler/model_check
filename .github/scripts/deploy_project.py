#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ModelInspector 静态项目打包与接口直传脚本

打包纯前端静态资源为 .zip，并以 multipart/form-data 方式推送到后端
POST /api/uploadProjectDirect 接口（参数: code, file）。
零第三方依赖，仅使用 Python 3 标准库。
"""

import argparse
import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from datetime import datetime, timezone
from pathlib import Path

# 确保在 Windows 控制台环境下输出 UTF-8
if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

MAX_ZIP_BYTES = 128 * 1024 * 1024  # 128 MB（与服务端校验保持一致）
SYNC_FILE_LIMIT = 1000  # 超过 1000 个文件服务端会转后台异步解压

# 打包时忽略的目录名（不区分大小写）
EXCLUDED_DIRS = {
    ".git",
    ".github",
    ".idea",
    ".vscode",
    "__pycache__",
    "node_modules",
    "scratch",
    "dist",
    "build",
    "tmp",
    "temp",
}

# 打包时忽略的文件名（小写匹配）
EXCLUDED_FILES = {
    ".gitignore",
    ".gitattributes",
    ".ds_store",
    "thumbs.db",
    "desktop.ini",
    "readme.md",
    "license",
    "license.md",
    "package.json",
    "package-lock.json",
    "requirements.txt",
}

# 打包时忽略的扩展名（小写匹配，服务端亦会剔除 .php）
EXCLUDED_EXTS = {
    ".py",
    ".pyc",
    ".pyo",
    ".php",
    ".md",
    ".zip",
    ".tar",
    ".gz",
    ".7z",
    ".rar",
    ".log",
    ".tmp",
    ".bak",
    ".swp",
    ".swo",
    ".sh",
    ".bat",
    ".ps1",
}


def detect_version_tag(root_dir: Path) -> str:
    """从 index.html 的 lm_detector_data.js?v=... 中提取版本标识"""
    index_path = root_dir / "index.html"
    if index_path.exists():
        content = index_path.read_text(encoding="utf-8", errors="ignore")
        match = re.search(
            r'js/lm_detector_data\.js\?v=([0-9A-Za-z_-]+)',
            content,
        )
        if match:
            return match.group(1)
    return datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")


def collect_project_files(root_dir: Path) -> list[tuple[Path, str]]:
    """收集需要打包的静态站点文件，返回 (绝对路径, zip 内 POSIX 相对路径) 列表"""
    files: list[tuple[Path, str]] = []
    root_resolved = root_dir.resolve()

    for dirpath, dirnames, filenames in os.walk(root_resolved):
        # 过滤隐藏目录与排除目录（原地修改以剪枝遍历）
        dirnames[:] = sorted(
            d for d in dirnames
            if not d.startswith(".") and d.lower() not in EXCLUDED_DIRS
        )

        current_dir = Path(dirpath)
        for filename in sorted(filenames):
            if filename.startswith("."):
                continue
            lower_name = filename.lower()
            if lower_name in EXCLUDED_FILES:
                continue

            file_path = current_dir / filename
            if file_path.suffix.lower() in EXCLUDED_EXTS:
                continue
            if not file_path.is_file():
                continue

            # 跳过 0 字节文件：服务端解压时按 crc == 0 判定目录，空文件会导致误建目录
            if file_path.stat().st_size == 0:
                rel_warn = file_path.relative_to(root_resolved).as_posix()
                print(f"  [!] 跳过 0 字节文件（避免服务端 crc==0 误判为目录）: {rel_warn}")
                continue

            rel_posix = file_path.relative_to(root_resolved).as_posix()
            files.append((file_path, rel_posix))

    return files


def build_zip_package(root_dir: Path, zip_path: Path) -> tuple[int, int]:
    """将项目静态文件打包为 zip，返回 (文件数, zip 字节大小)"""
    files = collect_project_files(root_dir)
    if not files:
        raise RuntimeError("未收集到任何可打包的静态文件")

    rel_paths = {rel for _, rel in files}
    if "index.html" not in rel_paths:
        raise RuntimeError("打包文件列表中缺少根目录启动文件 index.html")

    if len(files) > SYNC_FILE_LIMIT:
        print(f"  [!] 警告: 文件数量 ({len(files)}) 超过 {SYNC_FILE_LIMIT}，服务端将转后台异步解压")

    zip_path.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for abs_path, rel_posix in files:
            zf.write(abs_path, arcname=rel_posix)

    zip_size = zip_path.stat().st_size
    if zip_size <= 0:
        raise RuntimeError("生成的 zip 文件为空")
    if zip_size > MAX_ZIP_BYTES:
        raise RuntimeError(
            f"生成的 zip 文件过大: {zip_size / (1024 * 1024):.2f} MB（服务端上限 128 MB）"
        )

    print(f"[*] 打包完成: {zip_path.name}")
    print(f"  - 包含文件数: {len(files)}")
    print(f"  - 压缩包大小: {zip_size / (1024 * 1024):.2f} MB ({zip_size:,} 字节)")
    for _, rel_posix in files:
        print(f"    + {rel_posix}")

    return len(files), zip_size


def normalize_upload_url(raw_url: str) -> str:
    """规范化上传接口 URL；若仅配置了域名，自动补全 /api/uploadProjectDirect"""
    url = raw_url.strip()
    if not url:
        raise ValueError("缺少上传接口地址（请配置环境变量或 Secret: UPLOAD_API_URL）")
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("UPLOAD_API_URL 格式无效，必须以 http:// 或 https:// 开头")

    if parsed.path in ("", "/"):
        url = url.rstrip("/") + "/api/uploadProjectDirect"
    return url


def encode_multipart_formdata(code: str, zip_path: Path) -> tuple[bytes, str]:
    """构造标准 multipart/form-data 请求体，携带 code 字段与 file 文件"""
    boundary = f"----ModelCheckBoundary{uuid.uuid4().hex}"
    zip_bytes = zip_path.read_bytes()
    zip_filename = zip_path.name

    parts = [
        f"--{boundary}\r\n".encode("ascii"),
        b'Content-Disposition: form-data; name="code"\r\n\r\n',
        code.encode("utf-8"),
        b"\r\n",
        f"--{boundary}\r\n".encode("ascii"),
        (
            f'Content-Disposition: form-data; name="file"; filename="{zip_filename}"\r\n'
            f"Content-Type: application/zip\r\n\r\n"
        ).encode("utf-8"),
        zip_bytes,
        b"\r\n",
        f"--{boundary}--\r\n".encode("ascii"),
    ]
    body = b"".join(parts)
    content_type = f"multipart/form-data; boundary={boundary}"
    return body, content_type


def upload_zip(
    api_url: str,
    project_code: str,
    zip_path: Path,
    timeout: int = 120,
    max_retries: int = 3,
) -> dict:
    """向 /api/uploadProjectDirect 推送 zip 包，并校验服务端 JSON 响应"""
    body, content_type = encode_multipart_formdata(project_code, zip_path)
    headers = {
        "Content-Type": content_type,
        "Content-Length": str(len(body)),
        "Accept": "application/json",
        "User-Agent": "ModelCheck-AutoDeploy/1.0",
    }

    last_error = None
    for attempt in range(1, max_retries + 1):
        print(f"[*] 正在上传 {zip_path.name} 到发布接口（第 {attempt}/{max_retries} 次尝试）...")
        req = urllib.request.Request(api_url, data=body, headers=headers, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                status = resp.status
                raw_text = resp.read().decode("utf-8", errors="replace").strip()
                return validate_api_response(status, raw_text)
        except urllib.error.HTTPError as e:
            err_body = ""
            try:
                err_body = e.read().decode("utf-8", errors="replace").strip()
            except Exception:
                pass
            last_error = RuntimeError(f"HTTP {e.code} 错误: {err_body[:500] or e.reason}")
            # 4xx 属于参数或业务错误，无需重试
            if 400 <= e.code < 500:
                raise last_error
            print(f"  [!] 服务端返回 {e.code}，准备重试: {err_body[:200]}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            last_error = RuntimeError(f"网络请求异常: {e}")
            print(f"  [!] 网络异常，准备重试: {e}")

        if attempt < max_retries:
            sleep_sec = 5 * attempt
            print(f"  [*] {sleep_sec} 秒后重试...")
            time.sleep(sleep_sec)

    raise RuntimeError(f"上传失败（已重试 {max_retries} 次）: {last_error}")


def validate_api_response(status: int, raw_text: str) -> dict:
    """校验接口响应 HTTP 状态码与业务 JSON 返回"""
    if not (200 <= status < 300):
        raise RuntimeError(f"上传接口返回异常状态码 HTTP {status}: {raw_text[:500]}")

    try:
        payload = json.loads(raw_text)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"上传接口未返回有效 JSON（HTTP {status}）: {raw_text[:500]}") from e

    if not isinstance(payload, dict):
        raise RuntimeError(f"上传接口返回 JSON 结构异常: {raw_text[:500]}")

    # ThinkPHP successResponse / CommonException 标准结构含 code 字段（成功为 200）
    if "code" in payload:
        try:
            biz_code = int(payload["code"])
        except (TypeError, ValueError):
            biz_code = -1
        if biz_code != 200:
            msg = payload.get("message") or payload.get("msg") or raw_text[:300]
            raise RuntimeError(f"接口返回业务失败 (code={payload['code']}): {msg}")

    return payload


def write_github_summary(version_tag: str, file_count: int, zip_size: int, payload: dict) -> None:
    """若处于 GitHub Actions 环境，追加本次部署结果到 Job Summary"""
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary_path:
        return

    info = payload.get("info") if isinstance(payload.get("info"), dict) else {}
    data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
    preview_url = info.get("url") or data.get("url") or ""
    message = payload.get("message") or payload.get("msg") or "提交成功"

    lines = [
        "### 🚀 自动部署结果",
        "",
        f"- **数据版本**: `{version_tag}`",
        f"- **打包文件数**: `{file_count}`",
        f"- **压缩包体积**: `{zip_size / (1024 * 1024):.2f} MB`",
        f"- **接口响应**: `{message}`",
    ]
    if preview_url:
        lines.append(f"- **访问地址**: {preview_url}")
    lines.append("")

    with open(summary_path, "a", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")


def main() -> int:
    parser = argparse.ArgumentParser(description="打包静态项目并推送到 uploadProjectDirect 接口")
    parser.add_argument(
        "--root",
        type=str,
        default=str(Path(__file__).resolve().parents[2]),
        help="项目根目录路径（默认自动定位仓库根目录）",
    )
    parser.add_argument(
        "--url",
        type=str,
        default=os.environ.get("UPLOAD_API_URL", ""),
        help="上传接口地址（默认读取环境变量 UPLOAD_API_URL）",
    )
    parser.add_argument(
        "--code",
        type=str,
        default=os.environ.get("PROJECT_CODE", ""),
        help="项目标识 code（默认读取环境变量 PROJECT_CODE）",
    )
    parser.add_argument(
        "--timeout",
        type=int,
        default=int(os.environ.get("UPLOAD_TIMEOUT", "120")),
        help="上传超时秒数（默认 120）",
    )
    parser.add_argument(
        "--output-zip",
        type=str,
        default="",
        help="指定生成的 zip 输出路径（不指定则使用临时目录并自动清理）",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="仅打包并校验 zip，不实际发送 HTTP 上传请求",
    )
    args = parser.parse_args()

    root_dir = Path(args.root).resolve()
    version_tag = detect_version_tag(root_dir)
    zip_filename = f"model_check_{version_tag}.zip"

    print("=" * 60)
    print(" 📦 ModelInspector 项目打包与推送工具")
    print("=" * 60)
    print(f"[*] 项目根目录: {root_dir}")
    print(f"[*] 当前数据版本: {version_tag}")

    temp_ctx = None
    try:
        if args.output_zip:
            zip_path = Path(args.output_zip).resolve()
        else:
            temp_ctx = tempfile.TemporaryDirectory(prefix="model_check_pkg_")
            zip_path = Path(temp_ctx.name) / zip_filename

        file_count, zip_size = build_zip_package(root_dir, zip_path)

        if args.dry_run:
            print("✅ Dry-run 完成：压缩包已生成并通过校验，未发起上传。")
            return 0

        api_url = normalize_upload_url(args.url)
        project_code = args.code.strip()
        if not project_code:
            raise ValueError("缺少项目标识 code（请配置环境变量或 Secret: PROJECT_CODE）")

        payload = upload_zip(
            api_url=api_url,
            project_code=project_code,
            zip_path=zip_path,
            timeout=args.timeout,
        )

        info = payload.get("info") if isinstance(payload.get("info"), dict) else {}
        data = payload.get("data") if isinstance(payload.get("data"), dict) else {}
        preview_url = info.get("url") or data.get("url") or ""
        message = payload.get("message") or payload.get("msg") or "提交成功"

        print("=" * 60)
        print(f"✅ 推送成功！服务端消息: {message}")
        if preview_url:
            print(f"🔗 预览地址: {preview_url}")
        print("=" * 60)

        write_github_summary(version_tag, file_count, zip_size, payload)
        return 0
    finally:
        if temp_ctx is not None:
            temp_ctx.cleanup()


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:
        print(f"❌ 执行失败: {exc}", file=sys.stderr)
        sys.exit(1)
