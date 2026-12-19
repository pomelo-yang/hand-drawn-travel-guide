# GitHub Actions 自动发布说明

## 机制

推送符合格式的 tag，或在 Actions 页手动触发，CI 向 SkillHub 提交发布请求。审核由平台自动执行，CI 轮询详情接口确认结果。

```text
改代码 → commit → git tag v1.0.1 → git push origin v1.0.1
   → Actions 触发 → 本地预检 → 提交发布 → 平台三线安全审核
   → CI 轮询 latestVersion → 版本匹配则确认上线
```

## 配置 Secret

| 项 | 值 |
|---|---|
| 名称 | `SKILLHUB_TOKEN` |
| 获取位置 | SkillHub 个人中心 > API keys |
| 格式 | `skh_` 开头 |
| 作用 | CI 向 SkillHub 提交发布的凭证 |
| 注意 | 创建时只显示一次，丢失需删除重建 |

路径：仓库 Settings > Secrets and variables > Actions > New repository secret。

## 触发方式

### Tag 触发

版本号从 tag 名提取，去掉 `v` 前缀。tag 必须匹配 `v数字.数字.数字`。

```bash
git tag v1.0.1
git push origin v1.0.1
```

### 手动触发

Actions 页选择 Publish to SkillHub，点 Run workflow，填写 `version` 与可选 `changelog`。

## 版本规则

| 规则 | 说明 |
|---|---|
| 格式 | SemVer，`主版本.次版本.修订号`，如 `1.0.1` |
| 当前版本 | 1.0.1，新增高铁、飞机与落地短驳支持 |
| 递增 | 每次发布必须高于线上版本，重复版本号被拒绝 |
| slug | 固定 `hand-drawn-travel-guide`，发布后不可改 |
| 覆盖 | CI 用 `--version` 覆盖 SKILL.md 内的 version 字段 |

## CI 步骤

| 步骤 | 行为 |
|---|---|
| Resolve version | 从 tag 或输入解析版本与变更说明，校验格式 |
| Verify token | 确认 Secret 存在且格式正确 |
| Publish dry-run | 用内置 CLI 校验 SKILL.md 字段与打包 |
| Publish | 调用 `POST /api/v1/community/skills/publish` 提交发布 |
| Poll review | 每 30 秒查一次详情接口，最长 10 分钟，比对 `latestVersion.version` |
| Summary | 在运行页汇总版本、审核观察结果、技能页链接 |

## 审核状态解读

详情接口 `GET /api/v1/skills/hand-drawn-travel-guide` 返回两个关键字段。

| 字段 | 含义 |
|---|---|
| `latestVersion.version` | 当前线上版本。审核通过后更新为新版本号 |
| `securityReports` | `keen` 为科恩实验室漏洞扫描，`sanbu` 为云鼎实验室 AI 评估。`benign` 表示安全无风险 |

CI 判定审核通过的依据是 `latestVersion.version` 等于本次发布版本。

## 已知边界

1. CI 无法让审核通过。审核三条流水线由 SkillHub 平台执行，CI 只提交与观察。
2. 10 分钟是轮询上限。超时会在 Summary 输出 warning，发布本身已成功提交，到个人中心查看后续状态即可。
3. 托管 runner 在境外，访问国内 API 偶有波动。发布步骤失败时直接 Re-run jobs。
4. CLI 已 vendor 在 `.github/scripts/`，无需 CI 联网安装，版本为 2026.8.5。
5. Token 不会打印到日志。CI 通过环境变量传入，日志中只出现脱敏判断结果。
6. 本工作流只发布 SkillHub。GitHub Release 的 zip 需单独更新，两条分发路径相互独立。

## 同步更新 GitHub Release

CI 不会自动更新 Release。发布新版本后，手动上传新 zip 到对应 tag 的 Release。

```bash
zip -r hand-drawn-travel-guide-skillhub.zip . -x '.git/*' -x '__pycache__/*'
```

然后在 GitHub 仓库 Releases 页编辑 v1.0.1，替换附件。

## 来源

- SkillHub 官方教程 https://skillhub.cn/tutorials
- SkillHub 发布规范 https://skillhub.cn/ai/release.md
- 内置 CLI 源码 `.github/scripts/skillhub_cli.py`，来自 SkillHub 官方安装包
