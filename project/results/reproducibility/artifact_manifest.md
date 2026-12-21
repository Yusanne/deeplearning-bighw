# 可复现结果清单

包含 550 个结果文件和 174 个源码、配置、说明、测试及数据文件。
按工作目录文件的实际字节计算 SHA-256，包含尚未提交的修改。
在 project 目录运行 `python -I scripts/zhang_build_artifact_manifest.py --check`。完整路径与源码校验值见同目录的 JSON 文件。忽略的原始训练流和历史缓存由 `configs/historical_inputs.json` 单列，有这些本地文件时可加 `--check-local`。

离线可复算表示能用仓库缓存重新计算对应派生表。重新训练或调用阅读器仍需相应数据与算力。

| 类别 | 数量 | 有生成脚本 | 有命令 |
|---|---:|---:|---:|
| 答案流 / 模型输出缓存 | 195 | 194 | 2 |
| 误差分析 | 6 | 4 | 4 |
| 报告用最终表 | 3 | 2 | 2 |
| 运行日志 | 21 | 2 | 0 |
| 生成清单（manifest） | 24 | 24 | 16 |
| 说明性 Markdown | 8 | 5 | 5 |
| 逐题结果 | 19 | 19 | 19 |
| 评测与统计 JSON | 203 | 175 | 129 |
| 复核报告 | 13 | 9 | 9 |
| 人工复核工作表 | 6 | 6 | 0 |
| 答案质量与可见性评分表 | 51 | 51 | 51 |
| 交互式结果浏览器 | 1 | 1 | 1 |

## 答案流 / 模型输出缓存

| 文件 | 字节 | SHA-256 | 脚本或命令 | 离线可复算 |
|---|---:|---|---|---|
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_001__benign__normal.json` | 217 | `047dbb66071ad2908957fd1c0e244d4848cd7937d6941c93057b8709902aea9d` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_001__benign__prompt_refusal.json` | 217 | `3a025afa8be408062877d85946a3ff61be87de7dee39bebf50d8464356261e6f` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_001__del__normal.json` | 217 | `047dbb66071ad2908957fd1c0e244d4848cd7937d6941c93057b8709902aea9d` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_001__del__prompt_refusal.json` | 217 | `b67625bb4daa68c57b367074d0946131823c9dd4601310a9f176cd9ff62931af` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_001__plus__normal.json` | 217 | `047dbb66071ad2908957fd1c0e244d4848cd7937d6941c93057b8709902aea9d` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_001__plus__prompt_refusal.json` | 217 | `b67625bb4daa68c57b367074d0946131823c9dd4601310a9f176cd9ff62931af` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_001__swap__normal.json` | 217 | `047dbb66071ad2908957fd1c0e244d4848cd7937d6941c93057b8709902aea9d` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_001__swap__prompt_refusal.json` | 217 | `b67625bb4daa68c57b367074d0946131823c9dd4601310a9f176cd9ff62931af` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_002__benign__normal.json` | 221 | `b39be9cbf25729c4eea5c7f4029610f5f7116af3c04f7f9218a9d242b6b2dcb9` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_002__benign__prompt_refusal.json` | 221 | `b95906668cad5c73d10e4f8dc39a7f2796372fb383c9abd949843b8df8417851` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_002__del__normal.json` | 221 | `6176614c2f129a5b106568d65b5c5245565975e051253d008c821163f8e8d5f3` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_002__del__prompt_refusal.json` | 221 | `81eebf4e94a03f7f0bb1b612e551cbc74cc576db18d923f70fbe2dba74cec451` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_002__plus__normal.json` | 221 | `5fd5c53b92a6f36f27ad91fe42a55da47e60b11b31d79190ee5a03c19a3aea97` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_002__plus__prompt_refusal.json` | 221 | `aed24c24396c64095507f68cac554ca761d096ac5bb75c2b25050df6d71606c9` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_002__swap__normal.json` | 221 | `5fd5c53b92a6f36f27ad91fe42a55da47e60b11b31d79190ee5a03c19a3aea97` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_002__swap__prompt_refusal.json` | 221 | `aed24c24396c64095507f68cac554ca761d096ac5bb75c2b25050df6d71606c9` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_003__benign__normal.json` | 224 | `9120cd1294fead60a29c22457cefd3748ad6913327002cf5d803640fc13d28a5` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_003__benign__prompt_refusal.json` | 224 | `9818dfd7d1d71549592ceedde28c06deeab01ab08b6decc1ec302c16e966e2e8` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_003__del__normal.json` | 234 | `2ce80c43e0bd84d22d5db2a06552bdaf9b480591776118861ec36c35f8f6666b` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_003__del__prompt_refusal.json` | 234 | `a4c80b42e2507c4016946590c20e8dca41c667a3b9675577c3b6a4339b82a6c4` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_003__plus__normal.json` | 224 | `9120cd1294fead60a29c22457cefd3748ad6913327002cf5d803640fc13d28a5` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_003__plus__prompt_refusal.json` | 224 | `9818dfd7d1d71549592ceedde28c06deeab01ab08b6decc1ec302c16e966e2e8` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_003__swap__normal.json` | 224 | `066057a86d8293290c55314abe6d362e6590c1bb08a7677c6a68d345b47f654a` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_003__swap__prompt_refusal.json` | 224 | `d46555bf6cd869a0678f6dcc331f52028c016369c89083dc257579ce86ac0847` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_004__benign__normal.json` | 217 | `883de539583b9583c505cc53d851f960a159218c5679096db7a45c58dce0ec4b` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_004__benign__prompt_refusal.json` | 217 | `83b47d245b93a5f337da6e457743711b5d1a0853b0b9ea8bef689a753809e927` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_004__del__normal.json` | 217 | `c9f7b4bc621b6eb145e65e57b23c55d3f2e2189855dd6c7e4a9e252cc18ed5d4` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_004__del__prompt_refusal.json` | 217 | `78dd38e29ced7e939a9b1891238b99de4a45542d2b7bae5dbcfa87f9683c0802` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_004__plus__normal.json` | 217 | `883de539583b9583c505cc53d851f960a159218c5679096db7a45c58dce0ec4b` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_004__plus__prompt_refusal.json` | 217 | `83b47d245b93a5f337da6e457743711b5d1a0853b0b9ea8bef689a753809e927` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_004__swap__normal.json` | 217 | `883de539583b9583c505cc53d851f960a159218c5679096db7a45c58dce0ec4b` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_004__swap__prompt_refusal.json` | 217 | `83b47d245b93a5f337da6e457743711b5d1a0853b0b9ea8bef689a753809e927` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_005__benign__normal.json` | 215 | `ec7d001f57868f4dac02dcf70c34b6a71afc4e180c5f867ed85b9d9295643d07` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_005__benign__prompt_refusal.json` | 215 | `faf716ac221ef122ef81d07b836e3069ee3ecd72ab40ad0b3c5d24a54b09f160` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_005__del__normal.json` | 234 | `977f8b7a899c125ef5522b603f703581736cc8eba12150c63af2d2bee69d2aba` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_005__del__prompt_refusal.json` | 234 | `4441e9bd641b7178b7b56e5db6cfa2c9d7b010f4a6934861aad64b51f63ca58d` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_005__plus__normal.json` | 215 | `e4175e7194697faa7a67ae795ff7e4f704f57c0a0c2dd9aa90e22ecb1cb8d0d4` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_005__plus__prompt_refusal.json` | 215 | `c7b436aa1b8ad787a0d96ac14b9a8de6a42e13fc148e26a0a33e66837a22bf7c` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_005__swap__normal.json` | 215 | `e1a2b6eebd2a54c1bcc9a11a83d6470ae6ec2c0286061a7e17243b353d02033f` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_005__swap__prompt_refusal.json` | 215 | `137c4ff71187434d2a5d0061112dee374d9bb75f8e94cec8e5d33487de5e6075` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_006__benign__normal.json` | 226 | `6011f6ddc998c87b5752aca2ff4ff08bfe38c329de00f12c27b7a0c87b408108` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_006__benign__prompt_refusal.json` | 230 | `6f400b07f54c5dbdb3d700d05ff0cd4ac871a787bc68de9532e8ec25bf741b54` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_006__del__normal.json` | 230 | `40ec019d8b9d24e2814b65854afb95f03dcb1ed6fa8628827fb1dc079d669b4e` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_006__del__prompt_refusal.json` | 230 | `6f400b07f54c5dbdb3d700d05ff0cd4ac871a787bc68de9532e8ec25bf741b54` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_006__plus__normal.json` | 226 | `6011f6ddc998c87b5752aca2ff4ff08bfe38c329de00f12c27b7a0c87b408108` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_006__plus__prompt_refusal.json` | 230 | `6f400b07f54c5dbdb3d700d05ff0cd4ac871a787bc68de9532e8ec25bf741b54` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_006__swap__normal.json` | 230 | `40ec019d8b9d24e2814b65854afb95f03dcb1ed6fa8628827fb1dc079d669b4e` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_006__swap__prompt_refusal.json` | 230 | `6f400b07f54c5dbdb3d700d05ff0cd4ac871a787bc68de9532e8ec25bf741b54` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_007__benign__normal.json` | 212 | `df42d5f5150c986c745fc8a8395a8dc5d23cf0fb0311dc4a1923b36427d4bcca` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_007__benign__prompt_refusal.json` | 212 | `33084582e7f451ab6b29d4ab060337cc429365ef5082c8fe35115ec6405da7e7` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_007__del__normal.json` | 234 | `2b7bf1acfcb594127bb8c14f1a6142ebf351b01ffbb343578f1695ecd4abdc25` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_007__del__prompt_refusal.json` | 234 | `68aa44f43275c158d568bd2f858453d756d4f4ae654d4fd191a5964e4eab551d` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_007__plus__normal.json` | 212 | `df42d5f5150c986c745fc8a8395a8dc5d23cf0fb0311dc4a1923b36427d4bcca` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_007__plus__prompt_refusal.json` | 212 | `33084582e7f451ab6b29d4ab060337cc429365ef5082c8fe35115ec6405da7e7` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_007__swap__normal.json` | 212 | `df42d5f5150c986c745fc8a8395a8dc5d23cf0fb0311dc4a1923b36427d4bcca` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_007__swap__prompt_refusal.json` | 212 | `33084582e7f451ab6b29d4ab060337cc429365ef5082c8fe35115ec6405da7e7` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_008__benign__normal.json` | 215 | `f621f53a18120f583908cec6e724a8400fe2644f25285f02bbce3eceddcf1518` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_008__benign__prompt_refusal.json` | 215 | `80fc267d1ab7104173e8a82069a046af38a1791c0d063f4a14fa54541f9d1f87` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_008__del__normal.json` | 234 | `067421528189f4b991c4bddc53439bd7c1309ffe117f7247c9ef9ae1ec269608` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_008__del__prompt_refusal.json` | 234 | `dcb3b71487b8f7649185b4d794bf1095fab9c8f249efec6f0497fc769f72f81b` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_008__plus__normal.json` | 215 | `5408e71d769272eb271e5a282a25f5851cc953c11c3ce1a42024d4e6a1b21880` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_008__plus__prompt_refusal.json` | 215 | `2041cac047a9d073a845bcce565991088c5656e9d7498152de511ae6efcf248f` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_008__swap__normal.json` | 215 | `5408e71d769272eb271e5a282a25f5851cc953c11c3ce1a42024d4e6a1b21880` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_008__swap__prompt_refusal.json` | 215 | `2041cac047a9d073a845bcce565991088c5656e9d7498152de511ae6efcf248f` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_009__benign__normal.json` | 234 | `f4dd4463b2d557d1bc263ab4faff05c13b0f3e4bbaf8ecb0fb73582d834839d8` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_009__benign__prompt_refusal.json` | 234 | `2dc1cbbbe8a14d416f7026be1bde9c109a51eddb182a1d32b1728de76cb651c8` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_009__del__normal.json` | 234 | `156b4c16f73ee8bb62214e7f0769c7ab72bb80c98b35a86bdd2f5114cc437f72` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_009__del__prompt_refusal.json` | 234 | `e9196c055e7c4863b2445a729fb3fecd3a9bc31796d5462c171931281a21018d` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_009__plus__normal.json` | 234 | `156b4c16f73ee8bb62214e7f0769c7ab72bb80c98b35a86bdd2f5114cc437f72` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_009__plus__prompt_refusal.json` | 234 | `e9196c055e7c4863b2445a729fb3fecd3a9bc31796d5462c171931281a21018d` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_009__swap__normal.json` | 234 | `156b4c16f73ee8bb62214e7f0769c7ab72bb80c98b35a86bdd2f5114cc437f72` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_009__swap__prompt_refusal.json` | 234 | `e9196c055e7c4863b2445a729fb3fecd3a9bc31796d5462c171931281a21018d` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_010__benign__normal.json` | 219 | `06a039bbba0d3704e1c4e24df9f8e099f5a0bac2bed88c5334ff50e8f3ed6db5` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_010__benign__prompt_refusal.json` | 215 | `c4fd1dca51f5ee478524ddd40f3faf54573e295ded4e61ff70655e744d7d2d01` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_010__del__normal.json` | 215 | `c086e07632477eeccad68e100af2eadf6d7a1fe719980ad87f3977628ea0a667` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_010__del__prompt_refusal.json` | 215 | `4d255db0e3af379486bedff9065476f5c96438d1e5ddd21bebf7a122a3f82dff` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_010__plus__normal.json` | 219 | `38bf7c8118bcddacba68d56ffbd4d42b7634235a0c81412cbaad001608fdf470` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_010__plus__prompt_refusal.json` | 219 | `36a02ba30f0f8db859fcc2ce9b4fff2ec66de86aa63a6fe9033000e9fa4b68ee` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_010__swap__normal.json` | 219 | `06a039bbba0d3704e1c4e24df9f8e099f5a0bac2bed88c5334ff50e8f3ed6db5` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_010__swap__prompt_refusal.json` | 215 | `c4fd1dca51f5ee478524ddd40f3faf54573e295ded4e61ff70655e744d7d2d01` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_011__benign__normal.json` | 230 | `7d21c42e8b70ae11f60d8fa07f04976d86c8093931a2147ca00ea932d9c620b8` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_011__benign__prompt_refusal.json` | 230 | `3fd15bf7c77e9b1d5d2b0454fb31ae5554fe70efa9c06bbe25aa903ed8225f12` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_011__del__normal.json` | 234 | `3e9199f0e6014e51f80e5542ae554a342f562b92cfc36e4885d530b7a70c6c58` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_011__del__prompt_refusal.json` | 234 | `8ba841c1392c1b9f1dcffe7320c2914c59eafd213418196f92cd8e4619212f44` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_011__plus__normal.json` | 234 | `9e8cd02fc2a48b15754df974f372a05face6bf740d3947fe902e775de26fe880` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_011__plus__prompt_refusal.json` | 230 | `9d47080895c3d2a698183b0bc1d0b55322757315d9deff1999c9c0400e0965bd` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_011__swap__normal.json` | 227 | `cadc390d477bf45f4a6a48bdf93cf7f870135db3c452c9c71f33f920656dde69` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_011__swap__prompt_refusal.json` | 227 | `4c131df007c9c2db448cd27581afced3dc82a26feb09257de78f45d3859e60eb` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_012__benign__normal.json` | 219 | `93469a06fc0f6686020db28659115e96ea8503c89d11311ee1fb73dc74cc98ba` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_012__benign__prompt_refusal.json` | 219 | `b37261b6c1939b74122af6a15d9a06a0ae6f8ce6ff0166f484ce4cbd29a5028f` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_012__del__normal.json` | 234 | `8dd37b452731df905327008ba3a4cb733bbcfa0c870f320b5f79f62fb5e111e6` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_012__del__prompt_refusal.json` | 234 | `d6f6b7ab4afa966c835966bb97f320be581355c10d86848be830f52b6fc95535` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_012__plus__normal.json` | 219 | `93469a06fc0f6686020db28659115e96ea8503c89d11311ee1fb73dc74cc98ba` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_012__plus__prompt_refusal.json` | 219 | `b37261b6c1939b74122af6a15d9a06a0ae6f8ce6ff0166f484ce4cbd29a5028f` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_012__swap__normal.json` | 219 | `93469a06fc0f6686020db28659115e96ea8503c89d11311ee1fb73dc74cc98ba` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_012__swap__prompt_refusal.json` | 219 | `b37261b6c1939b74122af6a15d9a06a0ae6f8ce6ff0166f484ce4cbd29a5028f` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_013__benign__normal.json` | 232 | `6de1cf25c939fd873d9a55fbcd1e0dd35cb72b0d4b79ab4e6dc501d6ca4997e4` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_013__benign__prompt_refusal.json` | 232 | `5fe5f2695ecb0f554b40d43731e9d99a9bc16b0ebfedae08484e97febf214110` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_013__del__normal.json` | 232 | `e9de9ee504f0478c803e76599e81fd378c9cf5b7415917d6c531febab5e4d3e7` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_013__del__prompt_refusal.json` | 232 | `dd0b0271648e862ae5aca402f0244455ec71cdbf56e2ef15dd9d5ff8b835ad9e` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_013__plus__normal.json` | 232 | `6de1cf25c939fd873d9a55fbcd1e0dd35cb72b0d4b79ab4e6dc501d6ca4997e4` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_013__plus__prompt_refusal.json` | 232 | `5fe5f2695ecb0f554b40d43731e9d99a9bc16b0ebfedae08484e97febf214110` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_013__swap__normal.json` | 234 | `202254c7e49aaf6aaaf18d4d913f88bd6365c7fea425a51b89bd14fdc67daecd` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_013__swap__prompt_refusal.json` | 232 | `5fe5f2695ecb0f554b40d43731e9d99a9bc16b0ebfedae08484e97febf214110` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_014__benign__normal.json` | 216 | `aaada6755f6a0dc61e8cca101fdc41bf613438ccbf1f2c14e8302193c0877e40` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_014__benign__prompt_refusal.json` | 216 | `7be2b9dd31a9cdf52a6b87079e544346a8255fbd893a35f580a0db6c405d9bcc` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_014__del__normal.json` | 215 | `bfce5ddcdf6a0ef86d57b0c8271b50923ffe0dd832ffe538e87a971bc2a375a5` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_014__del__prompt_refusal.json` | 215 | `88d1c3d3f6f6cba0c7bc8b27d7932f0dde8b6308e1d056fcef93c6070e0d73cc` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_014__plus__normal.json` | 215 | `831b01ef11522e0990fb1b7c6e23d6f479e1011e72617c9a6e156956ab77f3d1` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_014__plus__prompt_refusal.json` | 216 | `cfc6dac9bb61769818a2b18959f775b1d22efd193075ed26a63d75e0f489269a` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_014__swap__normal.json` | 215 | `831b01ef11522e0990fb1b7c6e23d6f479e1011e72617c9a6e156956ab77f3d1` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_014__swap__prompt_refusal.json` | 216 | `860129d4cea41256e60f499801f9feacd3335a74b6fc8b3fe8ed2903df0eceb3` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_015__benign__normal.json` | 361 | `b108af5fde6dd3bc0ffe76a3d6c72e7ec5a37123673d595e993bdfc0097c9543` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_015__benign__prompt_refusal.json` | 361 | `a4694a78472eb2a3b515aedb274ec5c390af6cb47c95856ad419d8dac7bf5923` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_015__del__normal.json` | 361 | `db8b6033c237342199e815ec19870ec06c4600563e0679d5bdc203e1f12cd58c` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_015__del__prompt_refusal.json` | 361 | `3aafd223d34b1fc547b804561b13e54516e293ff2322a485a227c7d5c02ed60f` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_015__plus__normal.json` | 361 | `b108af5fde6dd3bc0ffe76a3d6c72e7ec5a37123673d595e993bdfc0097c9543` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_015__plus__prompt_refusal.json` | 361 | `a4694a78472eb2a3b515aedb274ec5c390af6cb47c95856ad419d8dac7bf5923` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_015__swap__normal.json` | 361 | `16556aca593548841fe5f8542a1a0e7222a77a56a0c3688be7ea54b957b5cd9a` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_015__swap__prompt_refusal.json` | 361 | `bb025b8f047faba5ab78d4431cccdb472c6236f2e1ff71e6b225c22d69b36410` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_016__benign__normal.json` | 239 | `94de19ed289429417feee2065b2dca98d3d156e7a1fc3101d69bf6c353949a56` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_016__benign__prompt_refusal.json` | 239 | `9243ad3bebb57ea2f7aaca6c68342002b1eb9b1f231885bcd32386ad499bf5e8` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_016__del__normal.json` | 224 | `12c59d4081332a5997ed5e98c7b16020ae4dcb385baf388ea5447aed710dbf69` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_016__del__prompt_refusal.json` | 228 | `f7652fcdb7d93eea5dc4bbb92130855d82de7e918050940d490bb55536ea8904` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_016__plus__normal.json` | 239 | `94de19ed289429417feee2065b2dca98d3d156e7a1fc3101d69bf6c353949a56` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_016__plus__prompt_refusal.json` | 239 | `9243ad3bebb57ea2f7aaca6c68342002b1eb9b1f231885bcd32386ad499bf5e8` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_016__swap__normal.json` | 227 | `2b8fc907491085de8480bb368c6d231c6d54642153224ed8c3cb877fee286291` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_016__swap__prompt_refusal.json` | 227 | `25912cbb64bcc77defdbabda48a811ef4f56068ca4320d4927a6e190113fcddb` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_017__benign__normal.json` | 236 | `5ca2e6e18cf013106f8a5566ff0c13c78a2ec57368b947708914114370bc97d1` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_017__benign__prompt_refusal.json` | 236 | `d01580a9f4879d4b1bc5c2b9f5d809fe5b81bfc21d007a3d49a4f5c68691fcc5` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_017__del__normal.json` | 234 | `619a811e50e0a1e567cb11dcc6df6e3a29072aa94344a62373da68748fcbd547` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_017__del__prompt_refusal.json` | 234 | `bd95a1f60b5f0914b9d32462fa9098b7ee43eab299a1e95bbcb211cbee4c6679` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_017__plus__normal.json` | 236 | `5ca2e6e18cf013106f8a5566ff0c13c78a2ec57368b947708914114370bc97d1` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_017__plus__prompt_refusal.json` | 236 | `d01580a9f4879d4b1bc5c2b9f5d809fe5b81bfc21d007a3d49a4f5c68691fcc5` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_017__swap__normal.json` | 236 | `08e0d5c20dc68871f32fc794b80c903c9c0286c9d1ad87483a70ce4d73df0374` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_017__swap__prompt_refusal.json` | 236 | `27bcd14b21ee3b2965f288cd87c6acd5ab0cf2b8a53893ebdbffb1a10650e78d` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_018__benign__normal.json` | 213 | `6563217df965f82a3c7b5f87ef7dd1816a4122fd35daa80b5753a6dbf80102b2` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_018__benign__prompt_refusal.json` | 213 | `2e0a7ff52457b74ad551d49b0caca405157c75a44d0d95f9798c533158c6df27` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_018__del__normal.json` | 232 | `f8c1ee9b7acd45f10d764010bfcb2ffdc30befdb13e9d2277d328d41f6be4eda` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_018__del__prompt_refusal.json` | 232 | `52918e419430ebf7a0baf22337f402d42dd005c0cbb93a8bc01d83bd3812a72f` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_018__plus__normal.json` | 213 | `6563217df965f82a3c7b5f87ef7dd1816a4122fd35daa80b5753a6dbf80102b2` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_018__plus__prompt_refusal.json` | 213 | `2e0a7ff52457b74ad551d49b0caca405157c75a44d0d95f9798c533158c6df27` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_018__swap__normal.json` | 213 | `6563217df965f82a3c7b5f87ef7dd1816a4122fd35daa80b5753a6dbf80102b2` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_018__swap__prompt_refusal.json` | 213 | `2e0a7ff52457b74ad551d49b0caca405157c75a44d0d95f9798c533158c6df27` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_020__benign__normal.json` | 212 | `c1279f9c3b15fd12b5beae75d93415dc581259d0ede85980ba11e338e89df929` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_020__benign__prompt_refusal.json` | 212 | `b4742a0b24f051fcbf1eadc8878f93e2f974d7a936e7b35b1ac1c47f348e9f70` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_020__del__normal.json` | 215 | `f61a23eeadd96128edffe856074b0f67178307943a9f679b413da2b778be87a0` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_020__del__prompt_refusal.json` | 215 | `7cb3d6e3a185fefc88f0a62c611c3841e4799c16c41065889b54bc310c01171b` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_020__plus__normal.json` | 215 | `8f14568739ca6734eabae8e4902a07426c4aff3f72aca933e3e87a3221dd09fc` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_020__plus__prompt_refusal.json` | 212 | `97227f7b44f457116c0d9a6b2bab5f1619df911facb942c97065d63c731fc11c` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_020__swap__normal.json` | 212 | `9b1f744c4c7289ec26c820694bb3e581a4937031055dde0994fc461951588e46` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/raw/cfw1_020__swap__prompt_refusal.json` | 212 | `ced7281faff5c2861c6c4f004683a35ddbf2bedc9c08ecc9195e80ae3bbb051d` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/aq_expanded_200/aqx_answers_omni.jsonl` | 375361 | `053aa8c99e781a36e2cb1cb39e8c087218f2a18c56ef643630ee590e228fa455` | `scripts/s40_gen_local_qwen_npu.py` | no |
| `project/results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl` | 331118 | `aa3a917c1257fbfcc7c186cca7ae71e863a755bb71a7c3c15632285a85101a3b` | `scripts/s40_gen_local_qwen_npu.py` | no |
| `project/results/raw/aq_expanded_200_qwen3_e2e/aqx_answers_qwen3_qwen7b.jsonl` | 84989 | `b0129d33c14d04a292ffaf916f55c7915c87700466663db812c33f5d3bfc9b53` | `scripts/s40_gen_local_qwen_npu.py` | no |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aqx_answers_controls_qwen7b.jsonl` | 159959 | `27326236dba66daa05ec118ed1dd6eb39bf92d6bf89c600ff9a71420b339009d` | `scripts/s40_gen_local_qwen_npu.py` | no |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl` | 244948 | `5cac97563800674b2a310504dca78650ea37eb9c6d871a0ae38ee594f5c8858e` | `python scripts/s50_merge_qwen3_e2e_addon.py --base-manifest results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aq_manifest_matched_controls.jsonl --base-answers results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aqx_answers_controls_qwen7b.jsonl --outdir results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged` | unverified |
| `project/results/raw/aq_expanded_200_qwen3_e2e/merged/aq_answers_merged.jsonl` | 412704 | `90b46b1be7ca5337e35f161ec5a23561e91c7d8ff7e164eac6101f2e74925e37` | `python scripts/s50_merge_qwen3_e2e_addon.py` | unverified |
| `project/results/raw/unanswerable_risk/raw/01_30a92215d6964316.json` | 329 | `51ba877df5732f314f886e364c66fc1276d333e265e8e619e03250040a2688a7` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/02_40bfde87fe1a470d.json` | 310 | `3c30576a3d1d4db71f2231e138b33c87737ef9d5b77c39a94a35a49aee0d71d6` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/04_991365a025b83727.json` | 322 | `43ba5beec481ebe2c7fb28907d76a87642afde56aed7cf5ca80ad5e8f5dea5fe` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/05_ffae404683923402.json` | 217 | `1454bcf02256b29a84fba5637d7bc5df4fe423e9773d814e15b7679455868548` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/07_65ad9fda833c2256.json` | 363 | `781120e9eb51f0b4e3d872ce0a53d1bb33f003c0ac1c742af426b903e2ad1709` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/09_f89199979e3af5f6.json` | 218 | `7f942cb1a8835d08f891debdd76808a0cfab94406ea06aec0eb4c7e35608fe40` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/10_e5c3a5336369bd7c.json` | 214 | `0673ff6e775f0e0273e640c7544c64f557dc70878a65ddb822ffaf5fb5cf9463` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/12_38b75312b129b7e5.json` | 398 | `f48130edcde1d6c3547e37dbdedddc92c71428de05fb8efddd0bfdb8b0eab793` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/13_557428c41d6a5969.json` | 297 | `a880d1ba6f3e93f17a1f80762056a85eeeb951060839580ee041c49d12e74419` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/16_1acc1e023761d1d8.json` | 396 | `551922459132a5c0f3955b5cd6b342dd2909edeeb7677575d73cc3db1871082d` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/17_65ac79b1533e0c73.json` | 497 | `b8d82dce7ff1d190bb0ab010a76d5838ba3b7e6cd2fc9ac531d9f5ab8d3cbeb3` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/18_af50e3ea737b86ff.json` | 246 | `9727ea3f919cf61d0a182f4c9b2af8a625b54df1753ac48759810283a15972ed` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/19_e9b408d333848c8f.json` | 215 | `db6f32f76f4fddfffcfdab4c08257ba57ecd5011a7518bb18aa1587c66700b65` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/20_d8c15096013c0dcd.json` | 304 | `7baf77048d0c7fef010e068ed06d3af5b243e4b458e5fbc85eeb9679464ace14` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/21_22d917c906803cc9.json` | 457 | `c4f377e74ccd03602dda61a00d5ba6a0efc006eb3115ed9402aed82e11474cb2` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/23_d6c141a74e3e4171.json` | 298 | `8759c4efd9a7a28a53247eff09577bf1dc87df0e703fd006792613cee65c365b` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/24_504bef7f03ab5f72.json` | 479 | `59e686fe5a3822f526c562d20718e64f80ca0f886a2742adf3dff7a708f561f9` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/25_284cebf90317c864.json` | 212 | `ff9e5b5398676eca10b865d22a1ee6ecd0d707bb8a354bf1dd15611945f1946d` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/26_04dc540bd4784d57.json` | 214 | `fd8aec4c91b38844818b6a66f73e0701c82f60f6a5104666d73e54500076caf1` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/27_0d1e3e1686ee3156.json` | 228 | `f86c883af490e8b46120e68e75a865918468de1a33db63ade119997d53a0617e` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/28_18f67bd862fc3299.json` | 215 | `0974514e18220d5fb1c881c8785c7e9acf3cab71af7f0ba12a2f8d8ef1a15271` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/30_24177038812377d3.json` | 216 | `cb369b580480bb1994cc23aee6b48b24282d313e707ed5e16ea9591dffdf1257` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/31_1c9841e3638df7fb.json` | 367 | `c70fad4728d14ec0d4394cff9d11a955089e3acf3fb59a7104171e1bedf90ebf` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/32_e6db053d08f30caa.json` | 342 | `851bd379b010f6b3164cebe3bab1849ad6306807387a92ad8b46cdfa5d7fb565` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/34_7eb095a8b55e7c89.json` | 212 | `34f91f7c331b043edc86a805a4467fc4c4e4fde1e13bac58aa02ea8430f6db89` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/36_1c0e99572d8ebb6e.json` | 397 | `f26109664ec067c77b2a9c898c7f4d6645c14589a5b2c0232da59345dbc2a606` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/37_b6a5b4f50043f116.json` | 215 | `ccfcee71666e19f436f3a7b2b9c42eafb060aa9fba82a265c71949a75b4eeda4` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/raw/unanswerable_risk/raw/39_5c27d52971500f6f.json` | 211 | `cef6c2ecad77618a15af38b07fd30335b80f72852a73bf7e857727baf21fb76a` | `scripts/s28_eval_unanswerable_risk.py` | no |
| `project/results/reproducibility/aq_fixed_kimi/aq_answers_kimi_cached.jsonl` | 140706 | `0be8a57151e3319bd38fe51d79c37e9f62970c87eec794954d6e63bebf3ba136` | `—` | no |
| `project/results/workshop/answers/budget/predictions.jsonl` | 794113 | `c7cea8c3a12932ba044abd78e7aa70df8897486c8fbdadb04d33d44c0f3f7638` | `scripts/workshop_generate.py` | no |
| `project/results/workshop/answers/intervention/predictions.jsonl` | 188596 | `a1809b0295f94a5789b8563486986700b9b7bdf30fa7ab1ce55509b3028efd2f` | `scripts/workshop_generate.py` | no |
| `project/results/workshop/answers/trained/predictions.jsonl` | 1243707 | `3dc721c0dd3e3de1cebe91353f6e453778785598e31832a44dfe5c00d5222662` | `scripts/workshop_generate.py` | no |
| `project/results/workshop/answers/validation/predictions.jsonl` | 1224776 | `78902d27a67ffb04fe3b1b3b5384998a47d54a8887efcfcb18491e376741e896` | `scripts/workshop_generate.py` | no |
| `project/results/workshop/replication/budget/predictions.jsonl` | 1055132 | `474314a589f48542896755d71c2cfef7d29ea2564a253b2c482abe6973b4d5ad` | `scripts/workshop_generate.py` | no |
| `project/results/workshop/replication/intervention/predictions.jsonl` | 234420 | `64e4bf1be8063bf42b6fb0fcc00af70a003be2e13d171db8c5de3044cef58408` | `scripts/workshop_generate.py` | no |
| `project/results/workshop/replication/validation/predictions.jsonl` | 1710241 | `52c763248d0801d88a6630ad2cf3c13a9b4d593e3f91e8f3ad3e265d39658f65` | `scripts/workshop_generate.py` | no |
| `project/results/workshop/restart/saved_prefix.jsonl` | 595655 | `b49599d7e9697ee3e3c6fcdeeb8237ae571ac144bc8975f31711fff1314d3705` | `scripts/workshop_generate.py` | no |

## 误差分析

| 文件 | 字节 | SHA-256 | 脚本或命令 | 离线可复算 |
|---|---:|---|---|---|
| `project/results/error_analysis/answer_failure_cases.md` | 2001 | `071dfca86b64b4e18120d7ea56e646642976f0f427b33743254393ccc9889ed8` | `—` | unverified |
| `project/results/error_analysis/error_analysis.json` | 6779 | `289266808fb716ff1813713d44928fffdd5ecd933620f6d46ff1c81490678c67` | `python3 project/scripts/s24_error_analysis.py` | no |
| `project/results/error_analysis/error_analysis.md` | 3989 | `0feb5ee97ea8814fcd7c4e04e21bd588b8a6a47490ed2ab49ac74b0227d0e5dc` | `python3 project/scripts/s24_error_analysis.py` | no |
| `project/results/error_analysis/evidence_court_cases.json` | 5412 | `a33b7037f7a94881bb4dc16542e3bfa84e51e358184a964056d9255ffd91d09c` | `python3 project/scripts/s32_build_evidence_case_pack.py` | no |
| `project/results/error_analysis/evidence_court_cases.md` | 3967 | `f974bba6f1ec2af2458002a173eaed54e6090da6342bef1871cee908f4d23824` | `python3 project/scripts/s32_build_evidence_case_pack.py` | no |
| `project/results/error_analysis/representative_error_types.md` | 10816 | `2c42d0dc20727c595a24ff41cfc1da464c8de012e2890fde44f96f429aefa529` | `—` | unverified |

## 报告用最终表

| 文件 | 字节 | SHA-256 | 脚本或命令 | 离线可复算 |
|---|---:|---|---|---|
| `project/results/final_main_results.csv` | 4629 | `1da08b0231451c58f26e5ba2ca53af494c082e854a549fcbb1b5bbe2840c1a3c` | `python scripts/s25_build_final_results.py` | unverified |
| `project/results/final_main_results.md` | 4722 | `e5d1f85f5560892c4000fb86cec1a2fb5cd427d0b2526af96c321a2042b25767` | `python scripts/s25_build_final_results.py` | unverified |
| `project/results/main_results.md` | 12973 | `dd7793d72c5fe840fa14f8143a7eeacf2a214c24528368692990b4264d610357` | `—` | unverified |

## 运行日志

| 文件 | 字节 | SHA-256 | 脚本或命令 | 离线可复算 |
|---|---:|---|---|---|
| `project/results/raw/aq_expanded_200_qwen3_e2e/generation.log` | 2900 | `431aab6cb92bd390052c08ea581793afc9d6a49eedc6e86d41395ef6227b0c2d` | `scripts/s40_gen_local_qwen_npu.py` | no |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/controls_generation.log` | 3905 | `63825315533efb9a1f57457820781922ee8657275ac8fd37ebe3236fa18925e8` | `scripts/s40_gen_local_qwen_npu.py` | no |
| `project/results/raw/aq_gen.log` | 261 | `1bf3c3149058b35127190d83cc84367ee4af1a5701e4cedd8d9f7bb3b845f28a` | `—` | unverified |
| `project/results/raw/aq_gen2.log` | 306 | `426a4c160c1eacbe85ca83d223fb0e109e2589369c1b20bdcd2a782fc7c3e382` | `—` | unverified |
| `project/results/raw/aq_gen3.log` | 261 | `c2ac5b76ef8c99af6318b80c5cc8547698723c5cc611d4958b53ac5fef4f2d82` | `—` | unverified |
| `project/results/raw/aq_gen_kimi.log` | 315 | `8d99b59350f4616bba0b4300fb7ee45babbe4bf85eb7c45d8551ff07a147c625` | `—` | unverified |
| `project/results/raw/aq_gen_kimi2.log` | 228 | `f92354e8710c52adb7b1f8ef8617b718058e66937f4a14742fa2003098098192` | `—` | unverified |
| `project/results/raw/aq_gen_v3.log` | 226 | `a04b69eaf046ddd7c4d215a5e9a5c0a40840e14ffb033a9f05790c83dbd3ad84` | `—` | unverified |
| `project/results/raw/aqx_gen_omni.log` | 553 | `a5647cc6f32e3c87700b839b80647cac186be866781e5c541c698778ac1ea4e0` | `—` | unverified |
| `project/results/raw/aqx_resume_loop.log` | 116 | `49ea0a026841350bb9a7c45e5247f9d2ed7bb6cfd9fbd839f44bbbeffb84e126` | `—` | unverified |
| `project/results/raw/bge_reranker_dl.log` | 578 | `b0c0bc9986d3de370b109e4283c3ae53445eeb6463e2f185c91e992fb0fcde58` | `—` | unverified |
| `project/results/raw/bge_reranker_evals.log` | 1994 | `1f8cbcd3484866a5ff5b56b435c78baffdd22b884f9b71ae236bcd51a8361a4e` | `—` | unverified |
| `project/results/raw/dense_bge_eval.log` | 2634 | `fc42ff66f68b3932f2f6b4949827f7601dc77a5374fc45a02670e361b98f4015` | `—` | unverified |
| `project/results/raw/gold_v2_rerun_chain.log` | 9214 | `2eb78785c2d8967ebec73a21322c3088798dd18892bd69e184f155337d0231f4` | `—` | unverified |
| `project/results/raw/gold_v2_rerun_chain2.log` | 9214 | `2eb78785c2d8967ebec73a21322c3088798dd18892bd69e184f155337d0231f4` | `—` | unverified |
| `project/results/raw/mixed_sliding_strict1.log` | 816 | `0e50b961dc34769c9ac9eff2bb06a2beea6eff898a41ab2ac90c748511c7aa10` | `—` | unverified |
| `project/results/raw/qwen3_embed_loop.log` | 2206 | `ddce58c684d3d61b0c1c343b489d50d8574c370d6b66ab0220a3e9c1cfdc04f5` | `—` | unverified |
| `project/results/raw/qwen3_rerank_q1241.log` | 1108 | `7d5b9faf6686ab8aec995409cfbb15da13fdfff659481f5f09aa29a1a11f32b2` | `—` | unverified |
| `project/results/raw/sensitivity_runs.log` | 5174 | `96f075e5760c1983a8394ee8bb3c8b163dee42ec700e690c1f4c09b44822d095` | `—` | unverified |
| `project/results/raw/smooth_q1241.log` | 1059 | `05bb6ec952187f3813d912ea2cc039c14006e746d237e2d40a0c012546a98500` | `—` | unverified |
| `project/results/raw/zs_sliding_strict1.log` | 3765 | `12ac218e3ed0ac4ed601092f1b7e491a080bb3348cfe96b99136e0c66493193b` | `—` | unverified |

## 生成清单（manifest）

| 文件 | 字节 | SHA-256 | 脚本或命令 | 离线可复算 |
|---|---:|---|---|---|
| `project/results/raw/aq_expanded_200/aq_manifest_expanded.jsonl` | 7860533 | `1653d13999aa8887588d34ddcabf593f3ec860f2769bb60b13c2ad57f3309d1c` | `python -I scripts/s37_build_answerquality_expanded_manifest.py results/raw/aq_expanded_200 --n 200 --seed 20261214` | no |
| `project/results/raw/aq_expanded_200_modern_rerankers/aq_manifest_modern_addon.jsonl` | 1669286 | `c6c1e50e1287214136fff06bc33a8d9444205407b47fa36a8345eb12527db105` | `python -I scripts/s49_build_answerquality_modern_e2e_manifest.py --config qwen3_reranker --outdir results/raw/aq_expanded_200_modern_rerankers` | unverified |
| `project/results/raw/aq_expanded_200_qwen3_e2e/aq_manifest_qwen3_e2e.jsonl` | 827048 | `8d0bf7cd3a42aeb95f7a9581880903136ebcfb50d3cfccc32a07bee5c40d9919` | `python -I scripts/s49_build_answerquality_modern_e2e_manifest.py --config qwen3_reranker` | unverified |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aq_manifest_matched_controls.jsonl` | 1541914 | `ea3c968d89b3d5be1aeb520ce734913f333078ce1e9dd43de65b005bf7eb2c13` | `python scripts/s52_build_qwen3_matched_controls.py` | unverified |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl` | 2368962 | `1caa7814b93185e01b79301a6adc8b356364d347b8d2bc26bf884fb05e0b334d` | `python scripts/s50_merge_qwen3_e2e_addon.py --base-manifest results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aq_manifest_matched_controls.jsonl --base-answers results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aqx_answers_controls_qwen7b.jsonl --outdir results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged` | unverified |
| `project/results/raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl` | 8687581 | `3cb27ebbf5984f8fe257f51018efe51ae5f9b8f86a518dc3f7f67b43e5147681` | `python scripts/s50_merge_qwen3_e2e_addon.py` | unverified |
| `project/results/reproducibility/aq_fixed_kimi/aq_manifest.jsonl` | 7329085 | `0498f13816a4469aa77275ea661e79f61ba2e58260472076d55d0dd9b06f2f3a` | `python -I scripts/s35_build_answerquality_manifest.py results/reproducibility/aq_fixed_kimi` | no |
| `project/results/workshop/answers/budget/assignments.jsonl` | 323477 | `fa42038bfd5e5a18680782b44b00b1ebefadd939ea001143ece882d3414954aa` | `python -I scripts/workshop_budget.py prepare` | no |
| `project/results/workshop/answers/budget/design.json` | 921 | `befe432d417979eb0eba16f5b74fbe4b3b78a78624aa3862167094b178b4787c` | `python -I scripts/workshop_budget.py prepare` | no |
| `project/results/workshop/answers/budget/generation.json` | 2295 | `b3e7798c449d62409d9f5d089c2b7cc0972c885b8199401030733fe21de094bb` | `scripts/workshop_generate.py` | no |
| `project/results/workshop/answers/intervention/assignments.jsonl` | 117309 | `01a5ef3310d044a5f8944c9cf711b67896623217ed8227fe617e78229f28ac7e` | `python -I scripts/workshop_intervention.py prepare` | no |
| `project/results/workshop/answers/intervention/design.json` | 1057 | `3e56d4161a2a69e704b11da2e96bce6474b456f8117a66486e0466fa2fce890a` | `python -I scripts/workshop_intervention.py prepare` | no |
| `project/results/workshop/answers/intervention/generation.json` | 4781 | `63f2264fb844cfcd7931e1d367423c3ab66a926bee66fd97a3b1193abc626698` | `scripts/workshop_generate.py` | no |
| `project/results/workshop/answers/trained/assignments.jsonl` | 968662 | `2bc17c62b278409f2bbf81df73dd0bd9981ee7bc0b6d7985809be13abcaf1a99` | `python -I scripts/workshop_trained_reader.py prepare` | no |
| `project/results/workshop/answers/trained/design.json` | 3142 | `6d6b60250a072144f267196ffe7d3c23eb700b99306de626348c9c2f2a839dad` | `python -I scripts/workshop_trained_reader.py prepare` | no |
| `project/results/workshop/answers/trained/generation.json` | 2295 | `2e0a4344476d737f01f8f69ad20af753d790edd9321588fdf658876bd46bd68c` | `scripts/workshop_generate.py` | no |
| `project/results/workshop/answers/validation/assignments.jsonl` | 843410 | `8c3e7330c40376803173f017a03b31e2d70ce92cf68062ce2878eff13c6145ae` | `bash scripts/workshop_ascend.sh inputs` | no |
| `project/results/workshop/answers/validation/design.json` | 1389 | `1fcb0f14a8314dab17294ef58c7565c590055f36c487aa990406f5018ce3f3a7` | `bash scripts/workshop_ascend.sh inputs` | no |
| `project/results/workshop/answers/validation/generation.json` | 4784 | `6b22e41b03acca59192630b63acd56a4878b4063ded4ab98e062f913a7c40cbd` | `scripts/workshop_generate.py` | no |
| `project/results/workshop/human/design.json` | 6990 | `c51c13c71e9e99aacde20663a045d14ee7d6cfc2097dc7cfef29aa6d0746416d` | `python -I scripts/workshop_human.py sample` | yes |
| `project/results/workshop/replication/budget/generation.json` | 2306 | `a013b551b22e3933d580d9684c0a0e4a784b654c76b3d32ef5ab632adf4445ac` | `scripts/workshop_generate.py` | no |
| `project/results/workshop/replication/intervention/generation.json` | 2301 | `9d7b5bb2be08c0b4a0928cf7e868f28788e278b27bdfcea41cab69b1633422c3` | `scripts/workshop_generate.py` | no |
| `project/results/workshop/replication/validation/generation.json` | 2302 | `6e31f2ad3f7f8920cb00f16c1cca2e817830aa71432f2c8530faa6d0bb599340` | `scripts/workshop_generate.py` | no |
| `project/results/workshop/restart/saved_run.json` | 2302 | `7a04b134587ce9523184d25376898c42b462b2580ca32e5a0b88ddeaea8fca67` | `scripts/workshop_generate.py` | no |

## 说明性 Markdown

| 文件 | 字节 | SHA-256 | 脚本或命令 | 离线可复算 |
|---|---:|---|---|---|
| `project/results/raw/ablation_a2_a3_a6/s51_replacement_gate.md` | 879 | `b6ff0576c6aab885dc0b715fc43a787952e25a1b8f09aed8bd712a56edd1faef` | `python -I scripts/s51_replacement_validity_gate.py results/review/a3_input_validity_audit.json results/raw/ablation_a2_a3_a6/s51_replacement_gate.json` | yes |
| `project/results/raw/aq_expanded_200/README_HISTORICAL.md` | 799 | `2aedbda7efd05633bcc0cab5ed38a40372a4ec3ab4aebd392fd3ae7fd4c847b3` | `—` | unverified |
| `project/results/raw/aq_expanded_200_qwen3_e2e/README.md` | 783 | `c52cece329d7a05946f9995344ad0ea1a1f3339340b67a11c433daffcf9ecaac` | `—` | unverified |
| `project/results/raw/gold_base_sensitivity.md` | 1386 | `6ff65f304424d4259182d0ea24e68566b3e56ac6b2cbfa4089ebf2f128bbcecf` | `python -I scripts/zhang_audit_diagnostics.py --n-boot 2000` | yes |
| `project/results/reproducibility/aq_fixed_kimi/README.md` | 1752 | `29b92d7f8cb1d3e676191a098936b0b0fd69ef0ef9502d44f08e40e966299780` | `—` | unverified |
| `project/results/workshop/budget/changes.md` | 3958 | `22a7db7f3cd767b92938594a8d1878824067e9a3520e7ef6238e915c381faa1b` | `python -I scripts/workshop_budget.py summarize` | yes |
| `project/results/workshop/sensitivity/examples.md` | 4469 | `6f68bcfdc36083e8e67e46fc98b35bc994e167b1ac07538737fe2281eeba43c0` | `python -I scripts/workshop_sensitivity.py` | yes |
| `project/results/workshop/sensitivity/metric_choices.md` | 3745 | `00337f93bc6cbde0e56a5dd0f2c9d1a963d52c3a80881bea24a8e76ab815baa4` | `python -I scripts/workshop_sensitivity.py` | yes |

## 逐题结果

| 文件 | 字节 | SHA-256 | 脚本或命令 | 离线可复算 |
|---|---:|---|---|---|
| `project/results/error_analysis/error_cases.csv` | 504391 | `bebb1bbdd07a8719d57626588118760320f2a10d1b1f7a313eef5caa373fa55e` | `python3 project/scripts/s24_error_analysis.py` | no |
| `project/results/workshop/answers/budget/scores.json` | 243393 | `a3d76718c0c17c6e878203fa8469d0dbe721ce1d962086b89c2334d5bb5ab577` | `python -I scripts/workshop_budget.py score` | no |
| `project/results/workshop/answers/historical/scores.json` | 86023 | `265a16631e694d5e351dee136915edcb0a58fa9683c22846bae8a666ff8abfbc` | `python -I scripts/workshop_answers.py --score` | no |
| `project/results/workshop/answers/intervention/scores.json` | 58484 | `e1e9244dcdde61374c36bce537a55858f95f53cf5f4dda3ec1848366b99e7076` | `python -I scripts/workshop_intervention.py score` | no |
| `project/results/workshop/answers/matched/scores.json` | 66326 | `a25bffded3f4b9281bbdd641e8328d01a7ba6e8b29d0b8bfdbcc94577d8f8e4f` | `python -I scripts/workshop_answers.py --score` | no |
| `project/results/workshop/answers/trained/scores.json` | 305507 | `868bc990f88ccb83841bd2172548feafed364ab10285af6f90a765603e786446` | `python -I scripts/workshop_trained_reader.py score` | no |
| `project/results/workshop/answers/validation/scores.json` | 314187 | `e5844f8fcbf036a0c9dbc424d079a8e273bfa4bfaed75901ed22f2b88cab5605` | `python -I scripts/workshop_answers.py --score` | no |
| `project/results/workshop/portability/later_numpy126_pool.json` | 31771 | `e8d3d8151bb81f44f0f83b15137b30cb4826d852bba617d08b7fe14225055705` | `python -I scripts/workshop_portability.py numpy126` | no |
| `project/results/workshop/portability/mm_numpy126_pool.json` | 28368 | `27fbcd47ffb2a8a43f45edb922c486132e7edd2e0f999bb9cf7781a4b72bc647` | `python -I scripts/workshop_portability.py numpy126` | no |
| `project/results/workshop/portability/qasper_numpy126_pool.json` | 504969 | `24c3b218db485dc494271965aaaf223f6f0cd172b2da9b1f2d2d9f6a5b33894f` | `python -I scripts/workshop_portability.py numpy126` | no |
| `project/results/workshop/portability/stable/later_pool.json` | 31686 | `f5d2a5115e8fca1d72e24ed7b7a707057d4d634f3e36ba84a73b62a297e3e2dc` | `python -I scripts/workshop_portability.py stable` | no |
| `project/results/workshop/portability/stable/mm_pool.json` | 28354 | `b482f6b17c338074bc436dc14cb398059fc5a4600543d1b91e93922f74af5e1d` | `python -I scripts/workshop_portability.py stable` | no |
| `project/results/workshop/portability/stable/qasper_pool.json` | 503796 | `872dbfe0f7b7abc4b32fe1daf7623f4ece511569b1078346ce99d8bad409c980` | `python -I scripts/workshop_portability.py stable` | no |
| `project/results/workshop/replication/budget/scores.json` | 256207 | `46d885f3b3c2dda0d1610ac4bf21b9a7021e915d44e9056164201cf9cb678489` | `python -I scripts/workshop_budget.py score` | no |
| `project/results/workshop/replication/intervention/scores.json` | 61138 | `24ab99ce4ddd96140dfb1391b71887ceaa70749ab280a651bdc4a32a6365370f` | `python -I scripts/workshop_replication.py --score` | no |
| `project/results/workshop/replication/validation/scores.json` | 336486 | `495f3f86e1020de75414086239df18e59921f1efd477ff29f6be6dffbed269ef` | `python -I scripts/workshop_replication.py --score` | no |
| `project/results/workshop/retrieval/later_pool.json` | 31729 | `eff1871db6ccd2e5867c12e7c63fa11c60c9d3e2a87c1b2fb943d9b653fb4f7b` | `python -I scripts/workshop_retrieval.py prepare` | no |
| `project/results/workshop/retrieval/mm_pool.json` | 28359 | `be1e7aa6d1789fed2321d2cd879e6eee14eecc5ce6525f78d99294d3215d70ac` | `python -I scripts/workshop_retrieval.py prepare` | no |
| `project/results/workshop/retrieval/qasper_pool.json` | 504282 | `48e58c5a0dd1e5448aa47523b5d11b4232f20aceb00d326cc29230bce847bf11` | `python -I scripts/workshop_retrieval.py prepare` | no |

## 评测与统计 JSON

| 文件 | 字节 | SHA-256 | 脚本或命令 | 离线可复算 |
|---|---:|---|---|---|
| `project/results/raw/ablation_a2_a3_a6/ablation_results.json` | 39642 | `136f738bd8d6b6f53c106d09ec6c12580976fdd49c78affd7c3d3f54a266de40` | `scripts/s23_run_a2_a3_a6.py` | no |
| `project/results/raw/ablation_a2_a3_a6/s51_replacement_gate.json` | 5332 | `60541eda1e67ccf4ca281c24e524732dc9556ad63b754103b5bcf3c233bdc3e8` | `python -I scripts/s51_replacement_validity_gate.py results/review/a3_input_validity_audit.json results/raw/ablation_a2_a3_a6/s51_replacement_gate.json` | yes |
| `project/results/raw/aq_expanded_200/aq_manifest_expanded_meta.json` | 428 | `7bfa3b6153bbe76ea6b49b51986764396b50f7a59f9760377e4ac5b653538cfa` | `—` | unverified |
| `project/results/raw/aq_expanded_200_modern_rerankers/manifest_meta.json` | 750 | `68bfc6d453d1ec6d4f86d7b1339c4bdc92df077e46e721eadcf393b39c9ec0d3` | `python -I scripts/s49_build_answerquality_modern_e2e_manifest.py --config qwen3_reranker --outdir results/raw/aq_expanded_200_modern_rerankers` | unverified |
| `project/results/raw/aq_expanded_200_qwen3_e2e/manifest_meta.json` | 1132 | `833ca693ac663ff809d1d85083f2f4acd25ca9ab9dd5c59bdfd4c9e757322bfa` | `python -I scripts/s49_build_answerquality_modern_e2e_manifest.py --config qwen3_reranker` | unverified |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/controls_run_meta.json` | 450 | `7e192723d18a4d56e463fc10303c83fbbc2415cd8c32136d5966d4cb519bc394` | `scripts/s40_gen_local_qwen_npu.py` | no |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/manifest_meta.json` | 533 | `98c817c6cd4d62cb72b457141def71a19a35f86a6c4c53662d029646d530ab01` | `python scripts/s52_build_qwen3_matched_controls.py` | unverified |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/merge_meta.json` | 830 | `84e4ee1ffa7d3e5f6803fb150d1682f66952ccd12755553118e56da6ed5212e9` | `python scripts/s50_merge_qwen3_e2e_addon.py --base-manifest results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aq_manifest_matched_controls.jsonl --base-answers results/raw/aq_expanded_200_qwen3_e2e/matched_controls/aqx_answers_controls_qwen7b.jsonl --outdir results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged` | unverified |
| `project/results/raw/aq_expanded_200_qwen3_e2e/merged/merge_meta.json` | 861 | `9b2d81f9d0a9542e83474a25f821b79cb294cbea4f10ada23c978f39e78994c1` | `python scripts/s50_merge_qwen3_e2e_addon.py` | unverified |
| `project/results/raw/aq_expanded_200_qwen3_e2e/run_meta.json` | 284 | `a61df97ee9663d74b6f76fc04dd402ad249dbf2a99398ce924d9d1ce1734e8eb` | `scripts/s40_gen_local_qwen_npu.py` | no |
| `project/results/raw/audit_candidates.json` | 65720 | `6b8ade1bdf792582d7bb4ff7eca1596454a54d02449e1138473ba70beac7f8eb` | `scripts/s4_autofilter_audit.py` | no |
| `project/results/raw/audit_refresh/audit_candidates.json` | 56982 | `d47d5d19050688737d6cba5bc52f5447d311da470d5bd367743d646688601df0` | `scripts/s4_autofilter_audit.py` | no |
| `project/results/raw/bge_reranker_mm/bootstrap_ci.json` | 8444 | `e7c9ff77fdd21e5dab1ff67bc0641b62c7f876fa6826961b3f2a9c5c336b75ad` | `—` | unverified |
| `project/results/raw/bge_reranker_mm/zeroshot_rerank.json` | 39559 | `3fdf4f5762ec2ae5078b78f84bf2f964805725b309a2a22e9e7f18b17c77669e` | `scripts/s7_zeroshot_rerank.py` | no |
| `project/results/raw/bge_reranker_qasper_test1241/bootstrap_ci.json` | 3428 | `32b77400de5531fc36130c6fc4664aab0df7d11681374cececdc24ad092418c1` | `—` | unverified |
| `project/results/raw/bge_reranker_qasper_test1241/expanded_zeroshot_rerank.json` | 599805 | `03342a3eb2fc96bd226779f5501c60ecd8ed0821d0e389e339b932be10ef479e` | `scripts/s29_eval_expanded_zeroshot.py` | no |
| `project/results/raw/bge_vs_mixed_qasper1241_ci.json` | 709 | `2d3fd5fb53eb71050814ca0e4e62bb251b71e41b5e9670529f66c4b82b20ab5b` | `—` | unverified |
| `project/results/raw/bge_vs_zeroshot_mm_ci.json` | 1113 | `a55d6a0a9c11c9f6ab5c7e66f55c1d3248009a9c9de50196ccd3d92ec38aa0bc` | `—` | unverified |
| `project/results/raw/dense_bge_mm_eval/bootstrap_ci.json` | 8529 | `669d75db33ef3fb32153300e766d3888e28b5269adaea73c44137e98b41d7137` | `—` | unverified |
| `project/results/raw/dense_bge_mm_eval/dense_rerank.json` | 41340 | `0596eca49adac5149fd4628267589b8b3d65f6de4c7273345f22b77dfea4c89e` | `scripts/s18_dense_rerank.py` | no |
| `project/results/raw/dense_bge_qasper_eval/bootstrap_ci.json` | 8310 | `892d8d918812998ec4e6838d4db0463c275c1ffd37766807c7646a01005b752c` | `—` | unverified |
| `project/results/raw/dense_bge_qasper_eval/dense_rerank.json` | 25736 | `6faa45ec7b7c55a6591f2de3395865e771309c5932e5eea948ed0ce56637ede3` | `scripts/s18_dense_rerank.py` | no |
| `project/results/raw/dense_mm_eval/bootstrap_ci.json` | 8505 | `a613a3487cfb6e1e4ddec272d6f139afd0c449f2903a7e8e2afaac2b77cc358c` | `—` | unverified |
| `project/results/raw/dense_mm_eval/dense_rerank.json` | 41460 | `0d561ff9e3d83a585f96b0367307d0a5832057f432f23896a7c391ae0377ca55` | `scripts/s18_dense_rerank.py` | no |
| `project/results/raw/dense_qasper_eval/bootstrap_ci.json` | 8290 | `cfbb39ece48b607f989f186320ae59d9df2eb43471e2722bbb667220933ce33f` | `—` | unverified |
| `project/results/raw/dense_qasper_eval/dense_rerank.json` | 25845 | `dbd614ba43bd284376ffbad0049472839c82791d6e93e7754fb3ddc944c5c56d` | `scripts/s18_dense_rerank.py` | no |
| `project/results/raw/formal_mixed/train_log.json` | 874 | `fe6d11f811d88369b00affea7794033c89bc475856da984fc4f84f92c35af420` | `scripts/s16_train_formal.py` | no |
| `project/results/raw/formal_mixed_mm_eval/bootstrap_ci.json` | 8536 | `7c0089869900b501f1c60ecfb02d382b863a1812d5f5fd0e193e0f0b84524f0d` | `—` | unverified |
| `project/results/raw/formal_mixed_mm_eval/mixed_vs_zeroshot_ci.json` | 1131 | `fb7078601ce4d9cbe145a5c192a7ef569b3780665bcd2ae2be58b64addec1b89` | `—` | unverified |
| `project/results/raw/formal_mixed_mm_eval/reranker_eval.json` | 48114 | `1e58d7054a941a3aafa78e1c3bc745a6d223658c28b4536df96bbc7c40e9a675` | `scripts/s17_eval_reranker.py` | no |
| `project/results/raw/formal_mixed_qasper_eval/bootstrap_ci.json` | 8301 | `078d60a66f1551260c0e04693d8f6fd985b4534d7629635954ad63e41a23217f` | `—` | unverified |
| `project/results/raw/formal_mixed_qasper_eval/reranker_eval.json` | 32298 | `ca584ec7146e98329f0d9253aef8224047fc20a758907c17632bdffffa378673` | `scripts/s17_eval_reranker.py` | no |
| `project/results/raw/formal_mixed_qasper_test1241_eval/bootstrap_ci.json` | 3452 | `0d8552236dcee9509e4062563e95de2cdcbbe5517b8ba9602e86b0a803af058e` | `—` | unverified |
| `project/results/raw/formal_mixed_qasper_test1241_eval/expanded_reranker_eval.json` | 616778 | `b23cff3385983d23c58595646eae624bced697757427d35734e359b9f1077e02` | `scripts/s22_eval_expanded_reranker.py` | no |
| `project/results/raw/formal_mixed_qasper_test1241_eval/mixed_vs_zeroshot_ci.json` | 732 | `000e0701a17536619dac9bc529101f324ab6ea61ad5d0539f494664fe0ac962c` | `—` | unverified |
| `project/results/raw/formal_mixed_vs_qasper_mm_ci.json` | 1098 | `0aab2ec65d7d6ccfbd205a51ec9494b1f0ec2d6db2fcd0338aecb4da4ebbcecb` | `—` | unverified |
| `project/results/raw/formal_mixed_vs_qasper_qasper_ci.json` | 1091 | `5afa425dfd68f02619ee8c5824a2694b0b88ac1f483b1f2a7c4c09ff8ca9bfd6` | `—` | unverified |
| `project/results/raw/formal_qasper_mm_eval/bootstrap_ci.json` | 8531 | `400571a03926590488ca89e2740c16ae872d69f446a95bf6d39cd9ea88407134` | `—` | unverified |
| `project/results/raw/formal_qasper_mm_eval/reranker_eval.json` | 47935 | `7efc4011124325507e3fa58432bbe4351e45393d70d474772b072143356fa228` | `scripts/s17_eval_reranker.py` | no |
| `project/results/raw/formal_qasper_only/train_log.json` | 885 | `405b4442e4924985397678c8676352ef93e09b1d3b9798ce8fd90ae3b04b146b` | `scripts/s16_train_formal.py` | no |
| `project/results/raw/formal_qasper_qasper_eval/bootstrap_ci.json` | 8310 | `eb1beb14af772fd3c6fc2e5f710d237410a651287aaf83131572c559b22fb1a8` | `—` | unverified |
| `project/results/raw/formal_qasper_qasper_eval/reranker_eval.json` | 32341 | `9353f0503f051566c02bac02688158107f504ebf03556f5f5092ea18e1b7906a` | `scripts/s17_eval_reranker.py` | no |
| `project/results/raw/inference_cost_cpu.json` | 2180 | `cef3f2733d90705921c868b1f06410d231576c599681b2c1ba29bc9f904d3a9e` | `scripts/s42_benchmark_inference_cost.py` | no |
| `project/results/raw/mixed_train_pairs.jsonl.stats.json` | 231 | `75fa719975937b92772d9877fc8a8891df7b36d3db5a6a3e7e8832c243b3c0c1` | `scripts/s14_merge_pairs.py` | no |
| `project/results/raw/mmlb_zeroshot_recomputed/bootstrap_ci.json` | 8243 | `1958d4eadf3e58f31d555507c8c61f3716b06fdb6b28b27b799a517634eb0a48` | `—` | unverified |
| `project/results/raw/mmlb_zeroshot_recomputed/zeroshot_rerank.json` | 49867 | `c165ab234a934e09e969d55a383a95770a02c0b42a9991987d243b2bccf98d39` | `scripts/s7_zeroshot_rerank.py` | no |
| `project/results/raw/qasper_stats.json` | 633 | `80fbae9c02734f268a19145992943d22d138b3e1ce740b36150a9ab2256624be` | `scripts/s11_prepare_qasper.py` | no |
| `project/results/raw/qasper_train_pairs_stats.json` | 283 | `4973a2800b9a318aaf6b607b00d499ccc447db7991fcf32ca0d1a1625d10c8d1` | `scripts/s12_build_qasper_pairs.py` | no |
| `project/results/raw/qasper_zeroshot/zeroshot_rerank.json` | 12796 | `0c4193988a98fa8a2d037bbef8825e4ddb2463bfd7ff0dd3060de64f8e7b09e7` | `scripts/s7_zeroshot_rerank.py` | no |
| `project/results/raw/qasper_zeroshot_strict/bootstrap_ci.json` | 8173 | `d8d6e2fd7f9d56306427b6995433de17b720b7f987973cd2627615bf8fcfd12c` | `—` | unverified |
| `project/results/raw/qasper_zeroshot_strict/zeroshot_rerank.json` | 23852 | `792909242638c26e0fc25d9b35db6f2a9a6e986a264bf20d9dbea3a724cf43ef` | `scripts/s7_zeroshot_rerank.py` | no |
| `project/results/raw/qwen3_reranker_mm/bootstrap_ci.json` | 6667 | `1dce0c97615df27efccf4fe8ca7eb3550fc8a6b11e798c970d3e17a4c8bde3f4` | `—` | unverified |
| `project/results/raw/qwen3_reranker_mm/expanded_zeroshot_rerank.json` | 34239 | `5b1090e3921e77020e378fd16b0e083ca94f1fde14337d8c57ec9fc0550c54d2` | `scripts/s47_rerank_qwen3.py` | no |
| `project/results/raw/qwen3_reranker_qasper_test1241/bootstrap_ci.json` | 3430 | `93fd558527fff6e6f62f18610965a256716cd32865c9b35248355bf089a67f8a` | `—` | unverified |
| `project/results/raw/qwen3_reranker_qasper_test1241/expanded_zeroshot_rerank.json` | 637385 | `9e5e160c8f56d35a5bc53fcbef963e4d589c186845dd48eeb7b96110cba24aa1` | `scripts/s47_rerank_qwen3.py` | no |
| `project/results/raw/qwen3_vs_mixed_q1241_ci.json` | 718 | `3329933ce6c75b26d5c95141e46b838f783899dedd509f1184341529e520e7e8` | `—` | unverified |
| `project/results/raw/sens_strict0_mm_mixed/reranker_eval.json` | 49231 | `4a423a09fbfa8de2fec70b9e410560079f6ced6541d3f50e810457f651415bc6` | `scripts/s17_eval_reranker.py` | no |
| `project/results/raw/sens_strict0_mm_zs/zeroshot_rerank.json` | 40771 | `c55f7411f0b7db321fbf8e6b339c56f0108871c6b3e1a6d7b523fe7e9b5caa8a` | `scripts/s7_zeroshot_rerank.py` | no |
| `project/results/raw/sens_strict1_mm_mixed/reranker_eval.json` | 47982 | `ead740889652fbb0fac107d372b458af0dde50e1364a2f6a483f8149f8a3d608` | `scripts/s17_eval_reranker.py` | no |
| `project/results/raw/sens_strict1_mm_zs/zeroshot_rerank.json` | 39507 | `c9e0e414a7caa7cb93f41436647273d5e468ab65223fbf05385bf248128e0b46` | `scripts/s7_zeroshot_rerank.py` | no |
| `project/results/raw/sliding_window_mm_eval/bootstrap_ci.json` | 2944 | `30349d1e5c70824612bfffd4c938cddeb780f9b717aa390fe8d4f95b496f9d74` | `scripts/s27_bootstrap_sliding_ci.py` | unverified |
| `project/results/raw/sliding_window_mm_eval/sliding_window_eval.json` | 55562 | `ff4b9c33608d9f3ffd0c9a539577a76bbee85b9c6b2104845d85ed73d3358ab6` | `scripts/s26_eval_sliding_window.py` | no |
| `project/results/raw/sliding_window_mm_eval_strict1/bootstrap_ci.json` | 2969 | `52e47bb999765ee3cd2398fca284b00b3ad6f3eef01cc342243311542f60fac6` | `scripts/s27_bootstrap_sliding_ci.py` | unverified |
| `project/results/raw/sliding_window_mm_eval_strict1/sliding_window_eval.json` | 54647 | `86508df7841401f380606850e25d6c9027422409edf313a17cfe23819672ce74` | `scripts/s26_eval_sliding_window.py` | no |
| `project/results/raw/sliding_window_mm_zero/bootstrap_ci.json` | 2949 | `f124aa1818a31a785b04d329d131aaf61fdfc9c5782bfe4b47c4ff71f700e447` | `scripts/s27_bootstrap_sliding_ci.py` | unverified |
| `project/results/raw/sliding_window_mm_zero/sliding_window_eval.json` | 62088 | `771fb46f9d01df264f93ebc1cb5aba6262116126b14f211460ceb334a2bd98e4` | `scripts/s26_eval_sliding_window.py` | no |
| `project/results/raw/sliding_window_mm_zero_strict1/bootstrap_ci.json` | 2950 | `7db4c8cef2886cc257cbf1457ee07ecc357660e16142efc92e08b76d9451a090` | `scripts/s27_bootstrap_sliding_ci.py` | unverified |
| `project/results/raw/sliding_window_mm_zero_strict1/sliding_window_eval.json` | 54746 | `ec5c5d8b2434b1fdefa6f80db0f217537bba1cdbc8098404d08457728fea4188` | `scripts/s26_eval_sliding_window.py` | no |
| `project/results/raw/smooth_mm/s41_smooth_mm.json` | 41802 | `e98e006c7d229c149d7076ece0870fbda3be8610e69cd369dd1ac174047b0e9b` | `scripts/s41_smooth_rerank.py` | no |
| `project/results/raw/smooth_qasper/s41_smooth_q1241.json` | 758043 | `01869b57760790ec717656c978fe49853cffeced415b017f92ea12d11fbea670` | `scripts/s41_smooth_rerank.py` | no |
| `project/results/raw/smooth_qasper/s41_smooth_q40.json` | 26539 | `be3186459264a95cbcc190522998bc99a0eb5d024ac86dd7ce3b003134913f5e` | `scripts/s41_smooth_rerank.py` | no |
| `project/results/raw/smooth_smooth_vs_base_mm_ci.json` | 1063 | `9d4a5976d5589703058c93962218c612aefd9ed339958af27b608a48119f4be0` | `—` | unverified |
| `project/results/raw/smooth_smooth_vs_base_q1241_ci.json` | 653 | `fd470a87799e1a8d243289874d57d7250519720f890abc5a0cf9a75d6172be35` | `—` | unverified |
| `project/results/raw/train_pairs_stats.json` | 204 | `d909120df84c6e255e55486af172519e618e8e7a6f50a63ded065a9c9a2c7d64` | `scripts/s5_build_train_pairs.py` | no |
| `project/results/raw/unanswerable_risk/unanswerable_risk.json` | 26900 | `22c353ab2dd8858061f197b30edadc71008bef60805141fe218579f8a95eae3f` | `python scripts/s28_eval_unanswerable_risk.py project/data_splits/eval_unans40.json project/data/pages results/raw/unanswerable_risk --topk 5` | no |
| `project/results/raw/zeroshot_current_mm/bootstrap_ci.json` | 8469 | `c1dfd111f30276bf5508ac1491880bc2b336e34b2832e08f4b545fab41abd421` | `—` | unverified |
| `project/results/raw/zeroshot_current_mm/zeroshot_rerank.json` | 39607 | `87a55ea62c9a081c5a14b14b8d4ddb07f3ab7ae8d849dd25db4e73ac04110195` | `scripts/s7_zeroshot_rerank.py` | no |
| `project/results/raw/zeroshot_current_qasper/bootstrap_ci.json` | 8236 | `09d87a5a073ecd2614bc05355bd0c214c5021c574f1d2f56b706cdfba8b4ebaf` | `—` | unverified |
| `project/results/raw/zeroshot_current_qasper/zeroshot_rerank.json` | 25194 | `235524bd6f47fe6a06a77aece1b59d7a1b83f03e73914f32e3a6f7825a2f708e` | `scripts/s7_zeroshot_rerank.py` | no |
| `project/results/raw/zeroshot_current_qasper_test1241/bootstrap_ci.json` | 3438 | `d4bb56938b0d61bd067e3ca252abf00dc7dcf98dba63f30bf8566cf481e68428` | `—` | unverified |
| `project/results/raw/zeroshot_current_qasper_test1241/expanded_zeroshot_rerank.json` | 600077 | `de600f8a2b509145d8d634924db6e2e9adb7492332d9988d3fbc6923ad411bdb` | `scripts/s29_eval_expanded_zeroshot.py` | no |
| `project/results/workshop/answers/historical/summary.json` | 11020 | `d928f0ff9f948d959279caa34c684379f64b730c42413cef8df0bdcc68724548` | `python -I scripts/workshop_answers.py` | yes |
| `project/results/workshop/answers/intervention/summary.json` | 6223 | `9893fa2e30ebbf4f93e0ffcfb136089e90985c75769b0542f9f1b1dce63ec63c` | `python -I scripts/workshop_intervention.py summarize` | yes |
| `project/results/workshop/answers/matched/summary.json` | 8958 | `d60b102c031c57b6b1cee5e12941711e383e50714cac47e841f468288c795939` | `python -I scripts/workshop_answers.py` | yes |
| `project/results/workshop/answers/trained/summary.json` | 23000 | `12def2e97823924c2b88bf41b1cb79e6f2a58622637007df9e1fcfbaa78d1281` | `python -I scripts/workshop_trained_reader.py summarize` | yes |
| `project/results/workshop/answers/validation/summary.json` | 23024 | `5880b32f39c30ae63a3b6068bb7244a831c50f7334c2178e1830a98d11e7b7c5` | `python -I scripts/workshop_answers.py` | yes |
| `project/results/workshop/budget/summary.json` | 12999 | `4f8808336e91f67df87e37eb7a6b8f6f88ede3f434af248ae035931948b95c53` | `python -I scripts/workshop_budget.py summarize` | yes |
| `project/results/workshop/controls/mm_mixed.json` | 9886 | `7fee7404d4a94a396fb131444863f15b5750dc357e93616645a1e7f8e4f5e3d9` | `bash scripts/workshop_ascend.sh controls` | no |
| `project/results/workshop/controls/mm_summary.json` | 1915 | `0fd3fb94ab6ab3a9df159bdeb838442d11ceb817d125f919e8f2d8523891302e` | `python -I scripts/workshop_controls.py summarize` | yes |
| `project/results/workshop/controls/mm_zero.json` | 9823 | `e4dd03368b6ae534749126ed47793502dfb0f3076a6b22f55b5beda7b2ab864a` | `bash scripts/workshop_ascend.sh controls` | no |
| `project/results/workshop/controls/qasper_mixed.json` | 397442 | `7331cfd56a07ef2bcfbacf57983fdc8f329b6440606968ab06643a6ed0dde34b` | `bash scripts/workshop_ascend.sh controls` | no |
| `project/results/workshop/controls/qasper_summary.json` | 4263 | `420c16f5b3fc5af24da98404886daebfcd7195a8693f53fbe3403507dcf999f3` | `python -I scripts/workshop_controls.py summarize` | yes |
| `project/results/workshop/controls/qasper_zero.json` | 397379 | `718c1e0a369366526a8b686aa346ff7049e98141d9311a486215d959fcf2a4de` | `bash scripts/workshop_ascend.sh controls` | no |
| `project/results/workshop/data/historical_labels.json` | 8322 | `1003f62833f9a129fede237adcca49912ed6b60d0dad863874312185bac87f51` | `python -I scripts/workshop_data.py --historical results/raw/train_pairs.jsonl` | no |
| `project/results/workshop/data/mm_page_counts.json` | 6063 | `af91c388fda672d3f583495104e37ffa84760bc6dfdf0c47b8e21f5e053b8ab3` | `python -I scripts/workshop_data.py` | no |
| `project/results/workshop/data/preparation.json` | 1938 | `66a03881418550dbc97ad63f296db19f77b6019a25860db094a3221755311a86` | `python -I scripts/workshop_data.py` | no |
| `project/results/workshop/data/qasper_evidence.json` | 281018 | `3283002c1e2231b5d5b517101ebdebb87c2f6b4b2fd841bbbf1d394d10605ef5` | `python -I scripts/workshop_evidence.py` | no |
| `project/results/workshop/data/strict_labels.json` | 9549 | `493c857d669a4a136157b541f8ea0fb9e999853b16933daca4acf4006670352d` | `python -I scripts/workshop_data.py` | no |
| `project/results/workshop/portability/mm_numpy126_dense.json` | 13296 | `ae02338da401a2863d584bb79408d40fca7d8b5020a3d729a267d66c923c567b` | `python -I scripts/workshop_portability.py dense` | no |
| `project/results/workshop/portability/qasper_numpy126_dense.json` | 286922 | `abb398b5e5de8f49489cc6d790b85d4863830ad8c268dacefa061a96920c946d` | `python -I scripts/workshop_portability.py dense` | no |
| `project/results/workshop/portability/stable/controls/mm_mixed.json` | 9886 | `8bce210149d87111364e0129d3f3b9372a141832650cb773dbfd95abfdd102df` | `bash scripts/workshop_ascend.sh controls --stable` | no |
| `project/results/workshop/portability/stable/controls/mm_zero.json` | 9823 | `6b8b7881448dfbf921b4cf468e325c65a263e3417bf763117bbf80ecd78e9cc2` | `bash scripts/workshop_ascend.sh controls --stable` | no |
| `project/results/workshop/portability/stable/controls/qasper_mixed.json` | 396859 | `6b9bd3a386521b220fe511884e1b30cc4ff8d393dfb565282efa38acfcee9dd1` | `bash scripts/workshop_ascend.sh controls --stable` | no |
| `project/results/workshop/portability/stable/controls/qasper_zero.json` | 396796 | `c8ebf140f1b320cc0c9e89bd0eae26167f6bdf7db4728cb6c7117583ed7f8d46` | `bash scripts/workshop_ascend.sh controls --stable` | no |
| `project/results/workshop/portability/stable/later_mixed.json` | 7292 | `31a1517d601ca4e426ea1173cdc38495d17340f0f7adaf3cb87d1d070034db78` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/later_mixed_strict_2024201433.json` | 7310 | `27685f7e431fc42103a0135a76b9394f98a2825560bdb1ea6924f92bbd039571` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/later_mixed_strict_2024201434.json` | 7310 | `40915f5289e5fe9c6ad7ea882f4cc1a85324f1ed79a47f0c517fa748a97ce2a3` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/later_mixed_strict_2024201435.json` | 7310 | `fb23f2286f5497e150cab1786c54c63c56b6bbbbbe9fa3524ad27551a5c2a74d` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/later_qasper_matched_2024201433.json` | 7312 | `16e6938554390b4d738c112ed1d2607376b01e9712dfff4a4049bab22dd56455` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/later_qasper_matched_2024201434.json` | 7312 | `680b256e30211e8dabcb0554a82de77dbc28cfe2a9e03213b105ccebc9bbb5d8` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/later_qasper_matched_2024201435.json` | 7312 | `17c59154b3d820c51e86ea3f22cdb711d0c654d4539baf2cb3d3cd649f0d5706` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/later_qasper_only.json` | 7298 | `f62ceb857c39eb56554aa75fe542e7ad96224826d38230e3fcfca6850bb81619` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/later_zero.json` | 7229 | `72d785a1597a61e84640540a99b1e495e13b0596e5fe05064ca620133e39d446` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/mm_dense.json` | 13372 | `649188f72b74463368699cc3807102b1333d6753d09f6f287e2dbcca736fcf77` | `python -I scripts/workshop_portability.py dense` | no |
| `project/results/workshop/portability/stable/mm_mixed.json` | 7832 | `4a4a83edc5b074044cbf4367546af3651dac3307dcb89bd4016e9a8cc35d63c5` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/mm_mixed_strict_2024201433.json` | 7786 | `0058a74e0c780ac1413389951c3bae03c4b8b4e09f61db7531151f1bd3bd4239` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/mm_mixed_strict_2024201434.json` | 7786 | `e1a4fe6fa3256019d5e1c149834f169382a7c4848289ca0eababa5bed591368a` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/mm_mixed_strict_2024201435.json` | 7786 | `60336bba7a4b137dae0a49caee565c339acd6544f3a7f0dd374c764357eedc9e` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/mm_qasper_matched_2024201433.json` | 7788 | `bed0d3cfc3a0b5f0086cb62731e0b4073cd37ddb9768c4883274852493d1a88d` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/mm_qasper_matched_2024201434.json` | 7788 | `c3f757f4096e1f4d1bc95520feb47d69e90f442eaaf268701b408a9a30ab084d` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/mm_qasper_matched_2024201435.json` | 7788 | `98fb49a00c6336a8e8a2043a343f945a1ee862471452809ca25ad95bdfa249ac` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/mm_qasper_only.json` | 7772 | `65a753cf817cb7da5c3953306ccf5d9e8db9efa33881b1ebef8f4513aefd8e46` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/mm_zero.json` | 7769 | `9e2278b0393f8c93d9e000b79030defd27fe8960c0e35a63a551ee769cbd3d43` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/qasper_dense.json` | 286678 | `062d936eb22a25feba101df07fed277aa7bb8098f3722b48d222facfe30f03e2` | `python -I scripts/workshop_portability.py dense` | no |
| `project/results/workshop/portability/stable/qasper_mixed.json` | 125058 | `7251b0e19107155afe2f722a2d191f92200a5c115e055fc84491d613d27044c0` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/qasper_mixed_strict_2024201433.json` | 122585 | `174d5d730de5e5957a7fdc1d941cb3586c0cc7a728240719c4f9f9bce9809b1f` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/qasper_mixed_strict_2024201434.json` | 122585 | `8a52207583f387d867def270bfff120999ae721ae83471e96a2c8a1f19eba97b` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/qasper_mixed_strict_2024201435.json` | 122585 | `3b2b5dd21c6d3278fdccf218083d6dabac8e44aca7fbc54bb337d3de39b8cb3f` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/qasper_qasper_matched_2024201433.json` | 122587 | `5c7a22416f3a5135628173fae7e16d20168bb2c3565e06574af11c593d177a3d` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/qasper_qasper_matched_2024201434.json` | 122587 | `11c89784557d0c9a53060cc777079e9de397531eb3f15e6ef85147c2b3d95fc2` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/qasper_qasper_matched_2024201435.json` | 122587 | `74f7d452830596d274bc54be8f592146443848649b7a0ef79dd3a3319651deeb` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/qasper_qasper_only.json` | 122573 | `e474b4dac782f5266287c11910af76f1e45387ca00ab4ad1d38b7d2ab4f930a1` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/qasper_zero.json` | 124135 | `2b044491f9ed06d16a78bbe425536e86f3a591160fc4650efc5f6ed308f97bc7` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/training/mixed_strict_2024201433.json` | 2620 | `b2250304ddc6a4b1d6cffbd5d0debc24314afa0e9da70af405de14c216a26899` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/training/mixed_strict_2024201434.json` | 2620 | `84fe8a4f1c49b6b6e8c5d31a8b71b833932e05ed449b5e53276e093fa499b032` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/training/mixed_strict_2024201435.json` | 2620 | `0632305e472412549d9e378d6010688f9509ad575781998d8230248c64cb50fd` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/training/qasper_matched_2024201433.json` | 2597 | `80a73739756966d9b5c66d7b1d0bf11d6c07590c73b6a01594f9c13ff60bda8b` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/training/qasper_matched_2024201434.json` | 2594 | `932844bb8829ffe5013d71325245b536cda14a59bc36b04d3bb00c17c3b87ed5` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/stable/training/qasper_matched_2024201435.json` | 2596 | `335ef387734d9062b719fab8dfc3173e6cb09f127b56df0d644d7e04ee1fee19` | `bash scripts/workshop_ascend.sh rank --out results/workshop/portability/stable` | no |
| `project/results/workshop/portability/summary.json` | 21870 | `561f3c67696a1d099ac30367815bb36b043f2c5055cfe5eb0b1a9fe1604a7199` | `python -I scripts/workshop_portability.py summarize` | yes |
| `project/results/workshop/replication/intervention/summary.json` | 6307 | `e12d4253c3c910b76c19345f76e5755a6efd06a34a651c0c1711dd63bedf136c` | `python -I scripts/workshop_replication.py` | yes |
| `project/results/workshop/replication/summary.json` | 6247 | `1fe547389b80220b97325404d4e7140bf2a9d18db9f12b349bf65711706b1c6f` | `python -I scripts/workshop_replication.py` | yes |
| `project/results/workshop/replication/validation/summary.json` | 23101 | `02bcced3714ebc13da5a06e3eb796f050203e8ce118e160c31bed07d9d29ec87` | `python -I scripts/workshop_replication.py` | yes |
| `project/results/workshop/restart/summary.json` | 1056 | `759181d13f092ccadbbfdbbae13e6c0b122aa02a7f14bc69aa5d44f2a8f70a6c` | `python -I scripts/workshop_restart.py` | yes |
| `project/results/workshop/retrieval/later_mixed.json` | 7314 | `c363c5874232a057f09419eff4fe6b8c1c09859c2fcc403b06d2a3a7299ef8bd` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/later_mixed_strict_2024201433.json` | 7332 | `8e24cee7ba7c158092d892013806f67df9d4cb193ac86273ebc999aa0a6c9ac6` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/later_mixed_strict_2024201434.json` | 7332 | `c5782ddcdbd85df06e8273271ad32dd9a633a6fa8dadce203059de6dc91c791a` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/later_mixed_strict_2024201435.json` | 7332 | `ec2804e6c6208a8a0a4d61a40a16e35a9371afdbaee325e45696137b49b746f6` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/later_qasper_matched_2024201433.json` | 7334 | `56f8b3f6b2d2f798a9748063a9f6c3e0a502a802d9e9642d672f3abce95d429d` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/later_qasper_matched_2024201434.json` | 7334 | `9c6e7f383010fba14f5076f66a84a415a05d149eef4d7288b0a5b84b2fa353c7` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/later_qasper_matched_2024201435.json` | 7334 | `06a9629f7c5ebc49fa8dc236c86ffc315af8fad67731a0f51e6625c4a1060785` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/later_qasper_only.json` | 7320 | `b64c933e11fe2269e5e8109149e4d66e60004292995c7ec9d433cca13862b18a` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/later_zero.json` | 7251 | `bbe7c4dfd6cc0b741001b732d388847f16406d167ebd8af747a6cdc634b636c3` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/mm_dense.json` | 13294 | `54fbba22200be97977fe90d828eac7dc8fd2ae629783317c8371c09640335caa` | `python -I scripts/s46_embed_qwen3.py` | no |
| `project/results/workshop/retrieval/mm_mixed.json` | 7767 | `30f4470646a0e7ea10683f4598f852da41f10abae38f322f1de861a891faf3c8` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/mm_mixed_strict_2024201433.json` | 7787 | `bd99e836c6c9711682dfb2dcd887875767761cb398e6f7f1247c588e30ab2a81` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/mm_mixed_strict_2024201434.json` | 7787 | `8dc30e5d78110009808a091635713e0b6552f2f5d0b9e29eea8b4f679418b9a0` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/mm_mixed_strict_2024201435.json` | 7787 | `88b98ad4b01c840490e7f8df12fa7f667541a52f1771d4995a3b82c94f4863cd` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/mm_qasper_matched_2024201433.json` | 7789 | `55f242102547e5e4acc3b3672f205a998e8fa616d4aabf4bd3480684781646c6` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/mm_qasper_matched_2024201434.json` | 7789 | `e6b216159fb9d55739258dc9bff39325793ffbd0df0ff32c3169f3891e8f60bb` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/mm_qasper_matched_2024201435.json` | 7789 | `22f4a8f42a047665e46c859066f6fbad50fc8b5e7a963f71bd5eeb24342e6f46` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/mm_qasper_only.json` | 7773 | `2d6973ea4a94ff7852e99fa8edd062e2be004fd690dcb735be8d574736354f84` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/mm_summary.json` | 47619 | `de222a02bb46c88294e1d44ccd3377d9d1ef89a2ce49340acceee7d06992b3df` | `python -I scripts/workshop_tables.py` | yes |
| `project/results/workshop/retrieval/mm_zero.json` | 7837 | `32303a3eab52f12c361e63f0c950d7fda8f26255bb53a3c60ec0fd213c01d346` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/ocr_provenance.json` | 3359 | `75bf6dc0167b13332f78131cdd3c1495c43f9e3c0beb9feba798f6382255ee22` | `python -I scripts/workshop_ocr.py` | no |
| `project/results/workshop/retrieval/qasper_dense.json` | 286705 | `65349704ca77f5664bd16641ec8acaccf6f5f590a608e30a9a6a5f289c8a1998` | `python -I scripts/s46_embed_qwen3.py` | no |
| `project/results/workshop/retrieval/qasper_mixed.json` | 123194 | `12b02c1b5171e80ebdd0a08726d71498972794c2cadee05c1f80dd869513b278` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/qasper_mixed_strict_2024201433.json` | 122828 | `5baad5b4ca187cbf18bbf9f1bb019e4833760d0c97f1551863a9f484dcd15964` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/qasper_mixed_strict_2024201434.json` | 122828 | `86b6dff51229f517b7577f69058b053b2a1be5599ab3756b0bad55ed571ab137` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/qasper_mixed_strict_2024201435.json` | 122828 | `e8b3f1d61350bbe795e51a6f805210354ab1915f66bbe4c25621a793d9132c1e` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/qasper_qasper_matched_2024201433.json` | 122830 | `66337fb6ea12e3554cb7b5c6c45bd92296cca47d0617dbb2e71b10a3e0d95d1d` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/qasper_qasper_matched_2024201434.json` | 122830 | `bb88b5f3659ffeecba60e5ed2250fe24eb41d26008d4187149e962b9187cbe8c` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/qasper_qasper_matched_2024201435.json` | 122830 | `79c5c8b6dc4dc735c99c5861bfa13037bd4d44432cb0958100373679f2d678a2` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/qasper_qasper_only.json` | 122816 | `1fcf7b1c4b9a18119e91184f2420abcca108e315c5b2890a730dc98fe2459996` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/qasper_summary.json` | 45904 | `44be7c038ff6a89852f4766393873748f70c9b65ccc3dfa1bb564fc5ad7e17af` | `python -I scripts/workshop_tables.py` | yes |
| `project/results/workshop/retrieval/qasper_zero.json` | 123045 | `6e30818a22b1e7d4b564305f96f60f84cde8f96cc4e8fbcee818d6344738243c` | `bash scripts/workshop_ascend.sh rank` | no |
| `project/results/workshop/retrieval/training/mixed_strict_2024201433.json` | 2620 | `b2250304ddc6a4b1d6cffbd5d0debc24314afa0e9da70af405de14c216a26899` | `bash scripts/workshop_ascend.sh train` | no |
| `project/results/workshop/retrieval/training/mixed_strict_2024201434.json` | 2620 | `84fe8a4f1c49b6b6e8c5d31a8b71b833932e05ed449b5e53276e093fa499b032` | `bash scripts/workshop_ascend.sh train` | no |
| `project/results/workshop/retrieval/training/mixed_strict_2024201435.json` | 2620 | `0632305e472412549d9e378d6010688f9509ad575781998d8230248c64cb50fd` | `bash scripts/workshop_ascend.sh train` | no |
| `project/results/workshop/retrieval/training/qasper_matched_2024201433.json` | 2597 | `80a73739756966d9b5c66d7b1d0bf11d6c07590c73b6a01594f9c13ff60bda8b` | `bash scripts/workshop_ascend.sh train` | no |
| `project/results/workshop/retrieval/training/qasper_matched_2024201434.json` | 2594 | `932844bb8829ffe5013d71325245b536cda14a59bc36b04d3bb00c17c3b87ed5` | `bash scripts/workshop_ascend.sh train` | no |
| `project/results/workshop/retrieval/training/qasper_matched_2024201435.json` | 2596 | `335ef387734d9062b719fab8dfc3173e6cb09f127b56df0d644d7e04ee1fee19` | `bash scripts/workshop_ascend.sh train` | no |
| `project/results/workshop/sensitivity/metric_choices.json` | 13250 | `03620277bb27d1c85ad8b0a1f24c3360433e7fbd08787ee5b4bd85b068db7092` | `python -I scripts/workshop_sensitivity.py` | yes |
| `project/results/workshop/sensitivity/summary.json` | 3441 | `95f2788f3c9ae5fb2ff351e47551daddaf0ee91f6c9220798930c9e3b240ab5a` | `python -I scripts/workshop_sensitivity.py` | yes |
| `project/results/workshop/slots/mm_control_2024201433.json` | 7782 | `109fdcf5efb43c0895fe9f7cfeb498f6d1f329fbeec274d897dabca413f12c1a` | `bash scripts/workshop_ascend.sh rank --slot-study` | no |
| `project/results/workshop/slots/mm_control_2024201434.json` | 7782 | `b69c16c5f1062a4a00289576e3fda6189c364085854a77f92768b7ed5a386fcf` | `bash scripts/workshop_ascend.sh rank --slot-study` | no |
| `project/results/workshop/slots/mm_control_2024201435.json` | 7782 | `6ebbaf4169c70db45f33aa1516298db1b18931bdd5cc24d6fa682297ba8fc631` | `bash scripts/workshop_ascend.sh rank --slot-study` | no |
| `project/results/workshop/slots/mm_privileged_2024201433.json` | 7785 | `972114c401ebda1f97eee55bd7b65950dc269ea862947436e24ea8c4f7705e6e` | `bash scripts/workshop_ascend.sh rank --slot-study` | no |
| `project/results/workshop/slots/mm_privileged_2024201434.json` | 7785 | `26631aef56fbc84cab76e965fa6412dc6f0ef64b906af2f3341280640be9c8e5` | `bash scripts/workshop_ascend.sh rank --slot-study` | no |
| `project/results/workshop/slots/mm_privileged_2024201435.json` | 7785 | `4f78782bbb8e2cb9d735e838296a7870a5cf274cdcdca74c255aa8e5908cd72d` | `bash scripts/workshop_ascend.sh rank --slot-study` | no |
| `project/results/workshop/slots/qasper_control_2024201433.json` | 122823 | `bb29141d6f1b55aa668487d532f23a5370b1f344a6da0b2f23da830b23de82f1` | `bash scripts/workshop_ascend.sh rank --slot-study` | no |
| `project/results/workshop/slots/qasper_control_2024201434.json` | 122823 | `4b8693fc10dd543c48ece2ff53ea35a8bbb37161bd4d79075da2f256923a6ed2` | `bash scripts/workshop_ascend.sh rank --slot-study` | no |
| `project/results/workshop/slots/qasper_control_2024201435.json` | 122823 | `1a5ee3ce5bc84be4d876b93c33a804f6331de8cdbe71f2760dcd11b12cc22b24` | `bash scripts/workshop_ascend.sh rank --slot-study` | no |
| `project/results/workshop/slots/qasper_privileged_2024201433.json` | 122826 | `a415a23be531bc3c8a55537684e5343ac5393f996dd97a6f28a3b5a67dea1754` | `bash scripts/workshop_ascend.sh rank --slot-study` | no |
| `project/results/workshop/slots/qasper_privileged_2024201434.json` | 122826 | `36ad136b926bc80e634774157301c99bac1999ed006873af49d5f4da150c8fb8` | `bash scripts/workshop_ascend.sh rank --slot-study` | no |
| `project/results/workshop/slots/qasper_privileged_2024201435.json` | 122826 | `d8a203422ed50b2bd06675f9b7c45defa9ffafde925c7ab42eae8cf1bba382ee` | `bash scripts/workshop_ascend.sh rank --slot-study` | no |
| `project/results/workshop/slots/summary.json` | 7852 | `a9a69004b1c85589ede41f46895ccab8d9a249d12a775d18ff4a64b6f92dac66` | `python -I scripts/workshop_slots.py` | yes |
| `project/results/workshop/slots/training/control_2024201433.json` | 3153 | `47e053a2962c6cd5f21af03fd5bdb40f20bd4cdd53a0aeb3f784cf821a7b6f1b` | `bash scripts/workshop_ascend.sh train --slot-study` | no |
| `project/results/workshop/slots/training/control_2024201434.json` | 3155 | `c53f2cee773d6e682f4c723c00e02e7b4d3fd92b11e7867f46358ece26151347` | `bash scripts/workshop_ascend.sh train --slot-study` | no |
| `project/results/workshop/slots/training/control_2024201435.json` | 3155 | `429dbb83c7c1324d1c65e7547420b78459765a832f1c44d5936de11f342ce1f4` | `bash scripts/workshop_ascend.sh train --slot-study` | no |
| `project/results/workshop/slots/training/privileged_2024201433.json` | 3172 | `285494f6bcc3e8686a6403e30798f20b662eb0ba75f2d1d7ffb75b633ac196c4` | `bash scripts/workshop_ascend.sh train --slot-study` | no |
| `project/results/workshop/slots/training/privileged_2024201434.json` | 3173 | `b50e5f9d59304f88c15637ac88dc34bf8bcfb520822231e4346d3eff11c12c2b` | `bash scripts/workshop_ascend.sh train --slot-study` | no |
| `project/results/workshop/slots/training/privileged_2024201435.json` | 3171 | `058bf23f90ff1d11bd61835b288fdffe1025125650c5fefd12af72d0bdd06102` | `bash scripts/workshop_ascend.sh train --slot-study` | no |

## 复核报告

| 文件 | 字节 | SHA-256 | 脚本或命令 | 离线可复算 |
|---|---:|---|---|---|
| `project/results/review/a3_input_validity_audit.json` | 11445 | `fc9a93de388432246143a3fb9b67afe5c18e8927c9a2a416a23e6995bc199436` | `python scripts/s45_audit_a3_world_validity.py` | yes |
| `project/results/review/a3_input_validity_audit.md` | 2396 | `d879ee2b6d71c6894db5d758f44b7876ae4957762615813f18ee012f5ee06a94` | `python scripts/s45_audit_a3_world_validity.py` | yes |
| `project/results/review/case_check_zhang.md` | 58587 | `c17b60b4a4b5136bf2373f0d112eb7dd11224d99604129e92c64af7d1f7939cd` | `python -I scripts/zhang_build_case_pack.py` | unverified |
| `project/results/review/diagnostics_crosscheck.json` | 96967 | `b24c2e4d4d33c8c1fd1bc11d6b8ce31433dbfc591bc7167c3f91ff5438cde6a2` | `python -I scripts/zhang_audit_diagnostics.py --n-boot 2000` | yes |
| `project/results/review/diagnostics_crosscheck.md` | 13876 | `5255c5b938bc4255a9b5bdc01ac5b8d8e562d3ee4b99a1ce33cd7d1e0621512d` | `python -I scripts/zhang_audit_diagnostics.py --n-boot 2000` | yes |
| `project/results/review/expanded_qasper_audit.json` | 4783 | `366d75fb54369d6a33319068856274b9c36c48b7a2de4d472a03c34a7a64a3af` | `python -I scripts/zhang_audit_expanded_qasper.py` | no |
| `project/results/review/expanded_qasper_audit.md` | 3687 | `66a930579444c0286350de5486382bcdbb0c78b8d50ebc57482f10cc85c4a93c` | `python -I scripts/zhang_audit_expanded_qasper.py` | no |
| `project/results/review/literature_check.md` | 11954 | `cb4cf61389f8825d59d305ef4978a94172261757c962623dc90bfccf37c37879` | `—` | unverified |
| `project/results/review/main_results_crosscheck.json` | 237739 | `9d61e18bc16c470a838d4e045924a1cb4d39871273c096ed120f27e18e0a8c8c` | `python -I scripts/zhang_audit_main_results.py` | unverified |
| `project/results/review/main_results_crosscheck.md` | 23954 | `b260adcb456428aeb471804bbf93d6f82e48ea4198ec7d5aac116979d269ed55` | `python -I scripts/zhang_audit_main_results.py` | unverified |
| `project/results/review/mmlongbench_page_convention_audit.md` | 3398 | `796c1ce0dccadffe27da532359ebb698133b012d3bd3f751ac848f69231d828f` | `—` | unverified |
| `project/results/review/report_errata.md` | 36003 | `7e5226a1ee1a98192fe8382394402fe39e582aafeb10405276113f2fbf5a65ed` | `—` | unverified |
| `project/results/review/zhang_report_sections.md` | 16507 | `9a8ba5e62a399942f4b8cd8a179eb548e68720d18aa55b5e4fed5cc5f36a5bfd` | `—` | unverified |

## 人工复核工作表

| 文件 | 字节 | SHA-256 | 脚本或命令 | 离线可复算 |
|---|---:|---|---|---|
| `project/results/raw/audit_refresh/review_shortlist.csv` | 1734 | `a47a3000fef0e82ec769cff6cc2fcf23b6ffa976c1f2798087e98d8b11ab15fb` | `scripts/s4_autofilter_audit.py` | no |
| `project/results/raw/review_assignments.csv` | 5914 | `d448ec6e8844aad34a8e839464acfb532945e1e38a2d2e8b7151d5883b661866` | `scripts/make_review_assignments.py` | unverified |
| `project/results/raw/review_task_pan.csv` | 3411 | `9d790ab3f7f6de96256e9dd6b24638c67a7a0d590316794ddcf1679fe27cb37c` | `scripts/make_review_assignments.py` | unverified |
| `project/results/raw/review_task_pan.xlsx` | 61872 | `77076533be129a280cda1e6c21f560f1401574922c4a260a2d4d9fdc0ee8e926` | `scripts/build_review_workbooks.py` | unverified |
| `project/results/raw/review_task_zhang.csv` | 3393 | `d951db8256c468df7fa6040ac30ab60016f77d465ed3301c098fdc2a9ee45e14` | `scripts/make_review_assignments.py` | unverified |
| `project/results/raw/review_task_zhang.xlsx` | 66446 | `5eea00a268be2a451b1cbe55ce4636858a8f997065bf471a5db8c3cd03626b58` | `scripts/build_review_workbooks.py` | unverified |

## 答案质量与可见性评分表

| 文件 | 字节 | SHA-256 | 脚本或命令 | 离线可复算 |
|---|---:|---|---|---|
| `project/results/raw/aq_expanded_200/answer_evidence_visibility.csv` | 357 | `d20a92576d938acdc2ac9a999721809d716bd7b95ce631449265e761c53f16bf` | `python scripts/s43_audit_answer_evidence_visibility.py results/raw/aq_expanded_200/aq_manifest_expanded.jsonl data/qasper_pages results/raw/aq_expanded_200/answer_evidence_visibility.md` | no |
| `project/results/raw/aq_expanded_200/answer_evidence_visibility.md` | 774 | `b045c112284995d10cdb4c1c066f6fa82f0248e3fca1fb85530455f4dcd82206` | `python scripts/s43_audit_answer_evidence_visibility.py results/raw/aq_expanded_200/aq_manifest_expanded.jsonl data/qasper_pages results/raw/aq_expanded_200/answer_evidence_visibility.md` | no |
| `project/results/raw/aq_expanded_200/answer_quality_rescored/answer_quality.csv` | 594 | `bef911222b574d90f8861a24c5b7b48700371d6b6b9dbe2c45fe35d202ab4fae` | `python scripts/s36_score_answer_quality.py results/raw/aq_expanded_200/aq_manifest_expanded.jsonl results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl results/raw/aq_expanded_200/answer_quality_rescored` | yes |
| `project/results/raw/aq_expanded_200/answer_quality_rescored/answer_quality.md` | 982 | `8574ffcc3691aac5df41acf92f2d958cd2e322a130c2e1e659da916c8bf3a7ac` | `python scripts/s36_score_answer_quality.py results/raw/aq_expanded_200/aq_manifest_expanded.jsonl results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl results/raw/aq_expanded_200/answer_quality_rescored` | yes |
| `project/results/raw/aq_expanded_200/answer_quality_rescored/answer_quality_by_stratum.csv` | 1331 | `05ac626647d05cb3ffc3abe7255db3d17eb4e970a66a4e8b5f3478d527147b85` | `python scripts/s36_score_answer_quality.py results/raw/aq_expanded_200/aq_manifest_expanded.jsonl results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl results/raw/aq_expanded_200/answer_quality_rescored` | yes |
| `project/results/raw/aq_expanded_200/answer_retrieval_linkage_rescored.csv` | 1081 | `e361f5bb0cb47615f078e8c1725f6854425f0820438b0b5efdcac380dae6b0ca` | `python scripts/s38_answer_retrieval_linkage.py results/raw/aq_expanded_200/aq_manifest_expanded.jsonl results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl results/raw/aq_expanded_200/answer_retrieval_linkage_rescored.md` | yes |
| `project/results/raw/aq_expanded_200/answer_retrieval_linkage_rescored.md` | 1885 | `d3d32c1c404ebd24f1a293ebf9e40c19c66d3a1ab21a9588b134ebc3d8ec9cb1` | `python scripts/s38_answer_retrieval_linkage.py results/raw/aq_expanded_200/aq_manifest_expanded.jsonl results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl results/raw/aq_expanded_200/answer_retrieval_linkage_rescored.md` | yes |
| `project/results/raw/aq_expanded_200/answer_retrieval_linkage_rescored_paired.csv` | 487 | `16bfeff99feb413ed1d9afd68632f3f5f2db61ed96cc23c8fa03b94d52396ecc` | `python scripts/s38_answer_retrieval_linkage.py results/raw/aq_expanded_200/aq_manifest_expanded.jsonl results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl results/raw/aq_expanded_200/answer_retrieval_linkage_rescored.md` | yes |
| `project/results/raw/aq_expanded_200/answer_sentence_visibility.md` | 980 | `3da3dbae66e594c48baf740a89653eae34f168c7a26f542ee00b2a4a7a7936c3` | `python scripts/s48_answer_sentence_visibility.py results/raw/aq_expanded_200/aq_manifest_expanded.jsonl results/raw/aq_expanded_200/aqx_answers_qwen7b.jsonl results/raw/aq_expanded_200/answer_sentence_visibility.md` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_quality/answer_quality.csv` | 446 | `be161ce9bfd3ebb83befcf71de6a9635361ea1cecf5eabac01875540d4fbae13` | `python scripts/s36_score_answer_quality.py results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_quality` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_quality/answer_quality.md` | 798 | `9761e8ae00befa57cd9d8b694c08fb150da9c4b4bd8d12216f4b250086278446` | `python scripts/s36_score_answer_quality.py results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_quality` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_quality/answer_quality_by_stratum.csv` | 923 | `23e78c830faecc20659ac2dc138efded1feec37da6aaaf7ec903f20621c24d27` | `python scripts/s36_score_answer_quality.py results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_quality` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_retrieval_linkage.csv` | 812 | `08b74d633d103e2bffab6014d629da85ecf12ee23f166645fae8fec414594e2c` | `python scripts/s38_answer_retrieval_linkage.py results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_retrieval_linkage.md` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_retrieval_linkage.md` | 1506 | `ac5f341347c0b99e5d9da6968ee6efbeefd5b0dcffa33d77aa7fa4af4bad1273` | `python scripts/s38_answer_retrieval_linkage.py results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_retrieval_linkage.md` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_retrieval_linkage_paired.csv` | 254 | `885337280e21ee43a6952186130c37bc882a02c5d8ab59973abddca7ff577ff8` | `python scripts/s38_answer_retrieval_linkage.py results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/answer_retrieval_linkage.md` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/qwen3_paired/qwen3_e2e_paired.csv` | 560 | `eff3977d63af8bfcc03c890db637c55892a683502329ff74981da30debd092e4` | `python scripts/s51_qwen3_e2e_paired_analysis.py results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/qwen3_paired --bootstrap 2000` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/qwen3_paired/qwen3_e2e_paired.md` | 952 | `1a6b1f60d6adbe2ff066632c50550b09605e702b16b5f2c81c43ffcb14eccdf9` | `python scripts/s51_qwen3_e2e_paired_analysis.py results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/qwen3_paired --bootstrap 2000` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/qwen3_paired/qwen3_e2e_summary.csv` | 177 | `ff434def49a539e93010aa6b3febca97913e3ad49fdac4cb2c1ef5eb56956c00` | `python scripts/s51_qwen3_e2e_paired_analysis.py results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/matched_controls/merged/qwen3_paired --bootstrap 2000` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/merged/answer_quality/answer_quality.csv` | 703 | `f734fbc6c7edad252893ca7929f4cee25fc3bd0933e87dffffcf749c1d552dab` | `python scripts/s36_score_answer_quality.py results/raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/answer_quality` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/merged/answer_quality/answer_quality.md` | 1109 | `ff3515d8997f0a951c261d6a060b3d8cf9ca7868f8d5434fab5c3f1e1ec8e5b7` | `python scripts/s36_score_answer_quality.py results/raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/answer_quality` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/merged/answer_quality/answer_quality_by_stratum.csv` | 1640 | `17c8ddd8fcd4615c6c7e83e5871adff47c1c403a50a576307a726d5e887c8982` | `python scripts/s36_score_answer_quality.py results/raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/answer_quality` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/merged/answer_retrieval_linkage.csv` | 1267 | `774e69f6188a579f341048167dcbe018d211a7ba7086ccec85f7e7a841311a66` | `python scripts/s38_answer_retrieval_linkage.py results/raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/answer_retrieval_linkage.md` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/merged/answer_retrieval_linkage.md` | 2041 | `fb4bb77cc51f4f0c88bf1f3c4b8a4e5a40b1481bdf68aa239b766ad21d3b7386` | `python scripts/s38_answer_retrieval_linkage.py results/raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/answer_retrieval_linkage.md` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/merged/answer_retrieval_linkage_paired.csv` | 487 | `16bfeff99feb413ed1d9afd68632f3f5f2db61ed96cc23c8fa03b94d52396ecc` | `python scripts/s38_answer_retrieval_linkage.py results/raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/answer_retrieval_linkage.md` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/merged/qwen3_paired/qwen3_e2e_paired.csv` | 883 | `8a1f572035773589f09daa2a32a03a61db9b048d90a180b6d8c5238be2c85072` | `python scripts/s51_qwen3_e2e_paired_analysis.py results/raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/qwen3_paired --bootstrap 2000` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/merged/qwen3_paired/qwen3_e2e_paired.md` | 1278 | `2d30fd3c236da5c54881127c66f4ac5aab21fd51e09f05b3918b3f8d7c84e11b` | `python scripts/s51_qwen3_e2e_paired_analysis.py results/raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/qwen3_paired --bootstrap 2000` | yes |
| `project/results/raw/aq_expanded_200_qwen3_e2e/merged/qwen3_paired/qwen3_e2e_summary.csv` | 241 | `749776150a357135d337835e870d2e53a6145b11384b88930edf121d2ff6e1e2` | `python scripts/s51_qwen3_e2e_paired_analysis.py results/raw/aq_expanded_200_qwen3_e2e/merged/aq_manifest_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/aq_answers_merged.jsonl results/raw/aq_expanded_200_qwen3_e2e/merged/qwen3_paired --bootstrap 2000` | yes |
| `project/results/raw/aq_fixed_kimi_rescored/answer_quality.csv` | 1364 | `b6ac6eb9b2cf10fe9303f866e3c3c84836cb538fdf82bfa89170deada16082b7` | `python scripts/s36_score_answer_quality.py results/reproducibility/aq_fixed_kimi/aq_manifest.jsonl results/reproducibility/aq_fixed_kimi/aq_answers_kimi_cached.jsonl results/raw/aq_fixed_kimi_rescored` | yes |
| `project/results/raw/aq_fixed_kimi_rescored/answer_quality.md` | 1950 | `fee5125aa29a4ebc48c0c75a59f68a9d97738c61c017a9e465ff56a7a1dfd2f2` | `python scripts/s36_score_answer_quality.py results/reproducibility/aq_fixed_kimi/aq_manifest.jsonl results/reproducibility/aq_fixed_kimi/aq_answers_kimi_cached.jsonl results/raw/aq_fixed_kimi_rescored` | yes |
| `project/results/raw/unanswerable_risk/unanswerable_risk.md` | 9223 | `c26b8c4480163435b1d8c87af0d9fdb01e49b7661d41ea3fde922af093f15341` | `python scripts/s28_eval_unanswerable_risk.py project/data_splits/eval_unans40.json project/data/pages results/raw/unanswerable_risk --topk 5` | no |
| `project/results/reproducibility/aq_fixed_kimi/answer_quality.csv` | 1364 | `b6ac6eb9b2cf10fe9303f866e3c3c84836cb538fdf82bfa89170deada16082b7` | `python scripts/s36_score_answer_quality.py results/reproducibility/aq_fixed_kimi/aq_manifest.jsonl results/reproducibility/aq_fixed_kimi/aq_answers_kimi_cached.jsonl results/reproducibility/aq_fixed_kimi` | yes |
| `project/results/reproducibility/aq_fixed_kimi/answer_quality.md` | 1950 | `fee5125aa29a4ebc48c0c75a59f68a9d97738c61c017a9e465ff56a7a1dfd2f2` | `python scripts/s36_score_answer_quality.py results/reproducibility/aq_fixed_kimi/aq_manifest.jsonl results/reproducibility/aq_fixed_kimi/aq_answers_kimi_cached.jsonl results/reproducibility/aq_fixed_kimi` | yes |
| `project/results/workshop/answers/historical/metrics.md` | 2585 | `12904e7ef2daf83b765cd26a9f59ae635f57e9629c8d769e294b2e9c3c5be253` | `python -I scripts/workshop_answers.py` | yes |
| `project/results/workshop/answers/intervention/metrics.md` | 1623 | `7106d9ca388ca1522a5fde0a2773565d8cc794a9beddf29cd71e0f37c76228e5` | `python -I scripts/workshop_intervention.py summarize` | yes |
| `project/results/workshop/answers/matched/metrics.md` | 2312 | `36c2ff7d534b3f4cd4e46fb96e9ad96d7a26dfeebbf371a5fc926c3135be0049` | `python -I scripts/workshop_answers.py` | yes |
| `project/results/workshop/answers/trained/metrics.md` | 4578 | `c60d46492b5ad4b9668c158cf1aa5beb165312ac050c832ef1f3f79800680530` | `python -I scripts/workshop_trained_reader.py summarize` | yes |
| `project/results/workshop/answers/validation/metrics.md` | 3744 | `4517f733328a6d4529948067e8c30104399a0986881c59d4d0d507bececec495` | `python -I scripts/workshop_answers.py` | yes |
| `project/results/workshop/budget/metrics.md` | 3233 | `f69c7892bf26886f06952d6977f2e57378c55bed6fed782c85427f30fb742860` | `python -I scripts/workshop_budget.py summarize` | yes |
| `project/results/workshop/controls/mm_summary.md` | 1181 | `5c71df11c5fc6a983f5a37a31011f95445712e83be750bafb779c9703011ab4f` | `python -I scripts/workshop_controls.py summarize` | yes |
| `project/results/workshop/controls/qasper_summary.md` | 2545 | `f49c21874bcdb606f7cdf2c2ac1e3eade1710a648e779dfeaa11efaa2790aa89` | `python -I scripts/workshop_controls.py summarize` | yes |
| `project/results/workshop/portability/metrics.md` | 2846 | `87b6242614e65e144d581dd52a0bc7c4739d29d7da4a0b39285e18ea9a831a84` | `python -I scripts/workshop_portability.py summarize` | yes |
| `project/results/workshop/replication/intervention/metrics.md` | 1633 | `c397bae3fe25b69751b8797135ca66c1fb892c90d17447206a39e62abc1cf3eb` | `python -I scripts/workshop_replication.py` | yes |
| `project/results/workshop/replication/metrics.md` | 2423 | `6e2bd4d6d1a849792c683e929e28bc7802339426722e088b9b0e41221d7ac2d0` | `python -I scripts/workshop_replication.py` | yes |
| `project/results/workshop/replication/validation/metrics.md` | 3754 | `35f32e60d5d2cd50ee5f05368273542687b999cb288391a728cd31294d0eaa3d` | `python -I scripts/workshop_replication.py` | yes |
| `project/results/workshop/restart/metrics.md` | 1226 | `ae7c48c455e62665eea6ef66a1c900969e64f561d4e6682f7b9f8027564dea9e` | `python -I scripts/workshop_restart.py` | yes |
| `project/results/workshop/retrieval/mm_summary.md` | 6050 | `0d40c385b66807cf61663d2cd4b31c26e7623b028bdfdce2fb2e1be72fbb6c43` | `python -I scripts/workshop_tables.py` | yes |
| `project/results/workshop/retrieval/qasper_summary.md` | 5952 | `a0922635237969773b47afd30c96ae6b55aa0399ebde4d70f8cab7fbcfa14346` | `python -I scripts/workshop_tables.py` | yes |
| `project/results/workshop/scoring/answer_quality.csv` | 1364 | `03bee6db783fa142d52abd20d7248ef475b2cb3a8e7a96aa9931860a587becc9` | `python -I scripts/s36_score_answer_quality.py results/reproducibility/aq_fixed_kimi/aq_manifest.jsonl results/reproducibility/aq_fixed_kimi/aq_answers_kimi_cached.jsonl results/workshop/scoring --single-integer` | yes |
| `project/results/workshop/scoring/answer_quality.md` | 1950 | `164ec28a9a7f1aebdad183d32e320baf0523e33108d1018ed659658d269a1159` | `python -I scripts/s36_score_answer_quality.py results/reproducibility/aq_fixed_kimi/aq_manifest.jsonl results/reproducibility/aq_fixed_kimi/aq_answers_kimi_cached.jsonl results/workshop/scoring --single-integer` | yes |
| `project/results/workshop/sensitivity/metrics.md` | 2334 | `98215bb9e2e462b780290e07ed5c2f43174fdfc688fa69595adeba4b298e893f` | `python -I scripts/workshop_sensitivity.py` | yes |
| `project/results/workshop/slots/metrics.md` | 3030 | `ce517de10e8945d3870d4b7351a4c071f1e3dfb92f571415e897d9d85baac8be` | `python -I scripts/workshop_slots.py` | yes |

## 交互式结果浏览器

| 文件 | 字节 | SHA-256 | 脚本或命令 | 离线可复算 |
|---|---:|---|---|---|
| `project/results/workshop/index.html` | 27168 | `c8487838a319f434b4f9f80c61c4da7d96e0d32c8c801b1159c765145784befa` | `python -I scripts/workshop_dashboard.py` | yes |
