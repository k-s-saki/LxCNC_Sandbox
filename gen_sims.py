# Generate N-axis mm sims from sim-9axis-radius/axis_9axis.ini (same HAL, same var setup).
import os, re, shutil
SRC = os.path.expanduser('~/saki-lxcnc/sim-9axis-radius')
def split_sections(text):
    head, secs, cur, buf = [], [], None, []
    for ln in text.split('\n'):
        m = re.match(r'^\s*\[(.+?)\]\s*$', ln)
        if m:
            if cur is None: head = buf
            else: secs.append((cur, buf))
            cur, buf = m.group(1), [ln]
        else:
            buf.append(ln)
    if cur is None: head = buf
    else: secs.append((cur, buf))
    return head, secs
def build(n, letters, joint_map):
    # joint_map: list of source joint numbers for new joints 0..n-1
    text = open(os.path.join(SRC, 'axis_9axis.ini'), encoding='utf-8').read()
    head, secs = split_sections(text)
    out = list(head)
    dst = f'sim-{n}axis-radius'
    for name, buf in secs:
        if re.match(r'AXIS_[A-Z]$', name):
            if name[-1] not in letters: continue
        elif re.match(r'JOINT_\d+$', name):
            continue  # re-added below
        elif name == 'AXIS_B' and 'B' not in letters: continue
        body = '\n'.join(buf)
        body = re.sub(r'(?m)^(\s*)JOINTS\s*=\s*\d+', lambda m: f'{m.group(1)}JOINTS = {n}', body)
        body = re.sub(r'(?m)^(\s*)COORDINATES\s*=.*$', lambda m: f'{m.group(1)}COORDINATES = {" ".join(letters)}', body)
        # trivkins maps joints to XYZABCUVW by default; name the coordinates so joint i is the i-th letter used
        body = re.sub(r'(?m)^(\s*)KINEMATICS\s*=\s*trivkins.*$', lambda m: f'{m.group(1)}KINEMATICS = trivkins coordinates={"".join(letters)}', body)
        body = re.sub(r'(?m)^(\s*)GEOMETRY\s*=.*$', lambda m: f'{m.group(1)}GEOMETRY = {"".join(letters)}', body)
        body = re.sub(r'(?m)^\s*HALFILE = locking_indexer.hal\s*$\n?', '', body)
        if name == 'HAL' or 'HALFILE' in body:
            pass
        out.append(body) if False else None
        out.append(body)
    # joint sections
    for j, src in enumerate(joint_map):
        m = re.search(r'(?ms)^\[JOINT_%d\]\n.*?(?=^\[|\Z)' % src, text)
        block = m.group(0).rstrip('\n')
        block = re.sub(r'^\[JOINT_%d\]' % src, '[JOINT_%d]' % j, block)
        out.append(block)
    res = '\n'.join(out).replace('sim-9axis-radius', dst)
    res = re.sub(r'(?m)^\s*LOCKING_INDEXER_JOINT.*\n', '', res)
    res = res.replace('EMCMOT = motmod unlock_joints_mask=0x10', 'EMCMOT = motmod')
    res = re.sub(r'(?m)^\s*HALFILE = locking_indexer\.hal\s*\n', '', res)
    res = re.sub(r'(?m)^(\s*)PARAMETER_FILE.*$', lambda m: m.group(0), res)
    d = os.path.expanduser(f'~/saki-lxcnc/{dst}')
    if os.path.isdir(d): shutil.rmtree(d)
    os.makedirs(d)
    for f in os.listdir(SRC):
        p = os.path.join(SRC, f)
        if os.path.isfile(p): shutil.copy2(p, d)
    open(os.path.join(d, 'axis_%daxis.ini' % n), 'w', encoding='utf-8').write(res)
    print('wrote', dst, 'joints', joint_map)
build(3, list('XYZ'), [0, 1, 2])
build(4, list('XYZA'), [0, 1, 2, 3])
build(5, list('XYZAC'), [0, 1, 2, 3, 5])
