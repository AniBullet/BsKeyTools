# BsRetargetTools 手验 Checklist

用于 3ds Max 内手动验收。每项记录：场景类型、使用的 list、结果、报错文本或截图。

## 1. 基础打开

使用 VS Code 或 Cursor 冒烟时，先启动已连接 MXSPyCOM 的 3ds Max，将焦点放在目标 `.ms`，再从 **Tasks: Run Task** 运行 **Execute Script in 3ds Max**。后续场景项目在 Max 中逐项验收。

- [ ] 打开 3ds Max 后运行 `BsRetargetTools.ms`，插件窗口正常出现。
- [ ] 打开窗口时没有 MaxScript 报错。
- [ ] 底部状态栏能显示 Root / 必选骨骼 / 可选骨骼 / 下一步提示。
- [ ] 状态栏提示能看出当前缺什么，或是否可以继续下一步。

## 2. List 兼容

- [ ] 旧版 legacy list 可加载，列表内容位置不串行。
- [ ] 新版 v2 list 可加载，额外字段不影响旧 69 个骨骼槽位。
- [ ] Root 为 `~undefined~` 的 list 可加载，不直接崩溃。
- [ ] Root 行缺失的旧 list 可加载，并进入 Root 推断或阻断提示。
- [ ] list 中有场景不存在的骨骼名时，验证阶段给出缺失提示。
- [ ] 加载短行数或异常 list 后，不残留上一个 list 的旧骨骼槽位。

## 3. Root 推断

- [ ] list 内 Root 指向场景现有节点时，状态栏显示 Root 正常。
- [ ] list 内 Root 为 `~undefined~`，但 1 号槽位骨骼有 parent 时，能推断 Root。
- [ ] 场景内存在常见 Root 名称（如 `Root` / `Armature` / `Skeleton`）时，能推断 Root。
- [ ] 无法推断 Root 且拒绝或无法创建占位时，验证 / 创建映射 / 转 Biped 都会提前阻断。
- [ ] Root 缺失时，验证会询问是否在世界原点创建独立占位 Root。
- [ ] 占位 Root 旋转符合当前引擎轴向设置，且不与原骨架建立父子关系。
- [ ] Root 与 Nub 同时缺失时只弹一次合并确认；完成后只弹一次最终验证结果。
- [ ] 用户拒绝自动创建后不再追加第二个缺失提示窗口。
- [ ] 普通验证成功会明确弹出“骨骼映射完整”结果。
- [ ] Root 与质心相同或位于质心子层级时，验证会阻断并明确提示。

## 4. 自动匹配 / 预设识别

- [ ] 空映射状态下点击自动匹配，能识别 Mixamo 并询问是否应用 preset。
- [ ] 空映射状态下点击自动匹配，能识别 CC4 并询问是否应用 preset。
- [ ] 空映射状态下点击自动匹配，能识别 Daz 并询问是否应用 preset。
- [ ] 空映射状态下点击自动匹配，能识别 MMD 并询问是否应用 preset。
- [ ] 应用 preset 后，状态栏立即刷新；可推断 Root 的场景不再显示 Root 异常。
- [ ] 用户取消应用 preset 后，仍继续走普通自动匹配流程。

## 5. 验证按钮

- [ ] 必选骨骼缺失时，验证失败并列出原因。
- [ ] 场景中找不到已映射节点时，验证失败并列出缺失节点。
- [ ] HeadNub / ToeNub / FingerNub 等可自动创建的 Nub 缺失时，仍按原流程询问创建。
- [ ] 手指等可选骨骼缺失时，不阻断基础映射。
- [ ] Hip / Pelvis 等历史重复映射不单独阻断旧 list。

## 6. 创建映射文件

- [ ] 未验证或状态不安全时，点击创建映射会提前阻断，不改变场景。
- [ ] Root 无效时，点击创建映射会提前阻断，不创建错误 mapping。
- [ ] 验证通过后，创建映射文件流程可正常完成。
- [ ] 创建后输出 mapping 文件能被后续重定向流程读取。
- [ ] 保存 list 目标文件无法写入时，会提示并停止，不生成半文件。
- [ ] 创建 Biped 后，Root helper、pose copy / paste、手指重对齐流程仍正常。
- [ ] 创建映射时 pose copy collection 创建和删除后没有 MaxScript 报错。
- [ ] 创建映射前后原骨架质心的父节点保持不变。

## 7. 转 Biped / 重定向

- [ ] Root 或必选骨骼缺失时，转 Biped 提前阻断。
- [ ] 未验证映射或场景无 Biped 时，手动对齐 Biped 会提前阻断。
- [ ] 有 Skin 角色时，原有替换到 Biped 流程可继续。
- [ ] 无 Skin 或 Skin 文件未配置时，原有提示逻辑不变。
- [ ] Skin 文件不存在时，批量/选中重定向会提前阻断。
- [ ] 动画列表为空时，批量/选中重定向会提前阻断。
- [ ] Skin 文件中没有 Biped 时，当前文件会中断并提示/记录，不继续导入导出。
- [ ] 批量导出流程不因状态栏 / Root 推断改动新增报错。

## 8. 回归场景

- [ ] 旧的 CS-BipedDefault.list 工作流可完成。
- [ ] CS-BipedDefault.list 在场景缺少独立 `Root` 时会询问创建占位，不会把 `Bip001` 当 Root。
- [ ] 00.Unreal-UE5.list 工作流可完成。
- [ ] Mixamo-Standard.list 工作流可完成。
- [ ] CC4-Standard.list 工作流可完成。
- [ ] Daz-Genesis8.list 工作流可完成。
- [ ] MMD-Standard.list 工作流可完成。

## 9. 记录模板

```text
场景:
list:
步骤:
结果:
状态栏:
报错/截图:
是否阻断了危险操作:
```
