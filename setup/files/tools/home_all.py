import linuxcnc, time, sys
N = int(sys.argv[1])
s=linuxcnc.stat(); c=linuxcnc.command()
c.state(linuxcnc.STATE_ESTOP_RESET); c.wait_complete(); time.sleep(0.5)
c.state(linuxcnc.STATE_ON); c.wait_complete(); time.sleep(0.5)
c.mode(linuxcnc.MODE_MANUAL); c.wait_complete(); time.sleep(0.3)
order = [2] + [j for j in range(N) if j != 2]   # joint 2 (Z) has HOME_SEQUENCE 0
for j in order:
    s.poll()
    if s.homed[j]: continue
    c.home(j); c.wait_complete()
    t0=time.time()
    while time.time()-t0 < 40:
        time.sleep(0.5); s.poll()
        if s.homed[j]: break
    print("joint", j, "homed", s.homed[j], flush=True)
s.poll(); print("final", [s.homed[i] for i in range(N)], "enabled", s.enabled, "estop", s.estop, flush=True)
