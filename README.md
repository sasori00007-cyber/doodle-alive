# 画里来 · Doodle Alive

**第一笔，画里的人醒了。最后一笔，他们又回到纸上。**

[下载 Skill](https://github.com/sasori00007-cyber/doodle-alive/releases/latest/download/doodle-alive.zip)　·　[下载离线放映室](https://github.com/sasori00007-cyber/doodle-alive/releases/latest/download/doodle-alive.html)　·　[通用提示词](PROMPT.md)　·　[看分镜和乐谱](examples/rain/scene.json)

把孩子的原画和孩子对画的解释交给助手。画里的主角会遇见一件小事，试着解决，最后回到原来的笔迹里。整个过程用分层图形、代码和可控动作完成，不调用文生视频、图生视频或视频续写模型。静态生图可选，基础配乐直接在浏览器中合成。

![《接住小雨点》从一张手绘开始，叶子接住雨滴，花儿点头，再回到原画。](preview/rain.gif)

*《接住小雨点》加速预览，使用为示例绘制的原画。安装包附 4:3 原画、背景、动作和完整乐谱。*

如果当前网络打不开 Releases，也可以在 [bundle 目录](bundle) 点开压缩包，再选 Download raw file。

## 1.2 新增三维建模

试试把一张画和这句话一起发给助手。

> 用画里来把这张画做成 3D 音乐动画。先沿我的线条描边，再让画里的东西长出厚度。故事由你想，最后回到这张画。

- **本地建模**　有 Python 3 就能把绘画轮廓拆成截面，生成带形态键和回画动画的 GLB。[灯笼示例](examples/lantern/model.json)包含五个独立部件。
- **精细角色**　用已有模型或接入可用的静态建模工具，例如 Tripo。随包的 Three.js 辅助脚本处理原画对位、握点与手臂运动。人物仍需绑定，动画仍需排练。付费服务需要自己的账号和额度。
- **普通聊天和浏览器**　原来的分层动画功能继续可用。离线放映室走平面路线。是否能做三维、配音和导出视频取决于助手的工具。

```sh
python3 scripts/model3d.py examples/lantern/model.json lantern.glb
```

[三维制作说明与接入示例](references/3d.md)

## 第一次用

把解压后的技能交给你常用的助手。发一张拍正的画，再说一句话。

> 用画里来把这幅画做成音乐绘本。黑色的点是泡泡，咖啡色的是两个人站的台子。片名和故事请你来想。

也可以先试一下内置的《小船送星星》。下载放映室，双击打开，点“播放”。没有安装技能入口也能在下方选照片和片名，直接生成单文件动画。更好的效果来自按这幅画设计的分镜。试试同时选入 examples/rain 中的 drawing.png、sky.png 和 scene.json，看看一滴水如何落在叶子上。

## 按环境选入口

| 环境 | 做法 |
|---|---|
| [Codex](https://developers.openai.com/codex/skills/) | 把 ZIP 内容解压到 `~/.agents/skills/doodle-alive/`，让 SKILL.md 位于该目录第一层。输入 `$doodle-alive` |
| [Claude Code](https://code.claude.com/docs/en/skills) | 解压到 `~/.claude/skills/doodle-alive/`，使用 `/doodle-alive` |
| [WorkBuddy](https://www.codebuddy.cn/docs/workbuddy/From-Beginner-to-Expert-Guide/Function-Description/Skills-Market) | 在技能页选“添加技能 → 上传技能”，选择本地技能包 |
| [千问办公](https://help.aliyun.com/zh/qwenwork/skills-3) | 在“扩展 → 技能”中安装本地技能，保留辅助文件 |
| [豆包工作](https://open.doubao.com/document/doubao-developer-guide/skill-integration-guide)或其他桌面助手 | 有技能包入口时使用 ZIP。普通聊天版若没有入口，把通用提示词和原画交给助手。能生成 JSON 即可把结果带入本地放映室 |

不同产品及账号开放的功能不同。能读图、能运行脚本、能导出视频是三个独立条件。只有普通浏览器也可以完成基础版。浏览器无法录视频时可以先分享 HTML，或用 [脚本导出 MP4](references/render.md)。

## 怎么做得像一本真的绘本

[第一部的镜头和故事](references/direction.md) · [美术与角色](references/art.md) · [节拍、配乐和拟音](references/score.md) · [动画制作](references/render.md) · [片尾](references/outro.md)

首尾用同一张画。片头只露片名和原画，回到原画后默认播放 16 秒的「画里来」分享演示。模拟复制链接和发送画作，分别介绍豆包普通聊天和 WorkBuddy 的用法。中文合成旁白、原创伴奏和动效均已内置，最后一句是「喜欢这个 Skill，欢迎点个 Star」。无需扫码，不会自动点星。纯净版可用 <code>--no-credit</code>。浏览器放映室本地运行，不含追踪器，不自动上传、不自动加星。公开分享自己的作品前，请确认已去掉不希望公开的孩子信息。离线 HTML 含原图像素，命令行封装还可能保留图像元数据。

如果它帮你和孩子一起完成了一部短片，欢迎给项目点一颗 **Star**。
