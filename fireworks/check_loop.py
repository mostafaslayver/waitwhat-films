import subprocess
import numpy as np
from PIL import Image

VID = '/downloads/fireworks_EN_v1.mp4'


def grab(t, path, w=270, h=480):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', VID, '-ss', str(t), '-frames:v', '1',
                    '-vf', 'scale=%d:%d' % (w, h), path], check=True)
    return np.array(Image.open(path).convert('RGB')).astype(np.int16)


a = grab(0.0, '/tmp/l0.png', 1080, 1920)
b = grab(47.95, '/tmp/l1.png', 1080, 1920)
d = np.abs(a - b).mean()
print('loop diff (mean abs):', round(float(d), 2))
c = grab(0.1, '/tmp/l2.png', 1080, 1920)
print('control diff (0.0 vs 0.1):', round(float(np.abs(a - c).mean()), 2))

for t, nm in ((41.5, 'tilt1'), (43.4, 'tilt2'), (44.5, 'tilt3'), (46.4, 'tilt4')):
    grab(t, '/tmp/%s.png' % nm, 270, 480)
paths = ['/tmp/tilt1.png', '/tmp/tilt2.png', '/tmp/tilt3.png', '/tmp/tilt4.png']
args = ['ffmpeg', '-v', 'error', '-y']
for p in paths:
    args += ['-i', p]
args += ['-filter_complex', '[0][1][2][3]hstack=4', '/downloads/sheet_tilt.png']
subprocess.run(args, check=True)
print('ok')
