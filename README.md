# cinematic-3d-site

一个主题 + 可选的 3D 模型（Sketchfab CC 模型、素材库或上传的 GLB，也可以不用模型）→ 滚动叙事的电影感静态网站。Opus 5.5 规划每节的镜头和文案，sub-agent 并行写各节、截图自查，再统一检查、评估、生成许可证页；可选录屏 MP4 和一键部署到 S3 + CloudFront。6 个风格预置；页面界面还可以按一份 [DESIGN.md](#设计规范designmd) 设计规范来写。

本仓库从 [explainer_video_platform](https://github.com/liangruibupt/explainer_video_platform) 拆分出来（原来的 `/site` 页面，PR #59、#60、#61），用 `git filter-repo` 保留了这部分代码的提交历史。原来引用平台的共用代码（Opus 调用、Canvas 的检索 / sub-agent / 统一检查、转台渲染、联网检索网关）已复制到本仓库，可以单独运行。拆分的约定见 [docs/SPLIT_CONTRACT.md](docs/SPLIT_CONTRACT.md)。

## 能做什么

设计、步骤和实测见 [docs/SITE.md](docs/SITE.md)，接口约定见 [docs/SITE_CONTRACT.md](docs/SITE_CONTRACT.md)。

1. 写一个主题（任意题目），选网站类型（showcase 展示、story 叙事、place 漫游、brand 品牌，或「自动」）、节数（4–10）和风格预置（6 个：暗场展厅、白色影棚、户外黄昏、工程蓝图、夜景霓虹、极简杂志，或「自动」）。
2. 选模型，也可以不选：Sketchfab 链接（导入前显示许可证；CC BY / CC0 / CC BY-SA 可以部署，Standard 只能本地预览，NC / ND 拒绝）、素材库或上传的 GLB。模型按真实尺寸缩放，减面到主角 15 万 / 配角 3 万三角形，meshopt 压缩，贴图转 WebP。
3. 联网检索事实，Opus 规划每一节的镜头关键帧、文案、部件标注和参数（数字带出处），程序校验相机不穿模、标注的部件存在。
4. 样张与设计约定（可人工确认）→ 多个 sub-agent 并行写各节（写 → 检查 → 截图 → 自查 → 改）→ 统一检查 → 打包 → 评估（JS 错误、空白画面、大小、三角形和 draw call 预算、许可证）。
5. 模型自己也会动：车辆沿路径开、直升机飞，能拆出可动部件时轮子、旋翼和炮塔也会转，见 [模型运动](docs/SITE.md#模型运动)。
6. 网站是纯静态的 `dist/`（three 0.178.0 vendored，不依赖 CDN），在 `/sites/<id>/` 预览；附许可证与署名页。可选滚动录屏 MP4（可导入素材库），部署要人工点按钮，有许可证限制的模型会拦住部署。
7. **作品集**（侧边栏，`/works`）：所有网站的卡片，带缩略图（第一节 p≈0.5 的评估截图，缩成 480 px 的 JPEG，存为 `eval/thumb.jpg`）、状态、类型、风格、DESIGN.md 来源、评估结果、是否部署和录屏。可以搜索标题、主题、DESIGN.md 品牌或模板，按状态、网站类型、风格、设计规范、已部署、有录屏筛选，按最新、最早或标题排序。筛选条件写在网址里（如 `/works?status=done&preset=night-neon`），可以收藏或分享。「3D 网站」页的「最近的网站」只显示最近 8 个，其余在作品集里。

验收实测（在 explainer_video_platform 里跑的，三个用例并行，「自动」预置，不部署）：T1 showcase（三个 CC BY 模型）17 分钟、$4.65，dist 10.5 MB；T2 story（无模型）10 分钟、$3.37，2.9 MB；T3 brand（无模型）13 分钟、$3.78，2.9 MB。三个都通过评估的必须项，建议项没有失败。详见 [docs/SITE.md](docs/SITE.md#结果)。

![T1 各节 p=0.5 总览](docs/media/site/acc_t1.jpg)

模型：ZTZ-99A、ZTL-11、Changhe Z-10，作者 42manako，CC BY 4.0，已减面压缩。

**参考案例**

VibeFather 和 awesome-design-md 的 `DESIGN.md` 可以直接在生成器里选用，见[设计规范：DESIGN.md](#设计规范designmd)。

- **[VibeFather](https://vibefather.ai/)**：1,240 个网站模板，每个都附带完整提示词，并标注用的是哪个模型（包括 GLM-5.4、Kimi K3.1 Pro、Opus 5.5 等）。站上有同一提示词交给不同模型生成的并排对比，也有 10 个模型的"鹈鹕骑自行车" SVG 基准。每个模板配一份 DESIGN.md，可以通过 Skill、MCP 或 npx vibefather add 取用，个人非商用免费。
- **[桜幻想 Sakura Fantasy](https://sakura.billpwchan.art/)**（[源码](https://github.com/billpwchan/sakura-fantasy)）：在浏览器里实时渲染的日本河谷乘船之旅，three.js 加约 1 万行原生 JavaScript，不用引擎和框架。七个场景（晨雾浅滩、樱花道、朱红太鼓桥、五重塔村、竹林峡、千本鸟居、湖中鸟居），四季、任意时刻、五种天气；植物来自日本真实植物的 CC0 扫描，船夫用双骨骼 IK 摇橹，水面有拉伸碎裂的倒影和船尾波；配乐按地点、季节和时刻实时作曲（筝、尺八、笙，加京都等地的寺院和庭园录音）。作者说明全部代码、着色器、Blender 资产脚本和音频构建由 Claude Code 编写，自己负责方向和按截图、真机帧时间审阅。可参考镜头叙事、光照天气、水面、实时配乐和性能分级加载的做法。代码 MIT，资产各自许可（CC0、公有领域和少量 CC BY）。
- **[awesome-design-md](https://github.com/VoltAgent/awesome-design-md)**：从真实品牌网站提炼出来的 DESIGN.md 合集，覆盖 Claude、OpenAI、Cursor 等。DESIGN.md 告诉 Agent 页面"应该长什么样"，AGENTS.md 告诉它"怎么构建"，两者是互补的。

## 设计规范：DESIGN.md

`DESIGN.md` 是一份纯 Markdown 的设计规范：配色、字体、间距、组件、该做和不该做的事写在一个文件里，告诉 agent 页面应该长什么样。`AGENTS.md` 告诉 agent 怎么构建，两者互补。生成网站时可以选一份 `DESIGN.md`，网页的界面（文字、卡片、按钮、标注）按它来写。接口约定见 [docs/DESIGN_MD_CONTRACT.md](docs/DESIGN_MD_CONTRACT.md)，实现细节见 [docs/SITE.md](docs/SITE.md#designmd-设计规范)。

两个来源：

- **[VibeFather](https://vibefather.ai/)**：1,240 个网站模板，每个都附带完整提示词，并标注用的是哪个模型（包括 GLM-5.4、Kimi K3.1 Pro、Opus 5.5 等）。站上有同一提示词交给不同模型生成的并排对比，也有 10 个模型的"鹈鹕骑自行车" SVG 基准。每个模板配一份 DESIGN.md，可以通过 Skill、MCP 或 npx vibefather add 取用，个人非商用免费。
- **[awesome-design-md](https://github.com/VoltAgent/awesome-design-md)**：从真实品牌网站提炼出来的 DESIGN.md 合集，覆盖 Claude、OpenAI、Cursor 等。DESIGN.md 告诉 Agent 页面"应该长什么样"，AGENTS.md 告诉它"怎么构建"，两者是互补的。

**在生成器里用**：新建页有「设计规范（DESIGN.md，可选）」，四个选项：

- **不用**（默认）：和以前一样，只按风格预置设计。
- **awesome-design-md**：不用记品牌名。「分类」下拉（AI 平台、开发工具、金融、汽车等，按仓库 README 的分组）和「品牌」下拉（按分类分组）直接选；下面的列表按分类列出每个品牌和一句风格描述，点一下就选中。也可以输入词按名称或描述筛选，比如 `dark`、`serif`。
- **VibeFather**：不用记模板名。打开就列出模板卡片（预览图、标题、简介、生成它的模型），用「类型」（落地页、作品集、游戏、讲解……）、「风格」（极简、杂志、暗色……）和「生成模型」三个下拉缩小范围，关键词可选。每次最多显示 50 个。
- **粘贴**：直接粘贴一份自己的 `DESIGN.md`。

选 awesome-design-md 或 VibeFather 时，上方有「到网站上挑」的链接，在新窗口打开：awesome-design-md 是 [getdesign.md](https://getdesign.md)（每个品牌的预览）和 [GitHub 仓库](https://github.com/VoltAgent/awesome-design-md)（按分类的完整列表），VibeFather 是 [vibefather.ai/templates](https://vibefather.ai/templates)（在线演示和提示词）。在那边挑好后，把品牌名、模板标题或页面链接（`getdesign.md/<品牌>`、GitHub 目录、`vibefather.ai/templates/<模板>`）粘贴到筛选框，正好对上一个时会自动选中。

选好后显示名称（带「复制」按钮）、「在新窗口查看」该品牌或模板的页面、许可证，可以展开看全文。作品页显示用的是哪份、链接、许可证，VibeFather 的还显示生成它的模型。

接口：`POST /api/sites` 的请求体加可选的 `design_md: {source, ref?, text?}`，`source` 是 `awesome`、`vibefather` 或 `paste`；`ref` 是品牌目录名（如 `claude`）或模板 slug（如 `3d-flower-garden-toy`），`paste` 时用 `text`。服务端先取到文件再建任务，取不到就返回错误。另有三个查询接口：

- `GET /api/sites/design-md/awesome?q=&category=`：awesome-design-md 的品牌列表，每项带分类和一句描述；`GET /api/sites/design-md/awesome/categories`：分类和品牌数
- `GET /api/sites/design-md/vibefather?q=&limit=&type=&style=`：VibeFather 模板，可按类型、风格筛选；`GET /api/sites/design-md/vibefather/facets`：下拉用的类型和风格
- `GET /api/sites/design-md/preview?source=&ref=`：取一份 `DESIGN.md` 的全文和来源信息（粘贴的不用预览）

**优先级**：人工意见（样张确认时写的）最高；`DESIGN.md` 管页面界面（配色、字体、间距、卡片、按钮、标注、该做和不该做的事）；风格预置管 3D 场景（mood、灯光、后期、文案栏位置、标注样式）。选了 `DESIGN.md` 又选「自动」预置时，预置照常自动挑，只提供 3D 的样子。

**字体不联网**：网站是离线的静态文件。`DESIGN.md` 里写的网络字体换成本地和系统字体栈，并带中文字体兜底，不加字体 CDN，也不用 `@import`。

**许可证**：

- VibeFather 的 `DESIGN.md` 是 CC BY-NC 4.0，个人非商用免费；用了哪份记在网站的许可证页，同时记下生成该模板的模型。商用要另外看 VibeFather 的条款。
- awesome-design-md 仓库是 MIT，但每份文件描述的是一个真实品牌的视觉风格：借鉴其中的规则，不照搬品牌的标志、名称和文案。
- 粘贴的记为「用户提供」。

**存在哪里**：任务目录 `data/sites/<id>/design_md.md`（全文）和 `design_md.json`（来源、链接、许可证、模型、字数、取用时间）；`job.json` 的 `design_md` 只存来源信息，不存全文。生成的网站许可证页 `credits.html` 有一节「设计规范」列出这些信息。

## 快速开始

需要 Python 3、Node 22、FFmpeg，和能调用 Amazon Bedrock（Opus 5.5，us-east-1）的 AWS 凭证。

```bash
# 1. Python 依赖
python3 -m venv ~/.cache/explainer-video/venv
~/.cache/explainer-video/venv/bin/pip install -r server/requirements.txt
~/.cache/explainer-video/venv/bin/python -m playwright install chromium   # 截图、录屏、转台视频

# 2. 处理 GLB 的 Node 包（gltf-transform、meshoptimizer、sharp，版本钉在 infra/site/packages*.txt）
infra/site/setup.sh

# 3. 网页
cd web && npm install && npm run build && cd ..

# 4. 启动
scripts/studio.sh start    # 打开 http://127.0.0.1:8766；stop / status 停止和查看
```

- **FFmpeg**：录屏和转台视频要用。放在 `~/.cache/explainer-video/ffmpeg`（和 explainer_video_platform 共用）或 PATH 上；也可以用环境变量 `FFMPEG` / `FFPROBE` 指定。
- **AWS 凭证**：用这台机器的默认凭证（实例角色或 `~/.aws`）。必需的是 Bedrock 调用 Opus；部署到 S3 + CloudFront 是可选的，只在作品页点「部署」时才用到 S3 和 CloudFront 的权限。
- **Sketchfab token**：导入 Sketchfab 模型要用。按顺序读：设置页的 Sketchfab 卡片 → 环境变量 `SKETCHFAB_TOKEN` → `~/.env` 里的 `SKETCHFAB_TOKEN=` 一行。界面上只显示掩码，代码不打印也不记日志。
- **联网检索（可选）**：research 步骤经 AgentCore Web Search 网关检索事实。运行一次 `~/.cache/explainer-video/venv/bin/python infra/websearch/setup_gateway.py` 建网关，或在设置页填已有的网关地址。没有网关或检索失败时，research 改由 Opus 凭自己的知识写事实表，这些事实没有检索出处。
  - **网关地址从哪里读**（按顺序）：环境变量 `EVP_WEBSEARCH_URL` → 设置页「联网检索」填的地址 → `data/websearch.json` 的 `gateway_url`（`setup_gateway.py` 建网关时写入）。`data/` 不进 git，换机器或新 clone 时这个文件不会跟过来。
  - **已经有网关时不用再建**：比如这台机器上 explainer_video_platform 已经建过，把它的 `data/websearch.json` 复制到本仓库的 `data/`（文件里只有网关 URL 和区域，没有密钥），或者把那个 URL 填进设置页。两边共用同一个网关。
  - **怎么确认生效**：作品页 research 步骤的备注写「检索 N 次，M 条事实」就是联网检索了；写「没有联网检索，使用模型知识」说明没有找到网关地址，`pipeline.log` 第一行会是 `research: web search not configured`。评估里的 `fact_sources`（事实有没有出处链接）也会因此不通过。
  - 调用网关用这台机器的 AWS 凭证（IAM 签名），需要有调用该 AgentCore Gateway 的权限。
- **路径**：数据默认在仓库的 `data/`，工具缓存默认在 `~/.cache/explainer-video`；用环境变量 `SITE_DATA`、`SITE_TOOLS`、`SITE_PYTHON` 改（旧的 `EVP_DATA`、`EVP_TOOLS`、`EVP_PYTHON` 也认，所以装过 explainer_video_platform 的机器不用重装）。

测试：

```bash
cd server && ~/.cache/explainer-video/venv/bin/python -m pytest -q tests
```

## 目录

| 路径 | 内容 |
|---|---|
| `server/app/main.py` | FastAPI 应用：`/api/sites/*`、`/sites/{id}/...`、`/api/settings/*`、`/api/health`，并提供 `web/dist` |
| `server/app/paths.py` | 数据目录、工具缓存、Python、FFmpeg 的位置 |
| `server/app/site/` | 生成器本身：资产、规划、运行时、设计、sub-agent、统一检查、评估、部署、录屏 |
| `server/app/llm.py` | Opus 调用（从 explainer_video_platform 复制） |
| `server/app/canvas/` | 检索、联网检索、sub-agent、统一检查、页面和设计约定的通用部分（从 explainer_video_platform 复制并删减） |
| `server/app/assets/` | 素材库，数据在 `data/library/` |
| `server/app/settings/` | 设置（Sketchfab token、联网检索网关地址） |
| `server/app/previs/assets_build.py` | 转台视频：Playwright + vendored three + FFmpeg |
| `server/tests/` | 测试 |
| `infra/site/` | Node 包安装脚本和 GLB 处理脚本 `glb_tool.mjs` |
| `infra/websearch/` | AgentCore Web Search 网关的建立脚本 |
| `web/` | Vite + React 网页：3D 网站列表和详情、设置 |
| `scripts/studio.sh` | `start` / `stop` / `status`，端口 8766 |
| `docs/` | [SITE.md](docs/SITE.md)（设计和实测）、[SITE_CONTRACT.md](docs/SITE_CONTRACT.md)（接口约定）、[DESIGN_MD_CONTRACT.md](docs/DESIGN_MD_CONTRACT.md)（DESIGN.md 风格来源的接口约定）、[SPLIT_CONTRACT.md](docs/SPLIT_CONTRACT.md)（拆分约定） |

## 与 explainer_video_platform 的区别

- **自己的素材库**：模型存在本仓库的 `data/library/`（`app.assets`），不读平台的素材库。要用平台里的模型，下载 GLB 后在这里上传。录屏 MP4 也导入这个库。
- **转台视频用 Playwright**：模型缩略图和 4 秒转台视频用 Playwright 加载 vendored 的 three.js 渲染，再用 FFmpeg 合成，不依赖平台的 Remotion 3D 预演。
- **没有图生 3D**：平台的图生 3D（Hunyuan3D-2mini，跑在 GPU 上）没有搬过来；生成好的 GLB 可以上传。
- **自己的设置页**：只有 Sketchfab token 和联网检索网关地址两项。
- **端口 8766**：平台工作室用 8765，两个可以同时运行。

## 许可证

本仓库代码使用 [MIT](LICENSE) 许可证。vendored 的 three.js 是 MIT（`server/app/site/runtime/vendor/three/LICENSE`）。

3D 模型各有自己的许可证，导入时记在 `asset.json` 里，生成的网站附「许可证与署名」页 `credits.html`。Sketchfab 模型只接受 CC BY、CC0、CC BY-SA 部署；Standard 只能本地预览；NC 和 ND 拒绝导入（减面压缩算改作）。MIT 只覆盖本仓库的代码，不改变这些模型的许可条款。
