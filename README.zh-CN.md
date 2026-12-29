# Framewright

<p align="center"><img src="docs/public-release/assets/framewright-hero-banner.png" alt="Framewright — 分镜与提示词编译" width="100%"></p>

[Wright Family](https://github.com/jamesltr0701-cell/Wright-Family/blob/main/README.zh-CN.md)　·　[English](README.md)

> 把导演确认的拍法、表演和参考资产编译成分镜、关键帧与视频提示词。

导演决定观众在哪一刻看见 407。先把走位、手的遮挡和切点放进文字分镜。确认后才进入对应的模型路线。每张参考图只承担批准的用途，人物卡可以定身份，握钥匙的姿势仍由这场戏决定。

[先按场景分组](skill/framewright/references/gu-planning.md)。先看能一起上传的场景参考，一场先排一组。对白字数只供粗估。按实排秒数和衔接素材核对最少可行组数，保留导演已批准的边界。制作项目在写词前和编译时都会重查。

首轮提案须由 Python 先生成全片分组回执。后续核时、审定、编译与统筹复核逐步回查。资料变更后保留旧提案，重新核对。旧项目不倒填历史决定。

## 试一场戏

```text
$framewright 用三镜设计交钥匙。前台翻牌之前不能露出 407。先给我切点，暂不写视频提示词。
```

[当前版本说明](versions/iterations/framewright-v5.6.1-release-report.md) · [安装包](skill/framewright/) · [英文完整手册](README.md)。[导演指令登记](skill/framewright/references/craft/camera-motion.md#visible-handheld-on-the-first-draft)是视频初稿必经步骤。全片要求逐组继承，未登记会停止。正式编译前核对当前模型、批准范围和机位依赖。生成和付费另行授权。

## 安装

```text
$skill-installer install the skill from https://github.com/jamesltr0701-cell/Framewright/tree/main/skill/framewright
```

安装后在新对话里使用 `$framewright`。
