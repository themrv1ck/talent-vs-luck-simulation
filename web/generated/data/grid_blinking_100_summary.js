window.__TVL_GRID_BLINKING_100_SUMMARY__ = {
  "title": "100人网格起点 + 人物移动 + 事件闪烁耗尽",
  "headline": "这个版本单独看的重点不是天赋，而是规则整齐的起点，在事件会耗尽的世界里到底还能影响多大。",
  "config": {
    "world_size": 201,
    "number_of_individuals": 100,
    "number_of_events": 50,
    "lucky_event_share": 0.5,
    "mean_talent": 0.6,
    "stdev_talent": 0.1,
    "initial_success": 10.0,
    "simulation_steps": 80,
    "movement_distance": 2.0,
    "lucky_event_movement_distance": null,
    "unlucky_event_movement_distance": null,
    "interaction_radius": 1.0,
    "funding_interval_steps": 10,
    "individuals_move": true,
    "individual_initial_layout": "grid",
    "individual_grid_columns": 10,
    "individual_movement_distance": 2.0,
    "individual_speed_stdev": 0.5,
    "individual_direction_stdev": 0.39269908169872414,
    "blinking_events": true,
    "event_appearance_probability": 0.08,
    "event_disappearance_probability": 0.18
  },
  "single_run_best_success": 10.0,
  "single_run_max_talent": 0.9128969056302215,
  "top_20_share": 0.20408163265306123,
  "best_talent_100_mean": 0.6209553971409971,
  "champion_success_100_mean": 19.7,
  "comparison_rows": [
    {
      "name": "随机起点 + 人物移动 + 事件闪烁耗尽",
      "best_talent_mean": 0.6100926180430254,
      "champion_success_mean": 19.566666666666666,
      "top20_share_mean": 0.22295898788807922,
      "qualified_rate_mean": 3.0120842689364697,
      "lucky_std_mean": 0.19469272401936755,
      "highest_talent_is_champion_rate": 1.0
    },
    {
      "name": "10×10 网格起点 + 人物移动 + 事件闪烁耗尽",
      "best_talent_mean": 0.6140076326356243,
      "champion_success_mean": 19.266666666666666,
      "top20_share_mean": 0.22198203262418506,
      "qualified_rate_mean": 2.844394037040535,
      "lucky_std_mean": 0.19083800172498613,
      "highest_talent_is_champion_rate": 0.6666666666666667
    }
  ],
  "interesting_cases": [
    {
      "title": "单次实验冠军",
      "talent": 0.6051049616553196,
      "success": 10.0,
      "lucky_events": 0,
      "unlucky_events": 0,
      "comment": "起点再整齐，最后冲到前面的也还是更会接住好运的人。"
    },
    {
      "title": "单次实验最高天赋者",
      "talent": 0.9128969056302215,
      "success": 10.0,
      "lucky_events": 0,
      "unlucky_events": 0,
      "comment": "天赋最高的人，依旧不保证是冠军。"
    },
    {
      "title": "单次实验最倒霉者",
      "talent": 0.5067730838890778,
      "success": 5.0,
      "lucky_events": 0,
      "unlucky_events": 1,
      "comment": "事件会耗尽，但坏运照样足够把人压到很低。"
    },
    {
      "title": "100 次实验总冠军",
      "talent": 0.5465415267680122,
      "success": 40.0,
      "lucky_events": 2,
      "unlucky_events": 0,
      "comment": "100 次里最夸张的一次，还是靠连续吃到好运。"
    }
  ],
  "figure_paths": {
    "initial": "generated/figures/grid_blinking_100_initial_world.png",
    "success_distribution": "generated/figures/grid_blinking_100_success_distribution.png",
    "talent_success": "generated/figures/grid_blinking_100_talent_success.png"
  },
  "gif_path": "generated/media/grid_blinking_100_animation.gif"
};
