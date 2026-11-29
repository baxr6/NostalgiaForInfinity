# Write the per-job signal config for sg* arms: sg<N> = only signal N on, sgr = no signals, random null entries on.
import json, re, sys
arm, strat, out = sys.argv[1:4]
n = arm[2:]
flags = sorted(set(re.findall(r'"((?:long|short)_entry_condition_(\d+)_enable)":\s*(?:True|False)', open(strat).read())))
assert n == "r" or any(k == n for _, k in flags), f"no signal {n}"
c = {"long_entry_signal_params": {}, "short_entry_signal_params": {}, "rw507_random": n == "r"}
for f, k in flags: c[f.split("_entry")[0] + "_entry_signal_params"][f] = k == n
json.dump(c, open(out, "w")); print(arm, "on:", [f for f, k in flags if k == n], "random:", n == "r")
