"""Optional authoring utility; the generated MP4 is included for browser QA.

Requires imageio-ffmpeg in ../.tools. Not required to run the portfolio.
"""
from pathlib import Path
import subprocess
import sys

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / '.tools'))
import imageio_ffmpeg

subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), '-hide_banner', '-loglevel', 'error', '-y',
    '-f', 'lavfi', '-i', 'color=c=0x123e3c:s=320x180:r=25:d=3',
    '-vf', 'drawbox=x=20:y=20:w=280:h=140:color=white@0.5:t=2,drawbox=x=159:y=20:w=2:h=140:color=white@0.5:t=fill',
    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
    '-metadata', 'title=SYNTHETIC SOFTWARE TEST CLIP - NOT MATCH FOOTAGE',
    str(root / 'examples/synthetic-test.mp4')], check=True)
print('Generated a three-second synthetic test clip, not real match footage.')
