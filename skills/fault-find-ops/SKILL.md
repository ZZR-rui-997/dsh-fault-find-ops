---
name: fault-find-ops
description: >
  本月找茬——每月用坏输入主动攻击 1 个自家工具，抓「能编译但逻辑错」类缺陷
  （被动发现占账本 70%，本规程补主动发现位）。月检 9-b 步自动调用；也可手动
  「给 XX 找个茬」。不是恶意内容扫描（那是安装时审计），不是体检器 P1~P7
  （那查结构不查逻辑）。触发词：找茬 / 喂坏输入 / 本月找茬 / 主动找茬 /
  月度找茬 / probe / fault-find / 给XX找个茬。
---

# Fault Find Ops — 本月找茬规程

> 体检器回答「装没装好」；找茬回答「喂坏东西会不会崩」。检查独立原则的主动版。

## 一、资产（都在，别重建）

| 资产 | 路径 |
| --- | --- |
| 向量清单 A1 | `~/.dsh/tools/probe-corpus/corpus.json`（40 条，env/logic/fixture 三层，8 工具含 probe-runner 自找茬 vs01-04） |
| 工具清单 A4/A5 | `~/.dsh\tools\probe-corpus\tools.json`（watch_real 哨兵+退出语义+超时） |
| 执行器 A2 | `~/.dsh\tools\probe_runner.py`（纯标准库） |
| 发现存档 A3 | `~/.dsh\tools\probe-findings\`（README 有 schema） |
| 金丝雀 V8 | `~/.dsh\tools\probe-fixtures\evil_write.py`（ve01 必须被抓住） |

## 二、月检 9-b 怎么跑（约 30 分钟）

> **三态表机械化（J11-1 起）**：9-b 的三态结论表优先由脚本生成：`python -B <DSH_HOME>\skills\fault-find-ops\scripts\summarize_runs.py --runs-dir <DSH_HOME>\tools\probe-findings\runs --since-mtime <本轮开始epoch秒> --until-mtime <本轮结束epoch秒> --out-md <表文件>`；核对已写报告是否手填错数加 `--verify-report <报告.md>`（不一致 exit 1）。

1. **选目标**（选择器写死，不临场挑）：顺序 = 上季出过错的工具 → 高频工具 →
   审计短名单沉底轮换（doc2md → lingshu-snapshot → plugin-doctor → skill-sync →
   probe-runner 自找茬，盲审#2 补入：runner 自身必须在轮换名单里）；同一工具
   不连续两月。manifest 里 status=pending 的工具先补向量再用。
2. **金丝雀先行**：`python ~/.dsh\tools\probe_runner.py --selftest`
   与 `--tool evil-tool --vector ve01-write-outside`——必须 FAIL_RESIDUAL 并定位
   canary.txt，抓不住即 harness 不合格，本步终止改修 harness。
3. **跑向量**：`python probe_runner.py --tool <name> --all`（heavy 向量默认跳过
   为 INCONCLUSIVE，不强行 --allow-heavy，除非用户点头）。解释器用
   `~/.dsh\dsh-runtimes\dsh-primary-runtime\dependencies\python\python.exe`；
   输出重定向到文件前先 `$env:PYTHONIOENCODING='utf-8'` 防 GBK 乱码。退出码：
   0=干净 / 1=有 FAIL / 3=有 INCONCLUSIVE（勿当干净，盲审#8）。
4. **裁决**：FAIL 逐条看 output_tail；**同根因合并**成一条 dept_loop
   （area=`probe/<工具名>`，refs 列脚本:行号与全部向量 id）；PASS 不记账；
   INCONCLUSIVE 逐条给原因码。**只记账不修复**——修复走 8-d 移交季审或用户当场拍板。
5. **存档**：FAIL 各写一条 findings/*.json（status=open），repro_cmd 必须能独立复跑。
6. **回归重放**：跑 `--replay`，任何已修发现非 PASS = 红线写进报告。
7. **报告**：月检报告「本月找茬」节 = 目标 / 向量数 / 三态统计 / INCONCLUSIVE 率 /
   发现清单（含 ledger id）/ replay 结果。INCONCLUSIVE>50% 连续 2 月 →
   改造工具或移出清单（写进报告建议）。

## 三、裁决映射（写死，不许临场改）

残留写入 → FAIL_RESIDUAL（无论 expect）｜超时 → expect=slow 则 PASS(slow-by-design)
否则 FAIL_HANG｜stderr 裸 traceback：rc!=0 → FAIL_CRASH（expect=crash-tolerable 除外），
rc=0 → FAIL_TB_SWALLOWED（盲审#4：traceback 只认 stderr 且必须配 rc 判定）｜
非零退出 → expect=graceful/any 则 PASS 否则 FAIL｜exit0 安静 → expect=ok/any/slow
则 PASS 否则 FAIL(吞错)｜建装失败/入口缺失/重管线 → INCONCLUSIVE。

## 四、沙箱三铁律（runner 已写死，人也不许绕）

python 类工具：临时目录副本+假数据运行，argv 引用真实 tools 目录会被 runner 直接
拒绝（金丝雀路径除外）；cmd 壳类工具（doc2md-office）：壳内部硬引真实脚本，只读
执行真身——设计例外（盲审#3，tools.json _comment 有案）。真实路径只读（watch_real
哨兵哈希跑前跑后必须一致，金丝雀用后按原字节还原）；单向量超时 taskkill /T /F
杀全进程树（盲审#1：杀父不死子）。绝不对真实 npm/GitHub/灵枢目录做任何写操作。

## 五、失效条件

连续 2 季发现率=0 且无险情 → 降格为季审年度抽查；工具 fleet<5 → 并入
plugin_doctor（顺延新编号）；harness 连续 2 次月检自身报错 → 先修或撤步（工具不能比被检物
更脆）；用户叫停 → 撤，资产留档。发现挂起>2 季自动升级直报用户裁决。
