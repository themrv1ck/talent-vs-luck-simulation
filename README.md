# Talent vs Luck

这是一个对论文《Talent vs Luck: the role of randomness in success and failure》的 Python 复刻项目，并额外做了多组机制对照实验和网页展示。

## 你能直接看什么

- 总览网页：`web/index.html`
- 五个机制 + 一个综合分析报告：`web/index.html#report-0`
- 100 人 `10×10` 网格起点特别版：`web/grid_blinking_100.html`
- 综合文字报告：`REPORT.md`
- 特别版报告：`GRID_BLINKING_100_REPORT.md`

## 这套项目包含什么

- 原论文基础实验复刻
- 资助策略实验
- 五个机制版本对照
- 实时网页模拟器
- 动画 GIF、图表、JSON 数据
- 一个 100 人 `10×10` 初始站位的特别版本

## 本地运行

在项目根目录执行：

```bash
python3 -m http.server 8768
```

然后在浏览器打开：

- `web/index.html`
- `web/grid_blinking_100.html`

如果你想通过本地服务访问，就打开 `web/` 目录下对应页面。

## 重新生成图表、网页和报告

先安装依赖，再执行：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m talent_vs_luck.build
```

## 开源说明

这个仓库已经去掉了本地绝对路径、桌面路径、局域网地址和匿名 Netlify 访问信息，适合直接公开。
