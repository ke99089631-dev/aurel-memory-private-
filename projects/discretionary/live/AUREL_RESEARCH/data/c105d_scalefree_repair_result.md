# c105d - scale-free repair of the Roll counter-argument (POST-HOC, labelled)

ar_k = E[r_t*r_t+1]/E[r_t^2] within |r_t| quintile k. Dimensionless. Year = unit of inference.
Roll/feed-noise prediction: ar most NEGATIVE in Q1, -> 0 in Q5  (ar gradient Q5-Q1 > 0).
Size-conditional reversal prediction: ar more NEGATIVE as size grows (gradient Q5-Q1 < 0).
Null = sign permutation of r (|r| and quintile labels bit-identical), 200 draws, centre 0.

| market | window | years | ar Q1 | ar Q2 | ar Q3 | ar Q4 | ar Q5 | **Q5-Q1** | 95% CI | 帰無 sd | **z** | Roll 予測と整合? |
|---|---|---|---|---|---|---|---|---|---|---|---|
| XAU | IS <=2017 | 8 | +0.0722 | +0.0033 | -0.0055 | -0.0151 | -0.0159 | **-0.0881** | [-0.1547,-0.0214] | 0.0275 | **-3.2** | NO (逆向き) |
| XAU | OOS >=2018 | 9 | -0.0010 | -0.0223 | -0.0166 | -0.0184 | -0.0159 | **-0.0149** | [-0.0784,+0.0486] | 0.0281 | **-0.5** | NO (逆向き) |
| US500 | IS <=2017 | 6 | -0.1482 | -0.0212 | -0.0328 | -0.0387 | -0.0173 | **+0.1309** | [-0.1565,+0.4183] | 0.1023 | **+1.2** | 整合 |
| US500 | OOS >=2018 | 9 | -0.0255 | -0.0206 | -0.0271 | -0.0206 | -0.0069 | **+0.0186** | [-0.0374,+0.0746] | 0.0289 | **+0.7** | 整合 |
| US100 | IS <=2017 | 6 | -0.0712 | -0.0063 | -0.0214 | -0.0273 | -0.0109 | **+0.0603** | [+0.0078,+0.1129] | 0.0449 | **+1.5** | 整合 |
| US100 | OOS >=2018 | 9 | -0.0153 | -0.0162 | -0.0107 | -0.0220 | -0.0018 | **+0.0135** | [-0.0277,+0.0547] | 0.0294 | **+0.4** | 整合 |

読み: 金だけが **負**（大きい動きほど反転が強い）＝ Roll/ノイズ説の予測と**符号が逆**。
      指数は **正**（小さい動きほど反転が強い）＝ ノイズ説の予測どおり。

total runtime 51.3s