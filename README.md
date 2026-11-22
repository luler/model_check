# ModelInspector - 纯前端单页面 AI 模型能力检测平台

OpenAI 兼容接口模型能力检测工具，**100% 纯前端浏览器直接运行（纯静态单页面应用）**，已完全本地化所有静态依赖（JS/CSS/字体/图标全部离线可用，无需担心 CDN 失效或网络受限），无需任何后端服务（无需 Node.js / Python / 任何构建与编译），直接在浏览器双击打开 [`index.html`](file:///D:/work/web_projects/model_check/index.html) 即可使用。

---

## ⚡ 核心能力与升级特性

1. **🎨 对话检测 / 图片生成 / 图片编辑 双模式自由切换**：
   - **默认模式**：保持原有的「💬 对话 / 多模态模型检测」（涵盖基础连通、深度思考链、视觉多模态真值校验、原生工具调用、鹈鹕单车 SVG 动画基准）。
   - **一键切换**：点击顶部导航栏或横幅的「🎨 图片生成 / 编辑检测」即可无缝切换为图像专项检测模式。
   - **生图参数可在页面按需配置（极简默认，兼容所有大模型与中转接口）**：
     - **提示词 (Prompt)**：默认预设 `一只戴着复古墨镜在赛博朋克霓虹街头滑板的柴犬，电影级光影，8k高分辨率壁纸`（支持自定义与一键重置）。
     - **极简传参默认**：默认**仅传递必需的 `model` 与 `prompt`**，自动省去非常用参数（如 `quality`、`style`、`response_format`、`n` 以及严禁污染生图接口的 `max_tokens`），杜绝因非 DALL-E 3 模型不支持 `quality` 或 `style` 而抛出 `quality is not supported by text image queue` 等报错。
     - **按需扩展参数**：
       - **图片尺寸 (Size)**：默认不传（使用模型缺省尺寸）；可选 `1024x1024`、`512x512`、`768x768`、`1792x1024`、`1024x1792`、`1536x1024`、`1024x1536`。
       - **画质 (Quality)**：默认不传（兼容所有模型）；专为 DALL-E 3 可选 `standard` 与 `hd`。
       - **风格 (Style)**：默认不传（兼容所有模型）；专为 DALL-E 3 可选 `vivid` 与 `natural`。
       - **返回格式 (Response Format)**：默认不传（自适应服务端返回的 URL 或 Base64）；可选显式指定 `url` 或 `b64_json`。
       - **生成张数 (N)**：默认 1 张（不传参，仅在设为大于 1 时向接口传递）。
   - **图片编辑精简传参与自定义换图**：
     - **极简 FormData**：默认仅向 `/images/edits` 传递 `model`、`prompt` 与 `image` 二进制文件，不额外附加 `n`、`size`、`response_format` 等非常用字段，最大程度保障中转网关兼容性。
     - **默认底图**：默认加载 [`image/example.jpg`](file:///D:/work/web_projects/model_check/image/example.jpg) 并提供高保真预览与点击放大。
     - **离线安全增强**：内置 `js/default_example_image.js` Base64 兜底机制，即使在 Chromium 最严苛的 `file:///` 本地文件安全策略下也能 100% 稳定生成编辑所需的二进制 Blob 文件。
     - **自定义换图**：支持直接上传本地任意图片作为编辑底图，并提供一键重置回默认底图。
     - **编辑提示词**：默认 `把背景中的植物全部换成盛开的向日葵花海，风格自然`（支持自定义与一键重置）。
   - **超时阈值动态自适应**：
     - 对话检测模式默认请求超时阈值为 **60 秒**。
     - 图片生成与编辑模式因扩散模型与文生图排队较长，默认请求超时阈值自动设为 **120 秒**（支持在页面 5 ~ 600 秒自由调节并持久化记忆）。
   - **专属生图/编辑结果展示与全屏灯箱 (Lightbox)**：
     - 支持表格视图与卡片视图自由切换。
     - 缩略图清晰展示原图与生成/编辑效果，点击可触发全屏沉浸式图片灯箱，支持大图放大查看、Prompt 对比与在线图片新标签页打开。
     - 支持通信报文抓包审计，完整还原 `/images/generations` 与 `/images/edits` (multipart/form-data) 请求和响应。
   - **检测结果浏览器本地持久化 (刷新不丢失，双模式数据隔离)**：
     - **双轨持久化保存**：检测完成后的结果会自动实时保存至浏览器 **IndexedDB**（海量存储无 5MB 上限，完整保留通信报文抓包与图片 Base64）与 **LocalStorage**（极速轻量同步缓存），彻底杜绝浏览器 5MB 配额溢出导致的无法保存问题，刷新页面依然完整保留。
     - **严格隔离**：对话模型检测结果与图片生图/编辑结果完全隔离存储，切换或刷新时绝不混淆或误展示。
     - **完整展示所有检测项**：表格与卡片始终完整展示所有评测维度，跳过或未参与检测的维度统一显式标明「未检测」。
     - **单项重新检测**：
       - 表格每行右侧操作栏提供清晰的「↻ 重测」按钮，支持对单个模型重新检测所有当前选中的项目；
       - 未检测维度药丸胶囊支持点击直接发起该单一维度的精准检测与增量更新，不覆盖该模型其他已通过的维度数据。
2. **🎯 整合 LM-Detector 模型指纹识别 (深度识别 API 真实模型)**：
   - **背景**：中转站或第三方 API 常声称提供某个顶级模型，实际底层可能被降级或偷换成廉价模型。
   - **原理**：整合 [Ikaleio/lm-detector](https://github.com/Ikaleio/lm-detector) 模型指纹检测算法。让模型凭第一反应写出 300 个 1–355 之间的无语义整数，通过整数频率分布（Hellinger 空间）、有序分块特征、马尔可夫转移矩阵以及一阶自相关性，与参考样本库进行 LDA 投影与闭集温度校准比对。
   - **基础连通检测联动**：
     - 勾选「连通/指纹 (Chat)」后，自动向模型发送指纹探针提示词（支持在侧边栏「🎲 随机换题」与「↺ 恢复默认」自定义编辑）。
     - 只要模型接口连通并返回回答，基础对话即判定通过；同时自动运行纯前端指纹提取与评分计算。
     - **模型可能性排行**：在表格气泡与卡片视图中实时标注最匹配的真实模型及置信度（如 `Claude 3.5 Sonnet (98.2%)` 或 `gpt-4o (96.8%)`）。
     - **全维度指纹诊断抽屉**：点击对话气泡即可弹出查看：
       - 🎯 **最可能匹配模型** 与相对置信度；
       - 📊 **全量主流模型可能性完整排行**（前 5 项高亮对比、一键展开全量模型、动画置信度进度条、分值统计）；
       - 🔬 **伪随机序列统计诊断**（Lag-1 一阶自相关性、小步长变化占比、模型伪随机特征吻合度）；
       - 📜 **完整请求报文与模型原始回复**。
3. **🐍 Python 一键更新样本库与提示词 (最简实现)**：
   - 提供根目录轻量脚本 [`update_detector_data.py`](file:///D:/work/web_projects/model_check/update_detector_data.py)，**无需安装任何额外第三方依赖包**（基于 Python 3 标准库，无 numpy / requests 依赖）。
   - 运行 `python update_detector_data.py` 即可自动从 upstream GitHub 仓库同步最新多语言提示词模板、参考样本库与检测器权重，自动生成前端离线 Base64 模块 `js/lm_detector_data.js`，并自动为 `index.html` 写入防缓存版本号（如 `?v=20261027_050250`），刷新浏览器即刻生效！
4. **📦 静态资源完全本地化 (100% Offline-Ready)**：
   - 使用 `image/favicon.png` 作为网站标准 Favicon 与导航栏品牌图标。
   - 所有依赖的 JS 库（`Tailwind CSS`、`Vue 3`、`Canvas Confetti`）已全部下载至本地 `js/` 目录。
   - 依赖的英文字体（`Plus Jakarta Sans` 与 `JetBrains Mono`）及 WOFF2 字体包已全部本地化至 `fonts/` 与 `css/fonts.css`，彻底解除对外部 Google Fonts 与公共 CDN 的依赖。
3. **🧠 思考输出解析与展示 (Reasoning / Thinking)**：
   - 全面兼容支持推理模型（如 DeepSeek-R1、OpenAI o1/o3-mini 系列、Claude 3.7 Sonnet 思考模式等）。
   - 请求体始终显式携带 `stream` 字段，默认 `false`；可在左栏开启「流式返回」，开启后为 `stream: true` 并按 SSE 增量还原完整思考链。
   - 请求显式携带 `reasoning_effort`（左栏可选择 high / medium / low，默认 **high**）。
   - 自动提取 `reasoning_content`、`reasoning`、`thought` 字段以及正文中内嵌的 `<think>...</think>` 思考标签。
   - 判定严格：字段为 `null`/空串/纯空白视为未返回；仅有 `reasoning_tokens` 计数而无思考文本也不算支持。
   - 思考链与最终回答自动分离展示，支持一键折叠/展开、字数统计，并在基础对话测试与报文抓包中实时可查。
3. **🚴 鹈鹕骑单车测试检测 (Pelican Riding a Bicycle Benchmark)**：
   - 针对大模型代码生成与 SVG/HTML 复杂动画能力的经典高难度基准测试。
   - 发送基准测试提示词：`生成一个svg动画：鹈鹕骑自行车，用H5给我展示下`（支持用户在面板中自定义编辑提示词）。
   - 自动检测并提取模型返回中的 ````html / ````xml / `<svg>` 代码段，严格校验是否包含完整 SVG 元素与 CSS/SMIL 动画。
4. **🎨 鹈鹕测试 HTML/SVG 动画实时渲染沙箱 (Live Sandbox Modal)**：
   - 内置安全沙箱 `iframe` 容器，直接在页面中**即时渲染运行**模型返回的 HTML/SVG 动画。
   - **多模型对比切换**：已测试模型一键切换查看不同模型生成的鹈鹕单车动画效果。
   - **实时代码编辑/黏贴**：支持在线编辑或粘贴任意 HTML/SVG 源码并即时重新渲染。
   - **画布背景切换**：支持深色背景、浅色背景、透明棋盘格背景一键切换。
   - **多端视口模拟**：支持桌面端比例、移动端比例、全屏模式自由缩放切换。
   - **动画重放与导出**：支持一键重新播放动画、在新标签页打开独立全屏预览、一键导出下载 `.html` 文件。
5. **🔍 完整请求参数与返回报文抓包查看 (Full Traffic Inspector)**：
   - 覆盖**基础对话 (Chat)**、**视觉能力 (Vision)**、**工具调用 (Tools)**、**思考输出 (Thinking)**、**鹈鹕骑单车 (Pelican)** 的全流程抓包。
   - 包含请求 URL、Headers、Payload Body 与服务端原始返回。
   - **多种视图一键切换**：支持「⫤⊨ 并排分栏 (Split View)」、「📤 完整请求 (Request)」、「📥 完整返回 (Response)」、「💻 命令行 cURL」。
   - **API Key 脱敏/明文切换**：支持在查看请求时自由切换 Key 的脱敏显示或明文复制。
   - **一键快捷复制**：支持分别复制请求 JSON、返回 JSON、终端 cURL 命令行，便于在 Terminal / Postman 中复现。
6. **🎯 待检测目标模型多选批量测试 (Multi-Select & Batch)**：
   - 支持**多模型多选/勾选**，随心挑选一个或多个想要测试的模型。
   - 提供「**全选当前筛选**」、「**反选**」、「**清空**」一键快捷操作。
   - 支持**手动添加任意自定义模型 ID** 进勾选列表。
   - 一键执行「**开始检测已选模型 (共 X 个)**」，多选自动开启流水线批量测试，并带实时进度条与随时中断支持。
7. **🔄 刷新页面 & 点击均自动刷新**：
   - 每次刷新页面或点击刷新按钮，均会实时发起网络请求，同步服务端的最新模型列表。
8. **📊 表格与卡片指标点击直达**：
   - 在结果列表中点击任意指标（基础对话、视觉能力、工具调用、思考输出、鹈鹕骑车），均可直接弹出并定位到该测试项的完整报文详情或渲染沙箱。

---

## 📁 项目目录结构

```text
model_check/
├── index.html                # 核心主页面（零后台、纯静态直接双击运行）
├── update_detector_data.py   # LM-Detector 提示词与样本库一键同步脚本 (Python 最简实现)
├── README.md                 # 项目说明文档
├── image/
│   ├── favicon.png           # 站点 Favicon 与 Logo 图标
│   └── example.jpg           # 图片编辑基准测试默认底图
├── css/
│   └── fonts.css             # 本地字体样式定义
├── fonts/                    # 本地 WOFF2 字体文件库（无需外网加载 Google Fonts）
└── js/                       # 本地第三方依赖与指纹检测库
    ├── lm_detector.js        # LM-Detector 纯前端推理引擎 (特征提取、打分排序、闭集校准)
    ├── lm_detector_data.js   # 提示词模板、主流模型样本库与权重 (离线免跨域 Base64)
    ├── tailwindcss.js        # Tailwind CSS 浏览器运行时
    ├── vue.global.prod.min.js # Vue 3 核心生产构建
    ├── confetti.browser.min.js # 庆祝礼花动效
    └── default_example_image.js # example.jpg 离线 Base64 安全加载兜底
```

---

## 💡 深度严格判定原理

- **动态拉取模型**：`GET {BaseURL}/models`，自动解析 `data[].id` 或数组格式。
- **思考输出 (Thinking)**：向 `/chat/completions` 发送高难度推理问题，携带 `reasoning_effort`（默认 high），严格提取 `reasoning_content` 及 `<think>` 标签，统计思考过程长度。
- **全局 Token 长度与鹈鹕单车**：所有请求默认设置 `max_tokens=65536`（64K，可在左栏设置 0-n，设为 0 时不传），避免思考链或长 SVG/H5 代码被截断导致误判。
- **请求参数**：默认携带 `max_tokens=65536`（64K），只发送核心参数（`model`、`messages`，按维度补充 `stream`/`tools`/`reasoning_effort`），不发送 `temperature`、`top_p` 等采样参数。
- **流式兼容**：返回 SSE 时按 `data:` 增量合并后再判定；中转站忽略 `stream` 返回 JSON 时同样可解析。
- **并发调度**：任务按「模型 × 检测维度」拆入任务池，并发数默认 1（串行），可调大；设为 5 时单模型的 5 个维度会同时发起，多模型时最多同时进行 5 个请求。
- **视觉能力 (Vision)**：向 `/chat/completions` 发送动态 Canvas 绘制的 64x64 高对比纯红底色与中心蓝圆图样，排查过滤 20 余种“无法查看图片”的中转拒答假阳性，模型必须识别出色块真值方可判定支持。
- **工具调用 (Tools)**：向 `/chat/completions` 发送标准 `tools` 函数定义，深入解析服务端返回的 `tool_calls` 结构体及参数有效性，严格区分“原生结构化支持”、“仅文本模拟”与“不支持”。
- **鹈鹕骑单车 (Pelican)**：向 `/chat/completions` 发送 SVG 动画生成指令，严格分析返回文本中是否包含有效的 SVG 标签及动画关键帧，并提供一键渲染沙箱。

---

## 🚀 运行方式

无需安装任何环境，无需启动任何服务器：
直接在浏览器双击打开 [`index.html`](file:///D:/work/web_projects/model_check/index.html) 即可使用！

---

## 🤖 GitHub Actions 定时同步与自动发布

项目内置了 GitHub Actions 定时任务 [`.github/workflows/update-detector-and-deploy.yml`](.github/workflows/update-detector-and-deploy.yml)：

- **定时计划**：每天 UTC `01:00`（北京时间 `09:00`）自动执行 `python update_detector_data.py` 检查上游 LM-Detector 样本库更新；若有更新会自动提交回仓库。
- **按需发布（可选，默认关闭）**：**仅当同时配置了 `UPLOAD_API_URL` 与 `PROJECT_CODE` 两个 Secret 时**，才会在检测到更新后自动打包纯前端静态资源为 `.zip` 并推送至后端 `POST /api/uploadProjectDirect` 接口（上传成功后再提交回仓库，避免上传失败导致漏发）；未配置时自动跳过部署步骤，不影响 Fork / 克隆仓库的正常定时同步。
- **手动触发**：支持在 GitHub Actions 页面手动触发（可勾选 `force_deploy` 强制重新打包推送）。

如需启用自动打包推送，请在 GitHub 仓库的 **Settings -> Secrets and variables -> Actions -> Repository secrets** 中同时配置以下两项：

| Secret 名称 | 说明 | 示例 |
| --- | --- | --- |
| `UPLOAD_API_URL` | 项目直传接口地址（若仅填域名会自动补全 `/api/uploadProjectDirect`） | `https://your-domain.com/api/uploadProjectDirect` |
| `PROJECT_CODE` | 接口鉴权所需的项目标识 `code` | `your_project_code` |
