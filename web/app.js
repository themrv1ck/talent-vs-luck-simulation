import { initSpecificPeoplePanel } from "./specific_people_panel.js";

const siteData = window.__TVL_SITE_DATA__;
const animationData = window.__TVL_ANIMATION_DATA__;

if (!siteData || !animationData) {
  throw new Error("页面缺少构建数据。请先运行 python -m talent_vs_luck.build。");
}

const heroMetrics = document.querySelector("#hero-metrics");
const callouts = document.querySelector("#callouts");
const reportTabs = document.querySelector("#report-tabs");
const reportViewer = document.querySelector("#report-viewer");
const cases = document.querySelector("#cases");
const figureGrid = document.querySelector("#figure-grid");
const fundingBody = document.querySelector("#funding-table tbody");
const mobilityBody = document.querySelector("#mobility-table tbody");
const gifPreview = document.querySelector("#gif-preview");

const staticCanvas = document.querySelector("#world-canvas");
const staticContext = staticCanvas.getContext("2d");
const staticPlayToggle = document.querySelector("#play-toggle");
const staticTimeline = document.querySelector("#timeline");
const staticStepLabel = document.querySelector("#step-label");

const simulatorCanvas = document.querySelector("#sim-canvas");
const simulatorContext = simulatorCanvas.getContext("2d");
const simulatorMode = document.querySelector("#sim-mode");
const simulatorModeNote = document.querySelector("#sim-mode-note");
const simulatorControlsGrid = document.querySelector("#sim-controls-grid");
const simulatorStats = document.querySelector("#sim-stats");
const simulatorReset = document.querySelector("#sim-reset");
const simulatorPlayToggle = document.querySelector("#sim-play-toggle");
const simulatorStep = document.querySelector("#sim-step");
const simulatorRandomSeed = document.querySelector("#sim-random-seed");
const simulatorStepLabel = document.querySelector("#sim-step-label");
const simulatorSeedLabel = document.querySelector("#sim-seed-label");

const worldSize = animationData.world_size;
const worldMargin = 28;
const worldScale = (staticCanvas.width - worldMargin * 2) / worldSize;

const heroMetricRows = [
  ["10000 次实验冠军平均 talent", siteData.best_talent_10000_mean.toFixed(3)],
  ["10000 次实验冠军 talent 标准差", siteData.best_talent_10000_std.toFixed(3)],
  ["单次实验最高 success", siteData.single_run_best_success.toFixed(2)],
  ["前 20% 拿走的总成功值占比", `${(siteData.top_20_share * 100).toFixed(1)}%`],
];

const calloutItems = [
  {
    title: "第一名通常不是最强天赋",
    body: "冠军更像是“中上天赋 + 多次踩中好运”的组合，不是天赋单挑全场。",
  },
  {
    title: "只看结果会高估个人能力",
    body: "如果系统里运气影响很大，那把成功直接当成实力，会天然偏向幸运儿。",
  },
  {
    title: "平均撒钱很能救天赋股",
    body: "资源分得更广，反而更容易把那些有能力但早期倒霉的人托起来。",
  },
  {
    title: "机制一变，结论会偏",
    body: "一旦让人物自己移动，或者把幸运和霉运固定成热点，或者让事件闪烁后被消耗，运气分配方式就会变，结果也会跟着变。",
  },
];

const figureCaptions = {
  fig01: "世界初始状态：1000 个人 + 500 个事件。",
  fig02: "talent 的初始分布是正态分布。",
  fig03: "最后的 success 却会变得非常不均匀。",
  fig04: "最成功的人，不等于 talent 最高的人。",
  fig05: "幸运次数和 success 有明显正相关。",
  fig06: "单次实验里最顺的人和最惨的人，人生轨迹完全不同。",
  fig07: "100 次实验里，冠军大多来自中上 talent，而不是最顶 talent。",
  fig08: "把样本加到 10000 次后，结论更稳定。",
  fig09: "100 次实验总冠军的成功曲线，看起来像一路踩中加速包。",
  fig10: "论文表 10 和本次复刻结果对照。",
  fig11: "资助策略效率排行。",
  fig12: "固定总预算时的论文结果和复刻结果对照。",
  fig13: "教育 / 训练参数变化。",
  fig14: "环境幸运度变化。",
  fig15: "五种机制下的核心指标对照。",
};

const simulatorModeNotes = {
  original: "原版：人物固定不动，幸运和倒霉事件在世界里随机游走。",
  moving: "人物移动版：人物持续移动，速度是正态波动，方向也是沿着原方向做正态转向。",
  moving_lucky_static:
    "人物游走、幸运不动版：人物持续移动，幸运事件固定成长期热点，倒霉事件继续游走。",
  moving_all_static:
    "人物游走、幸运和倒霉都不动版：人物持续移动，幸运和倒霉事件都固定成热点，世界像一张长期不变的命运地图。",
  blinking_consumed:
    "人物移动+事件闪烁耗尽版：事件会随机亮起、熄灭、再亮起；一旦有人触发，这个事件就永久消失。",
};

const simulatorControlDefinitions = [
  {
    key: "numberOfIndividuals",
    label: "人物数量",
    min: 200,
    max: 1400,
    step: 50,
    formatter: (value) => `${Math.round(value)}`,
  },
  {
    key: "numberOfEvents",
    label: "事件数量",
    min: 100,
    max: 1200,
    step: 50,
    formatter: (value) => `${Math.round(value)}`,
  },
  {
    key: "luckyShare",
    label: "幸运事件占比",
    min: 10,
    max: 90,
    step: 5,
    formatter: (value) => `${Math.round(value)}%`,
  },
  {
    key: "meanTalent",
    label: "平均 talent",
    min: 0.4,
    max: 0.8,
    step: 0.01,
    formatter: (value) => Number(value).toFixed(2),
  },
  {
    key: "stdevTalent",
    label: "talent 标准差",
    min: 0.05,
    max: 0.25,
    step: 0.01,
    formatter: (value) => Number(value).toFixed(2),
  },
  {
    key: "initialSuccess",
    label: "初始 success",
    min: 5,
    max: 20,
    step: 1,
    formatter: (value) => `${Math.round(value)}`,
  },
  {
    key: "simulationSteps",
    label: "总步数",
    min: 20,
    max: 120,
    step: 10,
    formatter: (value) => `${Math.round(value)}`,
  },
  {
    key: "eventSpeed",
    label: "事件速度",
    min: 0.5,
    max: 4.0,
    step: 0.5,
    formatter: (value) => Number(value).toFixed(1),
  },
  {
    key: "agentSpeed",
    label: "人物速度",
    min: 0.5,
    max: 4.0,
    step: 0.5,
    formatter: (value) => Number(value).toFixed(1),
  },
  {
    key: "agentSpeedSigma",
    label: "人物速度波动",
    min: 0.0,
    max: 2.0,
    step: 0.1,
    formatter: (value) => Number(value).toFixed(1),
  },
  {
    key: "agentDirectionSigma",
    label: "人物转向波动",
    min: 0,
    max: 90,
    step: 5,
    formatter: (value) => `${Math.round(value)}°`,
  },
  {
    key: "eventAppearProbability",
    label: "事件出现概率",
    min: 1,
    max: 40,
    step: 1,
    formatter: (value) => `${Math.round(value)}%`,
  },
  {
    key: "eventDisappearProbability",
    label: "事件消失概率",
    min: 1,
    max: 50,
    step: 1,
    formatter: (value) => `${Math.round(value)}%`,
  },
  {
    key: "interactionRadius",
    label: "碰撞半径",
    min: 0.8,
    max: 2.0,
    step: 0.1,
    formatter: (value) => Number(value).toFixed(1),
  },
];

const simulatorDefaultConfig = {
  mode: "original",
  numberOfIndividuals: siteData.config.number_of_individuals,
  numberOfEvents: siteData.config.number_of_events,
  luckyShare: Math.round((siteData.config.lucky_event_share ?? 0.5) * 100),
  meanTalent: siteData.config.mean_talent,
  stdevTalent: siteData.config.stdev_talent,
  initialSuccess: siteData.config.initial_success,
  simulationSteps: siteData.config.simulation_steps,
  eventSpeed: siteData.config.movement_distance,
  agentSpeed: siteData.config.individual_movement_distance ?? 2,
  agentSpeedSigma: siteData.config.individual_speed_stdev ?? 0.5,
  agentDirectionSigma: Math.round(
    ((siteData.config.individual_direction_stdev ?? Math.PI / 8) * 180) / Math.PI
  ),
  eventAppearProbability: Math.round(
    (siteData.config.event_appearance_probability ?? 0.08) * 100
  ),
  eventDisappearProbability: Math.round(
    (siteData.config.event_disappearance_probability ?? 0.18) * 100
  ),
  interactionRadius: siteData.config.interaction_radius,
};

const simulatorControlRefs = new Map();
let simulatorSeed = 20260422;
let simulatorInstance = null;
let simulatorPlaying = true;
let simulatorTimerId = null;
let simulatorResetDebounce = null;

class SeededRandom {
  constructor(seed) {
    this.seed = (seed >>> 0) || 1;
  }

  float() {
    let t = (this.seed += 0x6d2b79f5);
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  }

  int(max) {
    return Math.floor(this.float() * max);
  }

  normal() {
    const u1 = Math.max(this.float(), 1e-12);
    const u2 = this.float();
    return Math.sqrt(-2 * Math.log(u1)) * Math.cos(2 * Math.PI * u2);
  }
}

function clamp(value, min, max) {
  return Math.min(max, Math.max(min, value));
}

function normalizeSimulatorConfig(config) {
  return {
    mode: config.mode,
    numberOfIndividuals: Math.max(10, Math.round(config.numberOfIndividuals)),
    numberOfEvents: Math.max(10, Math.round(config.numberOfEvents)),
    luckyShare: clamp(config.luckyShare / 100, 0, 1),
    meanTalent: config.meanTalent,
    stdevTalent: config.stdevTalent,
    initialSuccess: config.initialSuccess,
    simulationSteps: Math.max(1, Math.round(config.simulationSteps)),
    eventSpeed: config.eventSpeed,
    agentSpeed: config.agentSpeed,
    agentSpeedSigma: Math.max(0, config.agentSpeedSigma),
    agentDirectionSigma: clamp((config.agentDirectionSigma * Math.PI) / 180, 0, Math.PI),
    eventAppearProbability: clamp(config.eventAppearProbability / 100, 0, 1),
    eventDisappearProbability: clamp(config.eventDisappearProbability / 100, 0, 1),
    interactionRadius: config.interactionRadius,
  };
}

class BrowserTalentLuckSimulation {
  constructor(config, seed) {
    this.config = normalizeSimulatorConfig(config);
    this.worldSize = worldSize;
    this.random = new SeededRandom(seed);
    this.step = 0;
    this.summary = {};
    this.lastInteractionCount = 0;
    this.initialize();
  }

  initialize() {
    const positions =
      this.config.mode === "original"
        ? this.sampleUniqueCells(this.config.numberOfIndividuals)
        : this.sampleContinuousPositions(this.config.numberOfIndividuals);
    this.individualX = positions.x;
    this.individualY = positions.y;
    this.individualHeading = new Float32Array(this.config.numberOfIndividuals);
    this.talents = new Float32Array(this.config.numberOfIndividuals);
    this.successes = new Float64Array(this.config.numberOfIndividuals);
    this.luckyCounts = new Uint16Array(this.config.numberOfIndividuals);
    this.unluckyCounts = new Uint16Array(this.config.numberOfIndividuals);

    for (let index = 0; index < this.config.numberOfIndividuals; index += 1) {
      this.individualHeading[index] = this.random.float() * Math.PI * 2;
      this.talents[index] = this.sampleTruncatedNormal(
        this.config.meanTalent,
        this.config.stdevTalent
      );
      this.successes[index] = this.config.initialSuccess;
    }

    this.highestTalentIndex = this.argMax(this.talents);
    if (this.config.mode === "blinking_consumed") {
      this.spawnBlinkingEventPool();
    } else {
      this.spawnMovingEvents();
    }
    this.updateSummary();
  }

  sampleUniqueCells(count) {
    const totalCells = this.worldSize * this.worldSize;
    const chosen = new Set();
    while (chosen.size < count) {
      chosen.add(this.random.int(totalCells));
    }

    const x = new Float32Array(count);
    const y = new Float32Array(count);
    let cursor = 0;
    for (const cell of chosen) {
      x[cursor] = cell % this.worldSize;
      y[cursor] = Math.floor(cell / this.worldSize);
      cursor += 1;
    }
    return { x, y };
  }

  sampleContinuousPositions(count) {
    const x = new Float32Array(count);
    const y = new Float32Array(count);
    for (let cursor = 0; cursor < count; cursor += 1) {
      x[cursor] = this.random.float() * this.worldSize;
      y[cursor] = this.random.float() * this.worldSize;
    }
    return { x, y };
  }

  sampleTruncatedNormal(mean, stdev) {
    let value = mean + this.random.normal() * stdev;
    while (value < 0 || value > 1) {
      value = mean + this.random.normal() * stdev;
    }
    return value;
  }

  sampleNonNegativeNormal(mean, stdev) {
    return Math.max(0, mean + this.random.normal() * stdev);
  }

  spawnMovingEvents() {
    this.eventX = new Float32Array(this.config.numberOfEvents);
    this.eventY = new Float32Array(this.config.numberOfEvents);
    this.eventLucky = new Array(this.config.numberOfEvents);
    this.eventActive = new Uint8Array(this.config.numberOfEvents);
    this.eventAlive = new Uint8Array(this.config.numberOfEvents);

    for (let index = 0; index < this.config.numberOfEvents; index += 1) {
      this.eventX[index] = this.random.float() * this.worldSize;
      this.eventY[index] = this.random.float() * this.worldSize;
      this.eventLucky[index] = this.random.float() < this.config.luckyShare;
      this.eventActive[index] = 1;
      this.eventAlive[index] = 1;
    }
  }

  spawnBlinkingEventPool() {
    this.eventX = new Float32Array(this.config.numberOfEvents);
    this.eventY = new Float32Array(this.config.numberOfEvents);
    this.eventLucky = new Array(this.config.numberOfEvents);
    this.eventActive = new Uint8Array(this.config.numberOfEvents);
    this.eventAlive = new Uint8Array(this.config.numberOfEvents);
    const initialActiveProbability = clamp(
      this.config.eventAppearProbability * 3,
      0,
      0.9
    );

    for (let index = 0; index < this.config.numberOfEvents; index += 1) {
      this.eventX[index] = this.random.float() * this.worldSize;
      this.eventY[index] = this.random.float() * this.worldSize;
      this.eventLucky[index] = this.random.float() < this.config.luckyShare;
      this.eventActive[index] = this.random.float() < initialActiveProbability ? 1 : 0;
      this.eventAlive[index] = 1;
    }
  }

  wrap(value) {
    const wrapped = value % this.worldSize;
    return wrapped < 0 ? wrapped + this.worldSize : wrapped;
  }

  torusDelta(a, b) {
    const delta = Math.abs(a - b);
    return Math.min(delta, this.worldSize - delta);
  }

  moveIndividuals() {
    for (let index = 0; index < this.config.numberOfIndividuals; index += 1) {
      const nextHeading =
        this.individualHeading[index] +
        this.random.normal() * this.config.agentDirectionSigma;
      const speed = this.sampleNonNegativeNormal(
        this.config.agentSpeed,
        this.config.agentSpeedSigma
      );
      this.individualHeading[index] = nextHeading;
      this.individualX[index] = this.wrap(
        this.individualX[index] + Math.cos(nextHeading) * speed
      );
      this.individualY[index] = this.wrap(
        this.individualY[index] + Math.sin(nextHeading) * speed
      );
    }
  }

  moveParticles(xArray, yArray, speed) {
    for (let index = 0; index < xArray.length; index += 1) {
      const angle = this.random.float() * Math.PI * 2;
      xArray[index] = this.wrap(xArray[index] + Math.cos(angle) * speed);
      yArray[index] = this.wrap(yArray[index] + Math.sin(angle) * speed);
    }
  }

  moveEventsByType({ moveLucky, moveUnlucky }) {
    for (let index = 0; index < this.config.numberOfEvents; index += 1) {
      const shouldMove = this.eventLucky[index] ? moveLucky : moveUnlucky;
      if (!shouldMove) {
        continue;
      }
      const angle = this.random.float() * Math.PI * 2;
      this.eventX[index] = this.wrap(
        this.eventX[index] + Math.cos(angle) * this.config.eventSpeed
      );
      this.eventY[index] = this.wrap(
        this.eventY[index] + Math.sin(angle) * this.config.eventSpeed
      );
    }
  }

  buildGrid() {
    this.gridCellSize = Math.max(this.config.interactionRadius * 2, 1);
    this.gridWidth = Math.ceil(this.worldSize / this.gridCellSize);
    this.grid = new Map();

    for (let index = 0; index < this.config.numberOfIndividuals; index += 1) {
      const cellX = Math.floor(this.individualX[index] / this.gridCellSize);
      const cellY = Math.floor(this.individualY[index] / this.gridCellSize);
      const key = cellY * this.gridWidth + cellX;
      const bucket = this.grid.get(key);
      if (bucket) {
        bucket.push(index);
      } else {
        this.grid.set(key, [index]);
      }
    }
  }

  updateBlinkingEvents() {
    const activeIndices = [];
    const inactiveIndices = [];

    for (let index = 0; index < this.config.numberOfEvents; index += 1) {
      if (!this.eventAlive[index]) {
        continue;
      }
      if (this.eventActive[index]) {
        activeIndices.push(index);
      } else {
        inactiveIndices.push(index);
      }
    }

    for (const index of activeIndices) {
      if (this.random.float() < this.config.eventDisappearProbability) {
        this.eventActive[index] = 0;
      }
    }

    for (const index of inactiveIndices) {
      if (this.random.float() < this.config.eventAppearProbability) {
        this.eventActive[index] = 1;
        this.eventX[index] = this.random.float() * this.worldSize;
        this.eventY[index] = this.random.float() * this.worldSize;
      }
    }
  }

  resolveMovingContacts() {
    this.buildGrid();
    const pickedEvent = new Int32Array(this.config.numberOfIndividuals);
    pickedEvent.fill(-1);
    const contactCount = new Uint16Array(this.config.numberOfIndividuals);
    const radiusSquared = this.config.interactionRadius * this.config.interactionRadius;

    for (let eventIndex = 0; eventIndex < this.config.numberOfEvents; eventIndex += 1) {
      const baseCellX = Math.floor(this.eventX[eventIndex] / this.gridCellSize);
      const baseCellY = Math.floor(this.eventY[eventIndex] / this.gridCellSize);

      for (let offsetX = -1; offsetX <= 1; offsetX += 1) {
        for (let offsetY = -1; offsetY <= 1; offsetY += 1) {
          const cellX = modulo(baseCellX + offsetX, this.gridWidth);
          const cellY = modulo(baseCellY + offsetY, this.gridWidth);
          const candidates = this.grid.get(cellY * this.gridWidth + cellX);
          if (!candidates) {
            continue;
          }

          for (const individualIndex of candidates) {
            const dx = this.torusDelta(this.eventX[eventIndex], this.individualX[individualIndex]);
            const dy = this.torusDelta(this.eventY[eventIndex], this.individualY[individualIndex]);
            if (dx * dx + dy * dy > radiusSquared) {
              continue;
            }

            contactCount[individualIndex] += 1;
            if (
              contactCount[individualIndex] === 1 ||
              this.random.float() < 1 / contactCount[individualIndex]
            ) {
              pickedEvent[individualIndex] = eventIndex;
            }
          }
        }
      }
    }

    const resolvedPairs = [];
    for (let index = 0; index < this.config.numberOfIndividuals; index += 1) {
      if (pickedEvent[index] !== -1) {
        resolvedPairs.push([index, pickedEvent[index]]);
      }
    }
    return resolvedPairs;
  }

  resolveBlinkingContacts() {
    this.buildGrid();
    const radiusSquared = this.config.interactionRadius * this.config.interactionRadius;
    const candidatePairs = [];

    for (let eventIndex = 0; eventIndex < this.config.numberOfEvents; eventIndex += 1) {
      if (!this.eventAlive[eventIndex] || !this.eventActive[eventIndex]) {
        continue;
      }

      const baseCellX = Math.floor(this.eventX[eventIndex] / this.gridCellSize);
      const baseCellY = Math.floor(this.eventY[eventIndex] / this.gridCellSize);

      for (let offsetX = -1; offsetX <= 1; offsetX += 1) {
        for (let offsetY = -1; offsetY <= 1; offsetY += 1) {
          const cellX = modulo(baseCellX + offsetX, this.gridWidth);
          const cellY = modulo(baseCellY + offsetY, this.gridWidth);
          const candidates = this.grid.get(cellY * this.gridWidth + cellX);
          if (!candidates) {
            continue;
          }

          for (const individualIndex of candidates) {
            const dx = this.torusDelta(this.eventX[eventIndex], this.individualX[individualIndex]);
            const dy = this.torusDelta(this.eventY[eventIndex], this.individualY[individualIndex]);
            const distanceSquared = dx * dx + dy * dy;
            if (distanceSquared > radiusSquared) {
              continue;
            }
            candidatePairs.push([
              distanceSquared,
              this.random.float(),
              individualIndex,
              eventIndex,
            ]);
          }
        }
      }
    }

    candidatePairs.sort((left, right) => left[0] - right[0] || left[1] - right[1]);

    const claimedEvents = new Uint8Array(this.config.numberOfEvents);
    const resolvedPairs = [];

    for (const [, , individualIndex, eventIndex] of candidatePairs) {
      if (claimedEvents[eventIndex]) {
        continue;
      }
      claimedEvents[eventIndex] = 1;
      resolvedPairs.push([individualIndex, eventIndex]);
    }

    return resolvedPairs;
  }

  applyEvent(individualIndex, eventIndex) {
    if (this.eventLucky[eventIndex]) {
      this.luckyCounts[individualIndex] += 1;
      if (this.random.float() < this.talents[individualIndex]) {
        this.successes[individualIndex] *= 2;
      }
      return;
    }

    this.unluckyCounts[individualIndex] += 1;
    this.successes[individualIndex] /= 2;
  }

  advance() {
    if (this.step >= this.config.simulationSteps) {
      return false;
    }

    if (this.config.mode !== "original") {
      this.moveIndividuals();
    }

    let resolvedPairs = [];
    if (this.config.mode === "blinking_consumed") {
      this.updateBlinkingEvents();
      resolvedPairs = this.resolveBlinkingContacts();
    } else {
      this.moveEventsByType({
        moveLucky:
          this.config.mode !== "moving_lucky_static" &&
          this.config.mode !== "moving_all_static",
        moveUnlucky: this.config.mode !== "moving_all_static",
      });
      resolvedPairs = this.resolveMovingContacts();
    }

    for (const [individualIndex, eventIndex] of resolvedPairs) {
      this.applyEvent(individualIndex, eventIndex);
      if (this.config.mode === "blinking_consumed") {
        this.eventActive[eventIndex] = 0;
        this.eventAlive[eventIndex] = 0;
      }
    }

    this.step += 1;
    this.lastInteractionCount = resolvedPairs.length;
    this.updateSummary();
    return this.step < this.config.simulationSteps;
  }

  updateSummary() {
    const championIndex = this.argMax(this.successes);
    const highestTalentSuccess = this.successes[this.highestTalentIndex];
    const totalSuccess = sumArray(this.successes);
    const topCount = Math.max(1, Math.floor(this.config.numberOfIndividuals * 0.2));
    const sortedSuccesses = Array.from(this.successes).sort((left, right) => right - left);
    const topSuccess = sortedSuccesses.slice(0, topCount).reduce((sum, value) => sum + value, 0);
    const talentThreshold = this.config.meanTalent + this.config.stdevTalent;
    let remainingEventCount = 0;
    let activeEventCount = 0;

    let talentedCount = 0;
    let talentedSurvivors = 0;
    for (let index = 0; index < this.config.numberOfIndividuals; index += 1) {
      if (this.talents[index] <= talentThreshold) {
        continue;
      }
      talentedCount += 1;
      if (this.successes[index] > this.config.initialSuccess) {
        talentedSurvivors += 1;
      }
    }

    for (let index = 0; index < this.config.numberOfEvents; index += 1) {
      if (this.eventAlive[index]) {
        remainingEventCount += 1;
      }
      if (this.eventAlive[index] && this.eventActive[index]) {
        activeEventCount += 1;
      }
    }

    this.summary = {
      modeLabel: simulatorMode.options[simulatorMode.selectedIndex].textContent,
      step: this.step,
      totalSteps: this.config.simulationSteps,
      championIndex,
      championSuccess: this.successes[championIndex],
      championTalent: this.talents[championIndex],
      highestTalentIndex: this.highestTalentIndex,
      highestTalent: this.talents[this.highestTalentIndex],
      highestTalentSuccess,
      top20Share: totalSuccess === 0 ? 0 : topSuccess / totalSuccess,
      highTalentSurvivalRate:
        talentedCount === 0 ? 0 : (talentedSurvivors / talentedCount) * 100,
      luckyStd: standardDeviation(this.luckyCounts),
      unluckyStd: standardDeviation(this.unluckyCounts),
      successMean: totalSuccess / this.config.numberOfIndividuals,
      remainingEventCount,
      activeEventCount,
      interactionsThisStep: this.lastInteractionCount,
    };
  }

  argMax(values) {
    let bestIndex = 0;
    let bestValue = -Infinity;
    for (let index = 0; index < values.length; index += 1) {
      if (values[index] > bestValue) {
        bestValue = values[index];
        bestIndex = index;
      }
    }
    return bestIndex;
  }
}

function modulo(value, length) {
  return ((value % length) + length) % length;
}

function sumArray(values) {
  let sum = 0;
  for (let index = 0; index < values.length; index += 1) {
    sum += values[index];
  }
  return sum;
}

function standardDeviation(values) {
  if (!values.length) {
    return 0;
  }
  const mean = sumArray(values) / values.length;
  let total = 0;
  for (let index = 0; index < values.length; index += 1) {
    const delta = values[index] - mean;
    total += delta * delta;
  }
  return Math.sqrt(total / values.length);
}

function formatCompactNumber(value) {
  if (value >= 10000) {
    return `${(value / 1000).toFixed(1)}k`;
  }
  if (value >= 1000) {
    return `${value.toFixed(0)}`;
  }
  if (value >= 10) {
    return value.toFixed(1);
  }
  return value.toFixed(2);
}

function renderHeroMetrics() {
  heroMetrics.innerHTML = heroMetricRows
    .map(
      ([label, value]) => `
        <div class="metric">
          <span>${label}</span>
          <strong>${value}</strong>
        </div>
      `
    )
    .join("");
}

function renderCallouts() {
  callouts.innerHTML = calloutItems
    .map(
      (item) => `
        <article class="callout">
          <strong>${item.title}</strong>
          <p>${item.body}</p>
        </article>
      `
    )
    .join("");
}

function setActiveReport(index) {
  const sections = siteData.report_sections || [];
  const activeIndex = Math.max(0, Math.min(index, sections.length - 1));
  const activeSection = sections[activeIndex];
  reportTabs.querySelectorAll(".report-tab").forEach((button, buttonIndex) => {
    button.classList.toggle("is-active", buttonIndex === activeIndex);
  });
  if (!activeSection) {
    reportViewer.innerHTML = "";
    return;
  }
  reportViewer.innerHTML = activeSection.content_html;
  window.location.hash = activeSection.id;
}

function renderReportSwitcher() {
  const sections = siteData.report_sections || [];
  reportTabs.innerHTML = sections
    .map(
      (item, index) => `
        <button class="report-tab" type="button" data-index="${index}">
          ${item.label}
        </button>
      `
    )
    .join("");

  reportTabs.querySelectorAll(".report-tab").forEach((button) => {
    button.addEventListener("click", () => {
      setActiveReport(Number(button.dataset.index));
    });
  });

  const hash = window.location.hash.replace(/^#/, "");
  const initialIndex = sections.findIndex((item) => item.id === hash);
  setActiveReport(initialIndex >= 0 ? initialIndex : 0);
}

function renderCases() {
  cases.innerHTML = siteData.interesting_cases
    .map(
      (item) => `
        <article class="case">
          <strong>${item.title}</strong>
          <p>talent: ${item.talent.toFixed(3)}</p>
          <p>最终 success: ${item.success.toFixed(2)}</p>
          <p>幸运 ${item.lucky_events} 次，倒霉 ${item.unlucky_events} 次</p>
          <p>${item.comment}</p>
        </article>
      `
    )
    .join("");
}

function renderFigureGrid() {
  figureGrid.innerHTML = Object.entries(siteData.figure_paths)
    .map(
      ([key, value]) => `
        <figure class="figure-card">
          <img src="${value}" alt="${key}" />
          <figcaption>${figureCaptions[key] || key}</figcaption>
        </figure>
      `
    )
    .join("");
}

function renderFundingTable() {
  fundingBody.innerHTML = siteData.funding_table
    .map(
      (row) => `
        <tr>
          <td>${row.name}</td>
          <td>${row.E_norm.toFixed(2)}</td>
          <td>${row.P_T.toFixed(2)}%</td>
          <td>${row.P_star.toFixed(2)}%</td>
          <td>${row.F_T.toFixed(0)}</td>
        </tr>
      `
    )
    .join("");
}

function renderMobilityTable() {
  mobilityBody.innerHTML = siteData.mobility_comparison
    .map(
      (row) => `
        <tr>
          <td>${row.name}</td>
          <td>${row.best_talent_mean.toFixed(3)}</td>
          <td>${row.champion_success_mean.toFixed(2)}</td>
          <td>${(row.top20_share_mean * 100).toFixed(1)}%</td>
          <td>${row.qualified_rate_mean.toFixed(2)}%</td>
          <td>${row.lucky_std_mean.toFixed(2)}</td>
        </tr>
      `
    )
    .join("");
}

function renderGifPreview() {
  gifPreview.src = `./${siteData.gif_path}`;
}

function drawWorld(context, people, events, highlighted, stepText) {
  const canvas = context.canvas;
  context.clearRect(0, 0, canvas.width, canvas.height);
  context.fillStyle = "#fffef8";
  context.fillRect(0, 0, canvas.width, canvas.height);
  context.strokeStyle = "#0f172a";
  context.lineWidth = 2;
  context.strokeRect(
    worldMargin,
    worldMargin,
    canvas.width - worldMargin * 2,
    canvas.height - worldMargin * 2
  );

  people.forEach(([x, y]) => {
    context.fillStyle = "#111827";
    context.beginPath();
    context.arc(worldMargin + x * worldScale, worldMargin + y * worldScale, 1.6, 0, Math.PI * 2);
    context.fill();
  });

  events.forEach((event) => {
    context.fillStyle = event.lucky ? "#16a34a" : "#dc2626";
    context.beginPath();
    context.arc(worldMargin + event.x * worldScale, worldMargin + event.y * worldScale, 3.6, 0, Math.PI * 2);
    context.fill();
  });

  highlighted.forEach((item) => {
    const [x, y] = people[item.index];
    context.strokeStyle = item.kind === "best" ? "#f59e0b" : "#2563eb";
    context.lineWidth = 2.4;
    context.beginPath();
    context.arc(worldMargin + x * worldScale, worldMargin + y * worldScale, 5.8, 0, Math.PI * 2);
    context.stroke();
  });

  context.fillStyle = "#1f2937";
  context.font = "18px sans-serif";
  context.fillText(stepText, 30, 24);
}

function initStaticAnimation() {
  let currentFrame = 0;
  let playing = true;
  const frames = animationData.frames;
  const highlighted = animationData.highlighted;

  function renderFrame(index) {
    const frame = frames[index];
    drawWorld(staticContext, frame.individuals, frame.events, highlighted, `step ${frame.step} / 80`);
    staticTimeline.value = index;
    staticStepLabel.textContent = `step ${frame.step} / 80`;
  }

  function loop() {
    if (!playing) {
      return;
    }
    currentFrame = (currentFrame + 1) % frames.length;
    renderFrame(currentFrame);
  }

  renderFrame(currentFrame);
  const timerId = window.setInterval(loop, 180);

  staticPlayToggle.addEventListener("click", () => {
    playing = !playing;
    staticPlayToggle.textContent = playing ? "暂停" : "播放";
  });

  staticTimeline.max = String(frames.length - 1);
  staticTimeline.addEventListener("input", (event) => {
    currentFrame = Number(event.target.value);
    renderFrame(currentFrame);
  });

  return timerId;
}

function createSimulatorControls() {
  simulatorControlDefinitions.forEach((definition) => {
    const wrapper = document.createElement("div");
    wrapper.className = "sim-control";

    const head = document.createElement("div");
    head.className = "sim-control-head";

    const label = document.createElement("label");
    label.setAttribute("for", `sim-${definition.key}`);
    label.textContent = definition.label;

    const value = document.createElement("span");
    value.className = "sim-value";
    value.id = `sim-${definition.key}-value`;

    const input = document.createElement("input");
    input.type = "range";
    input.id = `sim-${definition.key}`;
    input.min = String(definition.min);
    input.max = String(definition.max);
    input.step = String(definition.step);
    input.value = String(simulatorDefaultConfig[definition.key]);

    head.append(label, value);
    wrapper.append(head, input);
    simulatorControlsGrid.append(wrapper);

    simulatorControlRefs.set(definition.key, {
      definition,
      wrapper,
      input,
      value,
    });

    input.addEventListener("input", () => {
      updateSimulatorControlDisplays();
      syncModeSensitiveControls();
      scheduleSimulatorReset();
    });
  });
}

function updateSimulatorControlDisplays() {
  simulatorControlRefs.forEach(({ definition, input, value }) => {
    value.textContent = definition.formatter(Number(input.value));
  });
}

function getSimulatorConfig() {
  const config = {
    mode: simulatorMode.value,
  };
  simulatorControlRefs.forEach(({ input }, key) => {
    config[key] = Number(input.value);
  });
  return config;
}

function setControlDisabled(key, disabled) {
  const control = simulatorControlRefs.get(key);
  control.input.disabled = disabled;
  control.wrapper.classList.toggle("is-disabled", disabled);
}

function syncModeSensitiveControls() {
  simulatorModeNote.textContent = simulatorModeNotes[simulatorMode.value];

  const movementDisabled = simulatorMode.value === "original";
  const blinkingMode = simulatorMode.value === "blinking_consumed";
  const staticAllMode = simulatorMode.value === "moving_all_static";

  ["agentSpeed", "agentSpeedSigma", "agentDirectionSigma"].forEach((key) => {
    setControlDisabled(key, movementDisabled);
  });
  setControlDisabled("eventSpeed", blinkingMode || staticAllMode);
  ["eventAppearProbability", "eventDisappearProbability"].forEach((key) => {
    setControlDisabled(key, !blinkingMode);
  });
}

function scheduleSimulatorReset() {
  const shouldResume = simulatorPlaying;
  window.clearTimeout(simulatorResetDebounce);
  simulatorResetDebounce = window.setTimeout(() => {
    resetSimulator(shouldResume);
  }, 150);
}

function resetSimulator(autoPlay = true) {
  stopSimulatorLoop();
  simulatorInstance = new BrowserTalentLuckSimulation(getSimulatorConfig(), simulatorSeed);
  simulatorPlaying = autoPlay;
  drawSimulator();
  updateSimulatorButtons();
  if (simulatorPlaying) {
    scheduleSimulatorLoop();
  }
}

function stopSimulatorLoop() {
  if (simulatorTimerId) {
    window.clearTimeout(simulatorTimerId);
    simulatorTimerId = null;
  }
}

function scheduleSimulatorLoop() {
  stopSimulatorLoop();
  simulatorTimerId = window.setTimeout(runSimulatorStep, 90);
}

function runSimulatorStep() {
  if (!simulatorPlaying || !simulatorInstance) {
    return;
  }

  const hasMore = simulatorInstance.advance();
  drawSimulator();
  if (hasMore) {
    scheduleSimulatorLoop();
    return;
  }

  simulatorPlaying = false;
  updateSimulatorButtons();
}

function updateSimulatorButtons() {
  if (!simulatorInstance) {
    simulatorPlayToggle.textContent = "播放";
    return;
  }
  if (simulatorInstance.step >= simulatorInstance.config.simulationSteps) {
    simulatorPlayToggle.textContent = "重播";
    return;
  }
  simulatorPlayToggle.textContent = simulatorPlaying ? "暂停" : "播放";
}

function drawSimulator() {
  if (!simulatorInstance) {
    return;
  }

  const highlighted = [
    { index: simulatorInstance.summary.championIndex, kind: "best" },
    { index: simulatorInstance.summary.highestTalentIndex, kind: "highest_talent" },
  ];
  const people = Array.from({ length: simulatorInstance.config.numberOfIndividuals }, (_, index) => [
    simulatorInstance.individualX[index],
    simulatorInstance.individualY[index],
  ]);
  const events = [];
  for (let index = 0; index < simulatorInstance.config.numberOfEvents; index += 1) {
    if (!simulatorInstance.eventAlive[index] || !simulatorInstance.eventActive[index]) {
      continue;
    }
    events.push({
      x: simulatorInstance.eventX[index],
      y: simulatorInstance.eventY[index],
      lucky: simulatorInstance.eventLucky[index],
    });
  }

  drawWorld(
    simulatorContext,
    people,
    events,
    highlighted,
    `${simulatorInstance.summary.modeLabel} | step ${simulatorInstance.summary.step} / ${simulatorInstance.summary.totalSteps}`
  );

  simulatorStepLabel.textContent = `step ${simulatorInstance.summary.step} / ${simulatorInstance.summary.totalSteps}`;
  simulatorSeedLabel.textContent = `seed ${simulatorSeed}`;

  const statRows = [
    ["冠军 success", formatCompactNumber(simulatorInstance.summary.championSuccess)],
    ["冠军 talent", simulatorInstance.summary.championTalent.toFixed(3)],
    ["最高天赋者 success", formatCompactNumber(simulatorInstance.summary.highestTalentSuccess)],
    ["前 20% success 占比", `${(simulatorInstance.summary.top20Share * 100).toFixed(1)}%`],
    ["高天赋者存活率", `${simulatorInstance.summary.highTalentSurvivalRate.toFixed(1)}%`],
    ["幸运暴露离散度", simulatorInstance.summary.luckyStd.toFixed(2)],
    ["剩余事件数", `${simulatorInstance.summary.remainingEventCount}`],
    ["当前亮着的事件", `${simulatorInstance.summary.activeEventCount}`],
    ["平均 success", formatCompactNumber(simulatorInstance.summary.successMean)],
    ["本步碰撞次数", `${simulatorInstance.summary.interactionsThisStep}`],
  ];

  simulatorStats.innerHTML = statRows
    .map(
      ([label, value]) => `
        <div class="sim-stat">
          <span>${label}</span>
          <strong>${value}</strong>
        </div>
      `
    )
    .join("");
}

function initSimulator() {
  createSimulatorControls();
  updateSimulatorControlDisplays();
  syncModeSensitiveControls();
  resetSimulator(true);

  simulatorMode.addEventListener("change", () => {
    syncModeSensitiveControls();
    resetSimulator(simulatorPlaying);
  });

  simulatorReset.addEventListener("click", () => {
    resetSimulator(simulatorPlaying);
  });

  simulatorPlayToggle.addEventListener("click", () => {
    if (!simulatorInstance) {
      return;
    }

    if (simulatorInstance.step >= simulatorInstance.config.simulationSteps) {
      resetSimulator(true);
      return;
    }

    simulatorPlaying = !simulatorPlaying;
    updateSimulatorButtons();
    if (simulatorPlaying) {
      scheduleSimulatorLoop();
    } else {
      stopSimulatorLoop();
    }
  });

  simulatorStep.addEventListener("click", () => {
    if (!simulatorInstance) {
      return;
    }

    if (simulatorInstance.step >= simulatorInstance.config.simulationSteps) {
      resetSimulator(false);
      return;
    }

    simulatorPlaying = false;
    stopSimulatorLoop();
    simulatorInstance.advance();
    drawSimulator();
    updateSimulatorButtons();
  });

  simulatorRandomSeed.addEventListener("click", () => {
    simulatorSeed = Math.floor(Math.random() * 1_000_000_000);
    resetSimulator(simulatorPlaying);
  });
}

function renderStaticContent() {
  renderHeroMetrics();
  renderCallouts();
  renderReportSwitcher();
  initSpecificPeoplePanel(siteData.specific_people_mvp);
  renderCases();
  renderFigureGrid();
  renderFundingTable();
  renderMobilityTable();
  renderGifPreview();
}

renderStaticContent();
initStaticAnimation();
initSimulator();
