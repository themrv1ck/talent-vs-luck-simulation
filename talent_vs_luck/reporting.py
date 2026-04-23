from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Dict, Sequence


VARIANT_REPORT_META = {
    "原版": {
        "filename": "01_原版_人物固定_事件游走.html",
        "title": "原版报告：人物固定，事件游走",
        "rule_text": "人物固定不动。幸运和倒霉事件在世界里持续随机游走。",
        "conclusion": "这版最容易制造超级赢家，因为人不动，但机会会反复从同一批人身边经过，复利特别强。",
        "explanation": "它更像“出生位置决定你会不会经常撞上机会”。如果你一开始就在事件更常路过的地方，后面就容易一路滚雪球。",
    },
    "人物移动版": {
        "filename": "02_人物移动_事件游走.html",
        "title": "人物移动版报告：人物游走，事件也游走",
        "rule_text": "人物持续随机移动，速度和转向都按正态波动。幸运和倒霉事件继续随机游走。",
        "conclusion": "人物一旦能主动移动，出生位置红利会明显变弱，系统比原版平很多。",
        "explanation": "这版把“站在对的位置”改成了“会不会在对的时候走到对的位置”。结果还是受运气影响，但不再像原版那样夸张。",
    },
    "人物游走、幸运不动版": {
        "filename": "03_人物游走_幸运不动.html",
        "title": "人物游走、幸运不动版报告",
        "rule_text": "人物持续随机移动。幸运事件固定不动，形成长期好运热点；倒霉事件继续随机游走。",
        "conclusion": "只把好运固定成热点，并没有把系统重新拉回原版那么极端。",
        "explanation": "因为人物也在移动，大家都会扫到这些好运点，所以热点效应存在，但没有强到足以重建原版那种极端不平等。",
    },
    "人物游走、幸运和倒霉都不动版": {
        "filename": "04_人物游走_幸运和倒霉都不动.html",
        "title": "人物游走、幸运和倒霉都不动版报告",
        "rule_text": "人物持续随机移动。幸运和倒霉事件都固定在原地，世界变成一张长期不变的热点地图。",
        "conclusion": "纯固定热点世界没有重新变得更极端，至少在这套规则下没有。",
        "explanation": "原因不是热点没用，而是好运区和霉运区同时固定后，会互相抵消一部分。人物到处走，踩好运区的人也会踩到霉运区，结果没有恢复到原版那种超级集中。",
    },
    "人物移动+事件闪烁耗尽版": {
        "filename": "05_人物移动_事件闪烁耗尽.html",
        "title": "人物移动+事件闪烁耗尽版报告",
        "rule_text": "人物持续随机移动。事件会随机出现和消失，但一旦被触发就永久消失。",
        "conclusion": "这版最平，极端赢家最少，但也把高天赋者的上升空间一起压扁了。",
        "explanation": "这里的好运不能长期复用，坏运也会被耗掉。系统不再奖励“长期反复踩中同一个机会”，所以冠军高度和贫富差距都一起掉下来了。",
    },
}


def write_json(path: Path, payload: Dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2))


def write_json_script(path: Path, global_name: str, payload: Dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        f"window.{global_name} = {json.dumps(payload, ensure_ascii=False, indent=2)};\n"
    )


def _percent(value: float) -> str:
    return f"{value:.2f}%"


def _escape(value: str) -> str:
    return html.escape(value, quote=True)


def _report_card(title: str, value: str) -> str:
    return f"""
      <article class="metric">
        <div>{_escape(title)}</div>
        <strong>{_escape(value)}</strong>
      </article>
    """


def _html_page(
    title: str,
    body: str,
    back_href: str = "../index.html",
    stylesheet_href: str = "../styles.css",
) -> str:
    return f"""<!DOCTYPE html>
<html lang="zh-CN">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1" />
    <title>{_escape(title)}</title>
    <link rel="stylesheet" href="{_escape(stylesheet_href)}" />
  </head>
  <body>
    <main class="page">
      <section class="panel">
        <div class="panel-head">
          <h1>{_escape(title)}</h1>
          <p><a class="report-back" href="{_escape(back_href)}">返回总览</a></p>
        </div>
      </section>
      {body}
    </main>
  </body>
</html>
"""


def build_variant_report_pages(
    summary: Dict[str, object],
    output_dir: Path,
) -> Sequence[Dict[str, str]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    original = summary["mobility_comparison"][0]
    moving = summary["mobility_comparison"][1]
    pages = []

    for row in summary["mobility_comparison"]:
        meta = VARIANT_REPORT_META[row["name"]]
        relative_path = f"reports/{meta['filename']}"
        output_path = output_dir / meta["filename"]
        title = meta["title"]

        if row["name"] == "原版":
            compare_title = "这版说明什么"
            compare_html = """
              <p>原版就是整套实验的基准世界。它告诉你：只要机会会反复从固定人群身边经过，最后的成功分布就会非常极端。</p>
              <p>这也是为什么论文最核心的结论成立：最成功的人往往不是天赋最高的人，而是中上天赋里更走运的那批人。</p>
            """
        else:
            compare_html = f"""
              <div class="table-wrap">
                <table>
                  <thead>
                    <tr>
                      <th>指标</th>
                      <th>本版</th>
                      <th>原版</th>
                      <th>人物移动版</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr>
                      <td>冠军平均 success</td>
                      <td>{row['champion_success_mean']:.2f}</td>
                      <td>{original['champion_success_mean']:.2f}</td>
                      <td>{moving['champion_success_mean']:.2f}</td>
                    </tr>
                    <tr>
                      <td>前 20% success 占比</td>
                      <td>{row['top20_share_mean']:.2%}</td>
                      <td>{original['top20_share_mean']:.2%}</td>
                      <td>{moving['top20_share_mean']:.2%}</td>
                    </tr>
                    <tr>
                      <td>高天赋者存活率</td>
                      <td>{_percent(row['qualified_rate_mean'])}</td>
                      <td>{_percent(original['qualified_rate_mean'])}</td>
                      <td>{_percent(moving['qualified_rate_mean'])}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <p>{_escape(meta['explanation'])}</p>
            """
            compare_title = "和基准版对比"

        cards = "".join(
            [
                _report_card("冠军平均 talent", f"{row['best_talent_mean']:.3f}"),
                _report_card("冠军平均 success", f"{row['champion_success_mean']:.2f}"),
                _report_card("前 20% success 占比", f"{row['top20_share_mean']:.2%}"),
                _report_card("高天赋者存活率", _percent(row["qualified_rate_mean"])),
                _report_card("幸运暴露离散度", f"{row['lucky_std_mean']:.2f}"),
                _report_card(
                    "最高天赋者成为冠军",
                    _percent(row["highest_talent_is_champion_rate"]),
                ),
            ]
        )

        body = f"""
      <section class="panel">
        <div class="panel-head">
          <h2>结论</h2>
          <p>{_escape(meta['conclusion'])}</p>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>规则</h2>
          <p>{_escape(meta['rule_text'])}</p>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>核心指标</h2>
          <p>这组数字是 300 次批量实验的平均结果。</p>
        </div>
        <div class="hero-metrics">{cards}</div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>{_escape(compare_title)}</h2>
          <p>{_escape(meta['explanation'])}</p>
        </div>
        {compare_html}
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>跳转</h2>
          <p>
            <a class="report-back" href="../index.html">总览页面</a>
            |
            <a class="report-back" href="00_综合分析报告.html">综合分析报告</a>
          </p>
        </div>
      </section>
"""
        output_path.write_text(_html_page(title, body))
        pages.append(
            {
                "label": row["name"],
                "description": meta["conclusion"],
                "path": relative_path,
            }
        )

    return pages


def build_comprehensive_report_page(
    summary: Dict[str, object],
    output_path: Path,
    variant_pages: Sequence[Dict[str, str]],
) -> Dict[str, str]:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    mobility_rows = []
    for row in summary["mobility_comparison"]:
        mobility_rows.append(
            f"""
              <tr>
                <td>{_escape(row['name'])}</td>
                <td>{row['best_talent_mean']:.3f}</td>
                <td>{row['champion_success_mean']:.2f}</td>
                <td>{row['top20_share_mean']:.2%}</td>
                <td>{_percent(row['qualified_rate_mean'])}</td>
                <td>{row['lucky_std_mean']:.2f}</td>
                <td>{_percent(row['highest_talent_is_champion_rate'])}</td>
              </tr>
            """
        )

    variant_links = []
    for page in variant_pages:
        variant_links.append(
            f"""
              <article class="case">
                <strong><a class="report-back" href="../{_escape(page['path'])}">{_escape(page['label'])}</a></strong>
                <p>{_escape(page['description'])}</p>
              </article>
            """
        )

    body = f"""
      <section class="panel">
        <div class="panel-head">
          <h2>结论</h2>
          <p>最极端的世界仍然是原版。纯固定热点世界没有重新回到原版那么极端，最平的是事件闪烁并耗尽版。</p>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>五版总表</h2>
          <p>这是 5 个机制版本的批量对照结果。</p>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>版本</th>
                <th>冠军平均 talent</th>
                <th>冠军平均 success</th>
                <th>前 20% success 占比</th>
                <th>高天赋者存活率</th>
                <th>幸运暴露离散度</th>
                <th>最高天赋者成为冠军</th>
              </tr>
            </thead>
            <tbody>
              {''.join(mobility_rows)}
            </tbody>
          </table>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>怎么理解</h2>
          <p>真正决定结果的，不只是有没有热点，而是好运能不能被同一批人持续反复碰到。</p>
        </div>
        <div class="callouts">
          <article class="callout">
            <strong>原版最极端</strong>
            <p>因为人物不动，机会会反复从同样的人群身边飘过，复利最强。</p>
          </article>
          <article class="callout">
            <strong>人物移动会降温</strong>
            <p>一旦人会自己走，出生位置不再那么致命，冠军高度和集中度都会下降。</p>
          </article>
          <article class="callout">
            <strong>纯固定热点没拉回原版</strong>
            <p>好运区和霉运区一起固定后，会互相抵消一部分，系统没有重新极端化。</p>
          </article>
          <article class="callout">
            <strong>事件耗尽最平</strong>
            <p>机会不能被长期复用后，极端赢家最少，但高天赋者的上升空间也一起被压住。</p>
          </article>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>单版本入口</h2>
          <p>下面 5 份是每个机制各自的单独报告。</p>
        </div>
        <div class="cases">
          {''.join(variant_links)}
        </div>
      </section>
"""
    output_path.write_text(_html_page("综合分析报告", body))
    return {
        "label": "综合分析报告",
        "description": "五个机制放在一起看，直接判断谁更极端、谁更平。",
        "path": "reports/00_综合分析报告.html",
    }


def build_embedded_report_sections(
    web_root: Path,
    report_pages: Sequence[Dict[str, str]],
) -> Sequence[Dict[str, str]]:
    sections = []
    for index, page in enumerate(report_pages):
        html_text = (web_root / page["path"]).read_text()
        match = re.search(r"<main class=\"page\">(.*)</main>", html_text, re.S)
        if match is None:
            raise ValueError(f"Failed to extract embedded report body from {page['path']}")
        sections.append(
            {
                "id": f"report-{index}",
                "label": page["label"],
                "description": page["description"],
                "content_html": match.group(1).strip(),
            }
        )
    return sections


def build_grid_blinking_special_page(
    project_root: Path,
    summary: Dict[str, object],
    output_path: Path,
) -> None:
    comparison_rows = []
    for row in summary["comparison_rows"]:
        comparison_rows.append(
            f"""
              <tr>
                <td>{_escape(row['name'])}</td>
                <td>{row['best_talent_mean']:.3f}</td>
                <td>{row['champion_success_mean']:.2f}</td>
                <td>{row['top20_share_mean']:.2%}</td>
                <td>{_percent(row['qualified_rate_mean'])}</td>
                <td>{row['lucky_std_mean']:.2f}</td>
              </tr>
            """
        )

    case_cards = []
    for case in summary["interesting_cases"]:
        case_cards.append(
            f"""
              <article class="case">
                <strong>{_escape(case['title'])}</strong>
                <p>talent: {case['talent']:.3f}</p>
                <p>最终 success: {case['success']:.2f}</p>
                <p>幸运 {case['lucky_events']} 次，倒霉 {case['unlucky_events']} 次</p>
                <p>{_escape(case['comment'])}</p>
              </article>
            """
        )

    metric_cards = "".join(
        [
            _report_card("人物数量", str(summary["config"]["number_of_individuals"])),
            _report_card("事件数量", str(summary["config"]["number_of_events"])),
            _report_card("单次冠军 success", f"{summary['single_run_best_success']:.2f}"),
            _report_card("单次前 20% 占比", f"{summary['top_20_share']:.2%}"),
            _report_card("100 次冠军平均 talent", f"{summary['best_talent_100_mean']:.3f}"),
            _report_card("100 次冠军平均 success", f"{summary['champion_success_100_mean']:.2f}"),
        ]
    )

    body = f"""
      <section class="hero">
        <div class="hero-copy">
          <p class="eyebrow">Special Variant</p>
          <h1>100 人 10×10 起点，人物随机移动，事件闪烁并耗尽</h1>
          <p class="lead">这页只展示一个单独版本：100 个人先整齐站成 10×10，再开始随机移动；事件会随机出现、熄灭，并在被触发后永久消失。</p>
          <div class="hero-metrics">{metric_cards}</div>
        </div>
        <div class="hero-media">
          <img src="{_escape(summary['gif_path'])}" alt="grid blinking animation gif" />
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>结论</h2>
          <p>{_escape(summary['headline'])}</p>
        </div>
        <div class="callouts">
          <article class="callout">
            <strong>起点更整齐</strong>
            <p>人物不是随机撒开，而是规则铺成 10×10 网格。</p>
          </article>
          <article class="callout">
            <strong>移动照样随机</strong>
            <p>一旦实验开始，人物速度和转向都还是按正态波动随机游走。</p>
          </article>
          <article class="callout">
            <strong>机会会耗尽</strong>
            <p>事件不是永久资源，踩中后就会消失，不能无限复用。</p>
          </article>
          <article class="callout">
            <strong>真正比较的是起点结构</strong>
            <p>报告里把它和“同样 100 人、同样规则、但随机起点”的版本直接对照。</p>
          </article>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>对照表</h2>
          <p>这张表只比较“起点随机”和“起点 10×10 网格”两种版本。</p>
        </div>
        <div class="table-wrap">
          <table>
            <thead>
              <tr>
                <th>版本</th>
                <th>冠军平均 talent</th>
                <th>冠军平均 success</th>
                <th>前 20% success 占比</th>
                <th>高天赋者存活率</th>
                <th>幸运暴露离散度</th>
              </tr>
            </thead>
            <tbody>
              {''.join(comparison_rows)}
            </tbody>
          </table>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>图和动画</h2>
          <p>这里直接看这个版本的初始布局、结果分布和动画。</p>
        </div>
        <div class="figure-grid">
          <figure class="figure-card">
            <img src="{_escape(summary['figure_paths']['initial'])}" alt="grid initial snapshot" />
            <figcaption>100 人初始 10×10 网格站位。</figcaption>
          </figure>
          <figure class="figure-card">
            <img src="{_escape(summary['figure_paths']['success_distribution'])}" alt="grid success distribution" />
            <figcaption>这个版本单次实验的 success 分布。</figcaption>
          </figure>
          <figure class="figure-card">
            <img src="{_escape(summary['figure_paths']['talent_success'])}" alt="grid talent success" />
            <figcaption>这个版本里 talent 和 success 的关系。</figcaption>
          </figure>
          <figure class="figure-card">
            <img src="{_escape(summary['gif_path'])}" alt="grid blinking gif" />
            <figcaption>人物开始随机移动后，事件会闪烁并在触发后耗尽。</figcaption>
          </figure>
        </div>
      </section>

      <section class="panel">
        <div class="panel-head">
          <h2>有趣案例</h2>
          <p>不是大道理，直接看这个版本里冒出来的人。</p>
        </div>
        <div class="cases">
          {''.join(case_cards)}
        </div>
      </section>
"""
    output_path.write_text(
        _html_page(
            "100人网格起点 + 闪烁耗尽版",
            body,
            back_href="index.html",
            stylesheet_href="styles.css",
        )
    )


def build_grid_blinking_special_report(
    project_root: Path,
    summary: Dict[str, object],
    output_path: Path,
) -> None:
    comparison_lines = []
    for row in summary["comparison_rows"]:
        comparison_lines.append(
            f"| {row['name']} | {row['best_talent_mean']:.3f} | {row['champion_success_mean']:.2f} | {row['top20_share_mean']:.2%} | {row['qualified_rate_mean']:.2f}% | {row['lucky_std_mean']:.2f} |"
        )

    case_lines = []
    for case in summary["interesting_cases"]:
        case_lines.append(
            f"| {case['title']} | {case['talent']:.3f} | {case['success']:.2f} | {case['lucky_events']} | {case['unlucky_events']} | {case['comment']} |"
        )

    text = f"""# 100 人 10×10 起点 + 人物移动 + 事件闪烁耗尽版报告

结论先说：{summary['headline']}

## 规则

- 人物数量：`{summary['config']['number_of_individuals']}`
- 事件数量：`{summary['config']['number_of_events']}`
- 初始位置：`10×10` 规则网格
- 人物行为：开始后持续随机移动
- 事件行为：随机亮起、熄灭，被触发后永久消失

## 为什么这版单独做

- 原来的人物初始位置是随机撒开的。
- 这次故意把起点做成完全规则的 `10×10`，看“初始站位结构”本身会不会改变结果。
- 为了不把变量搅乱，报告里只拿一个对照：`同样是 100 人、同样是闪烁耗尽机制，但起点改回随机`。

## 对照表

| 版本 | 冠军平均 talent | 冠军平均 success | 前 20% success 占比 | 高天赋者存活率 | 幸运暴露离散度 |
|---|---:|---:|---:|---:|---:|
{chr(10).join(comparison_lines)}

## 我怎么解释这个结果

- 这版真正考的不是“天赋变了没有”，而是`规则整齐的起点，会不会改变后面的运气分配`。
- 由于人物一开始虽然排得很整齐，但一开局就开始随机移动，所以起点结构的影响主要集中在早期几步。
- 事件又是`闪烁并耗尽`，这会压低长期复利，所以即使初始站位更整齐，它也不会像原论文原版那样轻易制造超级赢家。

## 单次实验有趣案例

| 案例 | talent | 最终 success | 幸运次数 | 倒霉次数 | 说明 |
|---|---:|---:|---:|---:|---|
{chr(10).join(case_lines)}

## 成品文件

- [独立网页](web/grid_blinking_100.html)
- [动画 GIF](web/{summary['gif_path']})
- [初始布局图](web/{summary['figure_paths']['initial']})
- [结果分布图](web/{summary['figure_paths']['success_distribution']})
"""
    output_path.write_text(text)


def build_report(
    project_root: Path,
    summary: Dict[str, object],
    output_path: Path,
) -> None:
    paper_links = [
        "[论文 arXiv](https://arxiv.org/abs/1802.07068)",
        "[官方 NetLogo 模型](https://www.comses.net/codebases/199a298b-fe95-473e-ad39-0fd69b5ff61c/releases/1.0.0/)",
    ]

    case_lines = []
    for case in summary["interesting_cases"]:
        case_lines.append(
            f"| {case['title']} | {case['talent']:.3f} | {case['success']:.2f} | {case['lucky_events']} | {case['unlucky_events']} | {case['comment']} |"
        )

    funding_lines = []
    for row in summary["funding_table"]:
        funding_lines.append(
            f"| {row['name']} | {row['E_norm']:.2f} | {row['P_T']:.2f}% | {row['P_star']:.2f}% | {row['F_T']:.0f} |"
        )

    fixed_funding_lines = []
    for row in summary["fixed_funding_table"]:
        fixed_funding_lines.append(
            f"| {row['name']} | {row['E_norm']:.2f} | {row['P_T']:.2f}% | {row['P_star']:.2f}% | {row['F_T']:.0f} |"
        )

    mobility_lines = []
    for row in summary["mobility_comparison"]:
        mobility_lines.append(
            f"| {row['name']} | {row['best_talent_mean']:.3f} | {row['champion_success_mean']:.2f} | {row['top20_share_mean']:.2%} | {row['qualified_rate_mean']:.2f}% | {row['lucky_std_mean']:.2f} | {row['highest_talent_is_champion_rate']:.2f}% |"
        )

    report_lines = []
    for item in summary.get("report_pages", []):
        report_lines.append(f"- [{item['label']}](web/{item['path']})")

    original = summary["mobility_comparison"][0]
    moving = summary["mobility_comparison"][1]
    fixed_luck = summary["mobility_comparison"][2]
    all_fixed = summary["mobility_comparison"][3]
    blinking = summary["mobility_comparison"][4]

    text = f"""# Talent vs Luck 综合分析报告

结论先说：这个实验复刻后，核心结论和论文一致。`天赋重要，但光有天赋不够；运气会把中上天赋的人推到最前面，也会把高天赋但倒霉的人压下去。`

## 报告入口

{chr(10).join(report_lines)}

## 你现在能直接看到什么

- 网页版总览：`web/index.html`
- 动画 GIF：`web/generated/media/world_animation.gif`
- 图表目录：`web/generated/figures/`
- 数据目录：`web/generated/data/`

## 这次复刻到底做了什么

1. 按论文参数重建基础模型：
   `1000` 个人，`500` 个事件，幸运/不幸各半，职业生涯 `40` 年，每 `6` 个月一步，总共 `80` 步。
2. 每个人初始成功值都一样，都是 `10`。
3. 碰到幸运事件时，不是直接涨，而是要看这个人的 talent。
   talent 越高，越容易把这次好运“吃下来”。
4. 碰到不幸事件时，成功值直接减半。
5. 额外复刻了论文后半段的资助策略实验，因为官方 NetLogo 文件里这部分并没有直接实现。

## 最重要的结果

| 指标 | 本次复刻结果 |
|---|---|
| 100 次实验里最强那批人的平均 talent | {summary['best_talent_100_mean']:.3f} |
| 10000 次实验里最强那批人的平均 talent | {summary['best_talent_10000_mean']:.3f} |
| 10000 次实验里最强那批人的 talent 标准差 | {summary['best_talent_10000_std']:.3f} |
| 单次实验里最高 success | {summary['single_run_best_success']:.2f} |
| 单次实验里最高 talent | {summary['single_run_max_talent']:.3f} |
| 单次实验里 Pareto 前 20% 占总成功值比例 | {summary['top_20_share']:.2%} |

一句大白话解释：

- 最后冲到最前面的，通常不是“天赋最高的人”，而是“天赋不低，而且一路上更走运的人”。
- 这个实验特别扎心的一点是：顶尖天赋并不稀缺，稀缺的是“在关键节点反复碰到好运”的路径。

## 最有趣的案例

| 案例 | talent | 最终 success | 幸运次数 | 倒霉次数 | 说明 |
|---|---:|---:|---:|---:|---|
{chr(10).join(case_lines)}

## 资助策略实验

这部分复刻的是论文后半段最反直觉的结论：如果目标是“让真正有天赋的人更容易活下来”，那把钱平均撒给更多人，往往比只奖励眼前最成功的人更有效。

### 常规资助表

| 策略 | E_norm | P_T | P*_T | F_T |
|---|---:|---:|---:|---:|
{chr(10).join(funding_lines)}

### 固定总预算表

| 策略 | E_norm | P_T | P*_T | F_T |
|---|---:|---:|---:|---:|
{chr(10).join(fixed_funding_lines)}

一句话解释：

- `ALL EQUAL` 很稳定地排前面。
- `BEST ONLY` 这类“只奖优等生”的方案，表面上最像 meritocracy，实际反而最容易继续放大早期运气。
- `RANDOM` 居然不差，而且有时非常强。这不是因为随机本身神奇，而是因为它更有机会把资源打到“有天赋但之前没走运”的人身上。

## 机制对照实验

这次额外做了你要的五组对照：

- `原版`：人物固定，事件随机游走
- `人物移动版`：人物持续移动，速度服从正态分布，转向增量也服从正态分布；事件继续随机游走
- `人物游走、幸运不动版`：人物持续移动；幸运事件固定在原地形成稳定热点，倒霉事件继续随机游走
- `人物游走、幸运和倒霉都不动版`：人物持续移动；幸运和倒霉事件都固定在原地，世界变成一张长期不变的热点地图
- `人物移动+事件闪烁耗尽版`：人物持续移动；事件会随机亮起、熄灭、再次亮起，但一旦被触发就永久消失

### 对照结果表

| 版本 | 冠军平均 talent | 冠军平均 success | 前 20% success 占比 | 高天赋者存活率 | 幸运暴露离散度 | 最高天赋者成为冠军的比例 |
|---|---:|---:|---:|---:|---:|---:|
{chr(10).join(mobility_lines)}

一句话结论：

- 人物一旦开始移动，`纯出生位置红利` 会变弱。
- 但只要幸运事件本身固定不动，世界里还是会重新出现`稳定好运热点`，谁更常路过这些点，结果就会再次被拉开。
- 如果连倒霉事件也一起固定，世界就会变成`纯固定热点地图`：有人会长期踩好运区，有人会长期踩霉运区，差距会重新被空间结构放大。
- 只有当事件也不再长期占住某些位置，而且还会被逐步耗尽时，系统才会明显变平。

这次跑出来最值得记住的差异：

- `人物移动版` 相比 `原版`，冠军平均 talent 从 `{original['best_talent_mean']:.3f}` 变到 `{moving['best_talent_mean']:.3f}`。
- `人物游走、幸运不动版` 会告诉你：只把好运固定成热点，到底会不会把系统重新拉向“位置红利”。这次前 20% success 占比是 `{fixed_luck['top20_share_mean']:.2%}`，可以直接和 `人物移动版` 的 `{moving['top20_share_mean']:.2%}` 比。
- `人物游走、幸运不动版` 里，高天赋者存活率是 `{fixed_luck['qualified_rate_mean']:.2f}%`，也可以直接和 `人物移动版` 的 `{moving['qualified_rate_mean']:.2f}%` 比。
- `人物游走、幸运和倒霉都不动版` 就是你要看的“纯固定热点世界”。这次前 20% success 占比是 `{all_fixed['top20_share_mean']:.2%}`，可以直接和 `原版` 的 `{original['top20_share_mean']:.2%}`、`人物移动版` 的 `{moving['top20_share_mean']:.2%}` 比。
- `人物游走、幸运和倒霉都不动版` 里，高天赋者存活率是 `{all_fixed['qualified_rate_mean']:.2f}%`，冠军平均 success 是 `{all_fixed['champion_success_mean']:.2f}`。
- `人物移动+事件闪烁耗尽版` 里，前 20% success 占比从 `{original['top20_share_mean']:.2%}` 变到 `{blinking['top20_share_mean']:.2%}`。
- `人物移动+事件闪烁耗尽版` 里，高天赋者存活率从 `{original['qualified_rate_mean']:.2f}%` 变到 `{blinking['qualified_rate_mean']:.2f}%`。
- 最高天赋者真正拿到冠军的比例，在五组里分别是 `{original['highest_talent_is_champion_rate']:.2f}% / {moving['highest_talent_is_champion_rate']:.2f}% / {fixed_luck['highest_talent_is_champion_rate']:.2f}% / {all_fixed['highest_talent_is_champion_rate']:.2f}% / {blinking['highest_talent_is_champion_rate']:.2f}%`。

人话解释：

- 原版更像“你出生在一个位置，机会从你身边飘过去”。
- 人物移动后，更像“你会主动去碰世界”，所以纯位置红利没那么强。
- 如果幸运事件固定不动，那世界里会留下长期有效的好运地段。人物虽然在动，但因为大家都能扫过这些点，所以它未必会把系统重新拉回原版那么极端。
- 如果幸运和倒霉都固定不动，那世界里就不只是“好运地段”，而是完整的一张固定命运地图。谁长期穿过好运区、谁长期撞上霉运区，结果会再次被空间热点拉开。
- 再加上事件改成随机闪烁，世界里会不断冒出新的可触发点，但每个点一旦被踩中就永久熄灭。
- 这会把运气从“谁站在热点区附近”改成“谁在对的时间走到对的地方”，而且好运和坏运都会被逐步消耗掉。

## 参数变化实验

- 把 talent 分布拉宽，也就是让顶尖更顶尖，会让高天赋更容易进前排，但运气仍然不消失。
- 把平均 talent 提高，整体表现会更好，但第一名依然不一定是最有天赋的人。
- 把幸运事件比例从 `50%` 调到 `80%`，整体更容易出“神话人物”。
- 把幸运事件比例降到 `20%`，再强的人也容易被环境拖住。

## 你应该怎么理解这个实验

- 这不是说天赋没用。
- 它说的是：`天赋决定你能不能接住机会，运气决定机会会不会砸到你。`
- 所以“只看结果就判断一个人配不配资源”这件事，本身就可能带有系统性偏差。

## 文件说明

- [报告原文](REPORT.md)
- [网页入口](web/index.html)
- [动画 GIF](web/generated/media/world_animation.gif)
- [图表目录](web/generated/figures/)
- [数据总表](web/generated/data/site_data.json)

## 参考来源

- {'；'.join(paper_links)}
"""
    output_path.write_text(text)
