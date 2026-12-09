# c98d: fix the sign-convention slip in c98c section 3, and quantify how underpowered
# the within-window (IS/OOS) bp contrasts are -- i.e. is "no OOS flip" absence or power?
import json, math
J = json.load(open("data/c98c_oos.json", encoding="utf-8"))
T = J["res_T"]; H = J["res_H"]
print("# c98d - sign rule (corrected) and OOS power\n")
print("CORRECTED rule: R-unit inflates the side with the NARROWER relative stop")
print("  => flip requires sign(d_R) == -sign(dlog relw), i.e. d_R * dlog_relw < 0\n")
print("| contrast | d_R | d_bp | dlog relw | flip | d_R*dlr<0 | rule holds |")
print("|---|---|---|---|---|---|---|")
nf = ok = 0
for k, v in T.items():
    pred = v["dR"] * v["dlr"] < 0
    if v["flip"]:
        nf += 1; ok += 1 if pred else 0
    print(f"| {k} | {v['dR']:+.4f} | {v['dB']:+.4f} | {v['dlr']:+.4f} | {'FLIP' if v['flip'] else '-'} | {pred} | {('YES' if pred else 'NO') if v['flip'] else '(n/a)'} |")
for k, v in H.items():
    pred = v["dR"] * v["dlr"] < 0
    if v["flip"]:
        nf += 1; ok += 1 if pred else 0
    print(f"| Q3/H {k} | {v['dR']:+.4f} | {v['dB']:+.4f} | {v['dlr']:+.4f} | {'FLIP' if v['flip'] else '-'} | {pred} | {('YES' if pred else 'NO') if v['flip'] else '(n/a)'} |")
print(f"\n**flips obeying the corrected rule = {ok}/{nf}** (c98c printed 6/12 under a BACKWARDS rule;")
print(" that 6 was the count of NON-flip rows, so c98c's section 3 number is void.)\n")
print("## OOS power: can the within-window bp contrasts even see the full-window effect?\n")
print("| Q | window | d_bp | 2SE(=MDE) | |d_bp|>=MDE | MDE / |d_bp(T_full)| |")
print("|---|---|---|---|---|---|")
for q in ("Q1", "Q2", "Q3", "Q5"):
    ref = abs(T[f"{q}|T_full"]["dB"])
    for cn in ("T_full", "T_IS", "T_OOS"):
        v = T[f"{q}|{cn}"]; mde = 2 * v["sB"]
        print(f"| {q} | {cn} | {v['dB']:+.4f} | {mde:.4f} | {abs(v['dB'])>=mde} | {mde/ref if ref else float('nan'):.2f} |")
print("\nMDE ratio > 1 means the within-window test could NOT have detected an effect")
print("the size of the full-window one => 'no OOS flip' is partly a POWER failure, not absence.")
