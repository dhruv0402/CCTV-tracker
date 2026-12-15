# sim/ - virtual factory (all data fictional)

    python sim/generate_world.py --seed 7 --employees 60 --date 2026-12-07 --out sim/output
    python sim/render_topdown.py --data sim/output --out sim/output/topdown_timelapse.mp4

Standard library only for the generator; opencv-python + numpy for the renderer.
See docs/08_SIMULATION_AND_MOCK_DATA.md for what each output is for and what it cannot prove.
