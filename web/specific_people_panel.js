const PERSON_COLORS = ["#a64b2a", "#1d4f6d", "#2f9e44", "#d9480f"];

function qs(id) {
  return document.querySelector(id);
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function formatCompact(value) {
  if (value >= 1000) {
    return value.toFixed(0);
  }
  if (value >= 100) {
    return value.toFixed(1);
  }
  if (value >= 10) {
    return value.toFixed(2);
  }
  return value.toFixed(3);
}

function formatPercent(value) {
  return `${value.toFixed(1)}%`;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function getFieldLabelMap(fieldMeta) {
  return new Map(fieldMeta.map((item) => [item.key, item.label]));
}

function getParameterLabelMap(parameterMeta) {
  return new Map(parameterMeta.map((item) => [item.key, item.label]));
}

function renderRadar(parameters, parameterMeta, color) {
  const size = 180;
  const center = size / 2;
  const radius = 58;
  const axes = parameterMeta.map((meta, index) => {
    const angle = -Math.PI / 2 + (index / parameterMeta.length) * Math.PI * 2;
    const x = center + Math.cos(angle) * radius;
    const y = center + Math.sin(angle) * radius;
    const lx = center + Math.cos(angle) * (radius + 22);
    const ly = center + Math.sin(angle) * (radius + 22);
    return { angle, x, y, lx, ly, label: meta.label, value: parameters[meta.key] };
  });

  const rings = [0.25, 0.5, 0.75, 1].map((ratio) =>
    `<polygon points="${axes
      .map((axis) => {
        const x = center + Math.cos(axis.angle) * radius * ratio;
        const y = center + Math.sin(axis.angle) * radius * ratio;
        return `${x},${y}`;
      })
      .join(" ")}" fill="none" stroke="rgba(28,22,15,0.12)" stroke-width="1" />`
  );

  const spokes = axes
    .map(
      (axis) =>
        `<line x1="${center}" y1="${center}" x2="${axis.x}" y2="${axis.y}" stroke="rgba(28,22,15,0.12)" stroke-width="1" />`
    )
    .join("");

  const polygon = axes
    .map((axis) => {
      const x = center + Math.cos(axis.angle) * radius * axis.value;
      const y = center + Math.sin(axis.angle) * radius * axis.value;
      return `${x},${y}`;
    })
    .join(" ");

  const labels = axes
    .map(
      (axis) => `
        <text x="${axis.lx}" y="${axis.ly}" text-anchor="middle" font-size="10" fill="#5f5347">
          ${escapeHtml(axis.label)}
        </text>
      `
    )
    .join("");

  return `
    <svg class="specific-radar" viewBox="0 0 ${size} ${size}">
      ${rings.join("")}
      ${spokes}
      <polygon points="${polygon}" fill="${color}22" stroke="${color}" stroke-width="2.5" />
      ${axes
        .map((axis) => {
          const x = center + Math.cos(axis.angle) * radius * axis.value;
          const y = center + Math.sin(axis.angle) * radius * axis.value;
          return `<circle cx="${x}" cy="${y}" r="3" fill="${color}" />`;
        })
        .join("")}
      ${labels}
    </svg>
  `;
}

function renderProfileCards(payload) {
  const container = qs("#specific-profile-cards");
  const fieldLabels = getFieldLabelMap(payload.field_meta);

  container.innerHTML = payload.profiles
    .map((profile, index) => {
      const fieldRows = Object.entries(profile.fields)
        .map(
          ([key, value]) => `
            <tr>
              <td>${escapeHtml(fieldLabels.get(key) || key)}</td>
              <td>${value}/5</td>
            </tr>
          `
        )
        .join("");

      const parameterTags = payload.parameter_meta
        .map(
          (meta) =>
            `<span>${escapeHtml(meta.label)} ${profile.parameters[meta.key].toFixed(2)}</span>`
        )
        .join("");

      return `
        <article class="specific-profile-card">
          <div class="specific-profile-head">
            <div>
              <strong>${escapeHtml(profile.label)}</strong>
              <div class="specific-profile-tag">${escapeHtml(profile.tagline)}</div>
            </div>
            <span style="width:14px;height:14px;border-radius:999px;background:${PERSON_COLORS[index]};display:inline-block;"></span>
          </div>
          <p>${escapeHtml(profile.summary)}</p>
          <div class="specific-highlight-list">
            ${profile.highlights.map((item) => `<span>${escapeHtml(item)}</span>`).join("")}
          </div>
          ${renderRadar(profile.parameters, payload.parameter_meta, PERSON_COLORS[index])}
          <div class="specific-parameter-tags">${parameterTags}</div>
          <table class="specific-field-table">
            <tbody>${fieldRows}</tbody>
          </table>
          <p>幸运事件吃下概率：${formatPercent(profile.lucky_capture_probability * 100)}</p>
        </article>
      `;
    })
    .join("");
}

function renderSummaryCards(payload) {
  const container = qs("#specific-summary-cards");
  const multiRunPeople = payload.multi_run.people;
  const sensitivityPeople = payload.sensitivity.people;
  const winnerLeader = [...multiRunPeople].sort((a, b) => b.winner_rate - a.winner_rate)[0];
  const meanLeader = [...multiRunPeople].sort(
    (a, b) => b.mean_final_success - a.mean_final_success
  )[0];
  const luckyDependent = [...sensitivityPeople].sort(
    (a, b) => b.lucky_drop_pct - a.lucky_drop_pct
  )[0];
  const topParameter = payload.parameter_influence.rows[0];

  container.innerHTML = `
    <article class="specific-summary-card">
      <strong>${escapeHtml(meanLeader.person_label)}</strong>
      <p>多轮平均终局最高：${formatCompact(meanLeader.mean_final_success)}</p>
    </article>
    <article class="specific-summary-card">
      <strong>${escapeHtml(winnerLeader.person_label)}</strong>
      <p>第 1 名出现频率最高：${formatPercent(winnerLeader.winner_rate * 100)}</p>
    </article>
    <article class="specific-summary-card">
      <strong>${escapeHtml(luckyDependent.person_label)}</strong>
      <p>最依赖好运：去掉好运后均值下降 ${formatPercent(luckyDependent.lucky_drop_pct)}</p>
    </article>
    <article class="specific-summary-card">
      <strong>${escapeHtml(topParameter.label)}</strong>
      <p>统一上调 0.1 时，中位终局增幅最高：${formatPercent(topParameter.avg_gain_pct)}</p>
    </article>
  `;
}

function buildLineChartSvg(seriesList, labels, stepCount) {
  const width = 860;
  const height = 300;
  const margin = { top: 16, right: 16, bottom: 28, left: 54 };
  const plotWidth = width - margin.left - margin.right;
  const plotHeight = height - margin.top - margin.bottom;
  const transformed = seriesList.map((series) => series.map((value) => Math.log2(value + 1)));
  const maxY = Math.max(...transformed.flat(), 1);

  const yTicks = [0, 0.25, 0.5, 0.75, 1].map((ratio) => ratio * maxY);
  const grid = yTicks
    .map((tick) => {
      const y = margin.top + plotHeight - (tick / maxY) * plotHeight;
      return `
        <line x1="${margin.left}" y1="${y}" x2="${width - margin.right}" y2="${y}" stroke="rgba(28,22,15,0.12)" />
        <text x="${margin.left - 10}" y="${y + 4}" font-size="11" text-anchor="end" fill="#5f5347">
          ${Math.round(2 ** tick - 1)}
        </text>
      `;
    })
    .join("");

  const xTicks = [0, Math.floor(stepCount / 4), Math.floor(stepCount / 2), Math.floor((stepCount * 3) / 4), stepCount];
  const xAxis = xTicks
    .map((step) => {
      const x = margin.left + (step / stepCount) * plotWidth;
      return `
        <line x1="${x}" y1="${margin.top + plotHeight}" x2="${x}" y2="${margin.top + plotHeight + 4}" stroke="#5f5347" />
        <text x="${x}" y="${height - 6}" font-size="11" text-anchor="middle" fill="#5f5347">step ${step}</text>
      `;
    })
    .join("");

  const paths = transformed
    .map((series, index) => {
      const d = series
        .map((value, pointIndex) => {
          const x = margin.left + (pointIndex / stepCount) * plotWidth;
          const y = margin.top + plotHeight - (value / maxY) * plotHeight;
          return `${pointIndex === 0 ? "M" : "L"} ${x} ${y}`;
        })
        .join(" ");
      return `<path d="${d}" fill="none" stroke="${PERSON_COLORS[index]}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" />`;
    })
    .join("");

  const legend = labels
    .map(
      (label, index) => `
        <span class="specific-legend-item">
          <span class="specific-legend-swatch" style="background:${PERSON_COLORS[index]}"></span>
          ${escapeHtml(label)}
        </span>
      `
    )
    .join("");

  return `
    <svg class="specific-chart" viewBox="0 0 ${width} ${height}">
      ${grid}
      <line x1="${margin.left}" y1="${margin.top + plotHeight}" x2="${width - margin.right}" y2="${
    margin.top + plotHeight
  }" stroke="#5f5347" />
      ${xAxis}
      ${paths}
    </svg>
    <div class="specific-legend">${legend}</div>
  `;
}

function renderTrajectory(payload) {
  const note = qs("#specific-run-note");
  const container = qs("#specific-trajectory-chart");
  note.textContent = `代表 seed ${payload.single_run.seed}，这里用 log 刻度画 success。`;
  const seriesList = payload.profiles.map((_, index) =>
    payload.single_run.success_history.map((stepValues) => stepValues[index])
  );
  container.innerHTML = buildLineChartSvg(
    seriesList,
    payload.profiles.map((profile) => profile.label),
    payload.config.simulation_steps
  );
}

function renderOutcomeBars(payload) {
  const container = qs("#specific-outcome-chart");
  const maxMean = Math.max(...payload.multi_run.people.map((item) => item.mean_final_success), 1);
  container.innerHTML = `
    <div class="specific-bar-list">
      ${payload.multi_run.people
        .map((item, index) => {
          const width = (item.mean_final_success / maxMean) * 100;
          return `
            <div class="specific-bar-row">
              <span>${escapeHtml(item.person_label)}</span>
              <div class="specific-bar-track">
                <div class="specific-bar-fill" style="width:${width}%;background:${PERSON_COLORS[index]}"></div>
              </div>
              <span>${formatCompact(item.mean_final_success)}</span>
            </div>
          `;
        })
        .join("")}
    </div>
  `;
}

function renderRankTable(payload) {
  const container = qs("#specific-rank-table");
  container.innerHTML = `
    <table class="specific-rank-table">
      <thead>
        <tr>
          <th>人物</th>
          <th>第1</th>
          <th>第2</th>
          <th>第3</th>
          <th>第4</th>
          <th>冠军率</th>
        </tr>
      </thead>
      <tbody>
        ${payload.multi_run.people
          .map(
            (item) => `
              <tr>
                <td>${escapeHtml(item.person_label)}</td>
                ${item.rank_rates
                  .map((value) => `<td>${formatPercent(value * 100)}</td>`)
                  .join("")}
                <td>${formatPercent(item.winner_rate * 100)}</td>
              </tr>
            `
          )
          .join("")}
      </tbody>
    </table>
  `;
}

function renderBoxPlot(payload) {
  const container = qs("#specific-boxplot-chart");
  const width = 860;
  const height = 260;
  const margin = { top: 18, right: 16, bottom: 24, left: 80 };
  const plotWidth = width - margin.left - margin.right;
  const plotHeight = height - margin.top - margin.bottom;
  const allValues = payload.multi_run.people.flatMap((item) => Object.values(item.box_stats));
  const maxValue = Math.max(...allValues, 1);
  const maxLog = Math.log2(maxValue + 1);

  const yStep = plotHeight / payload.multi_run.people.length;
  const x = (value) => margin.left + (Math.log2(value + 1) / maxLog) * plotWidth;

  const ticks = [0, 0.25, 0.5, 0.75, 1].map((ratio) => {
    const tickLog = ratio * maxLog;
    const tickValue = Math.round(2 ** tickLog - 1);
    const tickX = margin.left + ratio * plotWidth;
    return `
      <line x1="${tickX}" y1="${margin.top}" x2="${tickX}" y2="${margin.top + plotHeight}" stroke="rgba(28,22,15,0.08)" />
      <text x="${tickX}" y="${height - 6}" text-anchor="middle" font-size="11" fill="#5f5347">${tickValue}</text>
    `;
  });

  const rows = payload.multi_run.people
    .map((item, index) => {
      const centerY = margin.top + yStep * index + yStep / 2;
      const p10 = x(item.box_stats.p10);
      const p25 = x(item.box_stats.p25);
      const p50 = x(item.box_stats.p50);
      const p75 = x(item.box_stats.p75);
      const p90 = x(item.box_stats.p90);
      return `
        <text x="${margin.left - 10}" y="${centerY + 4}" text-anchor="end" font-size="12" fill="#1c160f">${escapeHtml(
          item.person_label
        )}</text>
        <line x1="${p10}" y1="${centerY}" x2="${p90}" y2="${centerY}" stroke="${PERSON_COLORS[index]}" stroke-width="2.5" />
        <rect x="${p25}" y="${centerY - 12}" width="${Math.max(3, p75 - p25)}" height="24" rx="10" fill="${
        PERSON_COLORS[index]
      }22" stroke="${PERSON_COLORS[index]}" />
        <line x1="${p50}" y1="${centerY - 14}" x2="${p50}" y2="${centerY + 14}" stroke="${PERSON_COLORS[index]}" stroke-width="3" />
      `;
    })
    .join("");

  container.innerHTML = `
    <svg class="specific-chart" viewBox="0 0 ${width} ${height}">
      ${ticks.join("")}
      ${rows}
    </svg>
  `;
}

function renderSensitivityTable(payload) {
  const container = qs("#specific-sensitivity-table");
  container.innerHTML = `
    <table class="specific-rank-table">
      <thead>
        <tr>
          <th>人物</th>
          <th>去掉好运后均值下降</th>
          <th>去掉坏运后均值上升</th>
        </tr>
      </thead>
      <tbody>
        ${payload.sensitivity.people
          .map(
            (item) => `
              <tr>
                <td>${escapeHtml(item.person_label)}</td>
                <td>${formatPercent(item.lucky_drop_pct)}</td>
                <td>${formatPercent(item.bad_luck_relief_pct)}</td>
              </tr>
            `
          )
          .join("")}
      </tbody>
    </table>
  `;
}

function renderParameterImpact(payload) {
  const container = qs("#specific-parameter-impact");
  const maxGain = Math.max(...payload.parameter_influence.rows.map((item) => item.avg_gain_pct), 1);
  container.innerHTML = `
    <div class="specific-impact-list">
      ${payload.parameter_influence.rows
        .map((item, index) => `
          <div class="specific-bar-row">
            <span>${escapeHtml(item.label)}</span>
            <div class="specific-bar-track">
              <div class="specific-bar-fill" style="width:${(item.avg_gain_pct / maxGain) * 100}%;background:${
                PERSON_COLORS[index % PERSON_COLORS.length]
              }"></div>
            </div>
            <span>${formatPercent(item.avg_gain_pct)}</span>
          </div>
        `)
        .join("")}
    </div>
  `;
}

function renderEventTimeline(payload) {
  const container = qs("#specific-event-timeline");
  const events = payload.single_run.event_steps;
  container.innerHTML = `<div class="specific-event-timeline">
    ${events
      .map(
        (step) => `
          <article class="specific-event-item">
            <strong>step ${step.step}</strong>
            <div class="specific-event-badges">
              ${step.hits
                .map((hit) => {
                  const lucky = hit.type === "lucky";
                  const suffix = lucky
                    ? hit.captured
                      ? `吃下好运，${formatCompact(hit.success_before)} → ${formatCompact(hit.success_after)}`
                      : `撞到好运但没吃下，仍是 ${formatCompact(hit.success_after)}`
                    : `吃到坏运，${formatCompact(hit.success_before)} → ${formatCompact(hit.success_after)}`;
                  return `
                    <span class="specific-event-badge ${lucky ? "is-lucky" : "is-unlucky"}">
                      ${escapeHtml(hit.person_label)} · ${escapeHtml(suffix)}
                    </span>
                  `;
                })
                .join("")}
            </div>
          </article>
        `
      )
      .join("")}
  </div>`;
}

export function initSpecificPeoplePanel(payload) {
  if (!payload || !qs("#specific-profile-cards")) {
    return;
  }
  renderSummaryCards(payload);
  renderProfileCards(payload);
  renderTrajectory(payload);
  renderOutcomeBars(payload);
  renderRankTable(payload);
  renderBoxPlot(payload);
  renderSensitivityTable(payload);
  renderParameterImpact(payload);
  renderEventTimeline(payload);
}
