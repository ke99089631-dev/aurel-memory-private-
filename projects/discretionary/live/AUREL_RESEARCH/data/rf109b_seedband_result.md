# rf109b - seed band for close(Q5), for the W3/W4 split, and for rf109a's -32pp

4 new independent seeds [10900201, 10900202, 10900203, 10900204], 10 paired draws each.
Arms {all, Q5, dose0.71}.  dose0.71 = the magnitude-matched control for the OOS window.
zeta_real: IS 2010-2017 +0.4797 | OOS 2018-26H1 +0.4917 | W3 2018-2021 +0.5158 | W4 2022-26H1 +0.4658

  seed 10900201 done  [16.2s]
  seed 10900202 done  [37.5s]
  seed 10900203 done  [52.4s]
  seed 10900204 done  [66.8s]

## 1. close(Q5) - the headline quantity, now across 10 independent seeds

| source | seed | IS | **OOS** | W3 2018-2021 | W4 2022-26H1 |
|---|---|---|---|---|---|
| c105b (c109 1-6) | 105002 | 78% | **94%** | - | - |
| c109a | 1090001 | 64% | **77%** | - | - |
| c109b | 1090011 | 72% | **73%** | - | - |
| c109b | 1090012 | 66% | **84%** | - | - |
| c109b | 1090013 | 67% | **79%** | - | - |
| **rf109a** | 10900109 | 68% | **61%** | **-1%** | **+103%** |
| **rf109b** | 10900201 | 66% | **70%** | **+27%** | **+98%** |
| **rf109b** | 10900202 | 60% | **70%** | **+28%** | **+99%** |
| **rf109b** | 10900203 | 60% | **71%** | **+23%** | **+99%** |
| **rf109b** | 10900204 | 68% | **77%** | **+24%** | **+111%** |

- c109's 5-seed report: OOS mean 81% +-4pp (se), sd 8pp, band 73..94%
- **10 seeds (c109's 5 + my 5): OOS mean 76% +-3pp (se), sd 9pp, band 61..94%**
- 10 seeds IS: mean 67%, sd 5pp, band 60..78%
- **4/5 of my seeds fall OUTSIDE c109's reported 5-seed band** (73..94%).

## 2. the OOS sub-split: does the headline live only in 2022-26H1?  (MY claim, stress-tested)

- W3 2018-2021 close(Q5): mean **+20%**, sd 12pp, band -1..+28% (n=5 seeds)
- W4 2022-26H1 close(Q5): mean **+102%**, sd 5pp, band +98..+111% (n=5 seeds)
- difference W4 - W3 = **+82pp**, se of difference 6pp

## 3. rf109a's R1 (-32pp) across seeds: close(Q5) - close(dose 0.71), OOS

| seed | close(Q5) | close(dose0.71) | difference |
|---|---|---|---|
| 10900201 | 70% | 89% | **-20pp** |
| 10900202 | 70% | 91% | **-22pp** |
| 10900203 | 71% | 95% | **-24pp** |
| 10900204 | 77% | 95% | **-17pp** |
| 10900109 (rf109a) | 61% | 93% | **-32pp** |

- mean **-23pp**, sd 6pp, band -32..-17pp over 5 seeds.  c109 reported **+50pp** against dose(0.20).

total runtime 66.8s
