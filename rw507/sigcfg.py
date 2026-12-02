# Write the per-job signal config for sg*/tr*/sk* arms: sg<N>/tr<N> = only signal N on, sgr = no signals, random null entries on;
# sk<A>x<B>x... = signals A, B, ... on together (step 4 rounds, chain 79); sb = same with the NFI blacklist (chain 82).
import json, re, sys
arm, strat, out = sys.argv[1:4]
n = arm[2:]
on = set(n.split("x")) if arm[:2] in ("sk", "sb") else {n}
flags = sorted(set(re.findall(r'"((?:long|short)_entry_condition_(\d+)_enable)":\s*(?:True|False)', open(strat).read())))
assert n == "r" or on <= {k for _, k in flags}, f"no signal {on - {k for _, k in flags}}"
c = {"long_entry_signal_params": {}, "short_entry_signal_params": {}, "rw507_random": n == "r"}
for f, k in flags: c[f.split("_entry")[0] + "_entry_signal_params"][f] = k in on
json.dump(c, open(out, "w")); print(arm, "on:", [f for f, k in flags if k in on], "random:", n == "r")
