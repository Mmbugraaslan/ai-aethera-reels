set -e
cd /home/claude/pro-real-work/scripts
python3 run_pipeline.py --scene snow_street --out /home/claude/pro-real-work/renders_snow --res 720x1280 --stages 1-4 --samples 48
python3 run_pipeline.py --scene snow_street --out /home/claude/pro-real-work/renders_snow --res 720x1280 --stages 5-6 --samples 72
python3 run_pipeline.py --scene snow_street --out /home/claude/pro-real-work/renders_snow --res 720x1280 --stages 7 --samples 96
python3 run_pipeline.py --scene snow_street --out /home/claude/pro-real-work/renders_snow --res 720x1280 --stages 8 --samples 96 --shots birds,fly,hero
echo ALLDONE
