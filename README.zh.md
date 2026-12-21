# dsh-fault-find-ops

本月找茬：每月用坏输入主动攻击 1 个自家工具，抓「能编译但逻辑错」类缺陷（被动发现占账本 70%，本规程补主动发现位）。触发词：找茬 / 喂坏输入 / 本月找茬。

把 `fault-find-ops` 技能打包成 DSH bundle：装一次，技能自动注册进你的 DSH 会话。

## 安装

```
dsh plugin install dsh-fault-find-ops
```

## 包内有什么

- `skills/fault-find-ops/SKILL.md` - 操作规程正文（中文，带触发词）
- `index.js` - 插件加载时经 `ctx.skills.register()` 注册技能
- MIT 许可。无遥测、无网络调用。

## 作者

ZZR-rui-997
