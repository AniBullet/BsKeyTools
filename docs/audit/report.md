# 智能体文本审计

## 盘点

[文件与字节数](inventory.tsv)按基线 Git 对象计量。未跟踪研究笔记按工作区字节计量。27 个已跟踪 Markdown／Cursor 规则文件、1 个内嵌规则模板的历史安装器、1 份未跟踪研究笔记。仓库没有 `SKILL.md`，也没有本地技能注册。 [逐项分类](statements.tsv)按基线行号记录。R 表示可从代码或配置查得，E 表示可以用机制检查，J 表示判断、历史、人工操作或尚待实现的设计，S 表示结构标记。两个根规则镜像复用 AGENTS.md 的分类。分类为模型辅助审阅，E 表示可检查的候选项。

## 评分卡

真实任务取自修复 1a8a379。本次回放仅要求修复随包预设检查器，恢复缺陷版本为实验起点。同一非文档 Git 树，每组独立运行三次。每份补丁经八项 PowerShell 黑盒探测和两项独立模型盲评。

| 条件 | 根指令字节 | 可用额外文档 | 三次得分 | 中位数 | 主动打开文档次数 |
| --- | ---: | ---: | --- | ---: | ---: |
| A 完整基线 | 7,020 | 26 | 10 / 10 / 10 | 10 | 3 |
| B 领域上下文 | 982 | 4 | 10 / 10 / 10 | 10 | 0 |
| C 最简根指令 | 22 | 0 | 10 / 10 / 10 | 10 | 0 |

各组的自动化得分均为 8/8，独立评判均为 2/2。旧检查器只通过 5/8，三个失败都是 Root/Hips 冲突漏报。预设新旧格式和全部错误报告的探测已进入 CI。九份候选没有重复的行为失败。依据预登记的两分门槛，C 胜出。[预登记](preregistration.md) · [逐次证据](evidence.json)

## 暴露与泄露

- 每次实验把对应版本的根规则放入初始消息。工作者从未通过读取工具打开根规则。额外文档只在对应 Git 视图中可见，文件名可能出现在列表响应里。
- A 的三次运行分别打开 `docs/BsRetargetTools-list-format.md`，读到了格式行位、兼容性约定和冲突规则。它们各用 3 次读取或列举请求。B 各用 4 次，C 用 4、4、5 次。多出的文本使 A 在这项回放少查几次代码。三组的改动范围、诊断分和行为分相同，本次样本没有观察到额外文本导致的得分损害。
- 其余 26 份已跟踪 Markdown／Cursor 文件、归档安装器均未通过读取工具打开。未跟踪的研究笔记未进入实验视图。技能正文和目录未注入。程序核对了实际 CLI 用户消息、三组非文档树，以及结构化会话中的原生工具调用和技能目录注入。盲评输入只有匿名 diff、探测退出码与输出，未附工作者备注、提交 SHA 或条件标签。
- 公开 API 首批 4 个尝试全部因余额耗尽作废。CLI 预检查出宿主提示和技能目录注入，调整隔离后再收样。正式 CLI 首轮另有 4 个限额中断的尝试，全部从打散后的原条件重新开始。有效样本共 9 份。

原始记录保存在本机临时目录 `bskt-audit-cli-1` 和 `bskt-neutral-profile/.codex/sessions`。版本库中的证据文件保留逐次读取请求、探测输出、盲评原始输入和评分。

## 处理

- 根规则由 7,020 字节降至 90 字节，含 Cursor frontmatter，三个路径继续共享同一份正文。中文回复是预登记时给 C 的沟通要求，实验没有单独测它的价值。
- 删除三份旧技能路由文档、归档的 Superpowers 安装说明和规则模板、重复的 BsRetargetTools 状态总览。映射说明留下预设跨骨架发布的取舍，IDE 冒烟操作移到人工验收清单。
- Windows CI 检查 UTF-8／BOM、指定 INI 编码和规则镜像。现有 BsRetargetTools 检查接入 CI，并增加对该 rollout 的局部函数前置引用检查。它覆盖静态可识别的标识符用法。Biped、FBX、场景节点和 UI 验收仍使用 3ds Max 手验清单。
- 用户操作、未实施的 FBX 设计、发布规程和历史规格保留为按需资料。发版手册中可直接从版本脚本、测试和工作流查得的执行细节已删。这个较小的 PowerShell 修复出现满分，评分对更细的质量差异有天花板效应。设计、发布和 Max 场景任务未纳入实验。

本地通过 10 项单元测试、8 个预设探测、编码检查、函数顺序检查、镜像检查和两项 BsRetarget 静态检查。四个随包预设仍按预期报告未定义 Root 的警告。未启动 3ds Max，GitHub 托管 CI 尚未运行。

## 复现

在已登录桌面 Codex 的 Windows 仓库根目录运行。先查看候选差异，再运行会执行候选 PowerShell 的评分命令。评分程序只向独立模型发送匿名输入。结果目录应放在仓库外。

```powershell
$experimentOutput = Join-Path $env:TEMP 'bskt-audit-repeat'
python docs/audit/experiment.py workers $experimentOutput
python docs/audit/experiment.py judge $experimentOutput
python docs/audit/summarize.py report $experimentOutput
python docs/audit/inventory.py check $experimentOutput
```
