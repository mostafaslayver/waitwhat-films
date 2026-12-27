import subprocess, sys, os

VID = '/downloads/fireworks_EN_v1.mp4'
times = [5.2, 8.9, 12.2, 15.6, 19.0, 22.4, 25.8, 29.2, 32.6, 36.4, 39.2, 41.5]
paths = []
for t in times:
    p = '/tmp/g_%.1f.png' % t
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', VID, '-ss', str(t), '-frames:v', '1',
                    '-vf', 'scale=270:480', p], check=True)
    paths.append(p)

rows = [paths[0:6], paths[6:12]]
inputs = []
for r in rows:
    inputs += r
args = ['ffmpeg', '-v', 'error', '-y']
for p in inputs:
    args += ['-i', p]
fc = ('[0][1][2][3][4][5]hstack=6[a];[6][7][8][9][10][11]hstack=6[b];[a][b]vstack')
args += ['-filter_complex', fc, '/downloads/sheet_c.png']
subprocess.run(args, check=True)
print('ok')
