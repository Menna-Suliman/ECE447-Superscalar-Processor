# ECE447: dual-issue superscalar processor in Verilog

Course project, Advanced Computer Architecture, Nile University, Fall 2026. A five-stage scalar pipeline and a dual-issue core with three issue policies (A in-order, B out-of-order completion, C out-of-order issue with register renaming), checked against a Python reference model.

| Folder | Contents |
|---|---|
| rtl | Verilog source |
| tb | Self-checking testbench |
| programs | Assembly tests: main workloads, directed tests, random tests |
| scripts | Assembler and reference model, regression, stress and coverage |
| results | Metrics, cycle traces and waveforms of the last full regression |
| docs | Presentation and figures |

## 0. Quick start on Windows with ModelSim

Python 3.9+ and ModelSim (vsim on PATH) are enough. Open a terminal in this folder.

~~~powershell
python scripts/run.py
python scripts/coverage.py
python scripts/stress.py 40
vsim -do scripts/demo.do
~~~

The first command is the full regression (297 simulations, about one minute). The second checks functional coverage of those results. The third generates and checks 40 extra random programs (320 simulations, about two minutes). The last opens the renaming program as a live waveform in the ModelSim GUI. For another program or core use, for example, `vsim -do "set test bubble; set core A; do scripts/demo.do"`. Run the full regression once before opening the GUI. Only the six programs in SHOWN inside run.py also save VCD files.

run.py uses Icarus Verilog when iverilog is on PATH and ModelSim otherwise. Add `--sim modelsim` or `--sim icarus` to choose. Both gave identical cycle counts.

The rest of this guide covers the Icarus route, which also works on Windows using Ubuntu in WSL. Everything after installation works offline. Python uses only its standard library for simulation. You do not need a board, an FPGA toolchain, a paid simulator or a Python environment manager.

## 1. Get the project

Clone this repository, or download it as a ZIP from GitHub and extract it. For the Icarus route on Windows, install Ubuntu once from an administrator PowerShell.

~~~powershell
wsl --install -d Ubuntu
~~~

## 2. Install the simulator in Ubuntu

Open the Ubuntu app from Start. Paste these commands in Ubuntu, not PowerShell. A sudo password does not display as you type. If using a native Debian or Ubuntu desktop, use your actual extracted directory instead of the WSL path.

~~~bash
sudo apt update
sudo apt install -y python3 iverilog git
python3 --version
iverilog -V
vvp -V
cd /mnt/c/path/to/this/folder
ls
~~~

Use Python 3.9 or newer. The last command should show scripts and rtl. If your extracted folder is in Downloads, an example path is /mnt/c/Users/DELL/Downloads/ECE447. Put double quotes around any path containing spaces.

**Alternative for an existing native Windows installation.** If Python and Icarus are already on your Windows PATH, open PowerShell in the extracted directory. Verify with Get-Command py,iverilog,vvp. Use py -3 in place of python3 in all simulation commands. No ModelSim project file is needed.

## 3. Work as a team in Git

Each team member should use their own Git identity and make genuine, reviewable changes.

~~~bash
git pull
git add programs/d_mytest.asm
git commit -m "Add a directed test for ..."
git push
~~~

## 4. Run the smallest useful example first

~~~bash
python3 scripts/run.py --test renaming --wave
~~~

Look for nine PASS lines. S should show 13 cycles, A and B 11 each, and C and U 10 each. The other four rows are hardware variations. All rows should commit 9 instructions, including HALT. The script compiles the RTL and testbench, assembles programs/renaming.asm, runs a Python reference, starts vvp and checks the simulation. A failure stops the command with a specific diagnostic.

Open build/demo/evidence.html from Windows File Explorer. Select S5 and S6. For the renamed case, at the edge labeled 55 ns the two PCs are 1 and 3. PC 3 is the fourth instruction. Two physical tags, 33 and 35, keep the old and new R7 values separate.

## 5. Run the full regression

~~~bash
python3 scripts/run.py
~~~

Wait for **297 checked simulations**. A full run refreshes results/metrics.csv, results/evidence.html, the cycle traces, expected-state files and selected VCD waveforms. A single-program run writes to build/demo instead and leaves the full results intact. Close Excel before rerunning if it has locked the CSV.

| Program | Scalar | A | B | C | Commits |
|---|---:|---:|---:|---:|---:|
| dependency | 21 | 13 | 13 | 13 | 13 |
| renaming | 13 | 11 | 11 | 10 | 9 |
| bubble | 106 | 118 | 111 | 99 | 77 |
| array1 | 580 | 581 | 581 | 452 | 322 |
| array2 | 388 | 389 | 389 | 324 | 258 |
| array4 | 324 | 341 | 341 | 292 | 226 |

S is the five-stage scalar pipeline. A issues and completes in order. B issues in order and permits out-of-order completion. C permits out-of-order issue and completion with renaming. U is a separate unrenamed out-of-order comparison for the renaming program. C4 and C16 change the default window of eight to four and sixteen entries. C1i uses one integer ALU and C4i uses four. Every superscalar run commits in order.

For the ideal one-cycle schedules, run the following separately. The dependency program has three units available and the renaming program has four. The RTL still issues at most two operations per cycle.

~~~bash
python3 scripts/ideal.py
~~~

## 6. Capture the report figures

Open **results/evidence.html** after the full run. It is a local page with no server. Select S1 through S8 at the top. The first seven plots come directly from the VCD, sampled just before each rising edge. The last table comes from metrics.csv. They show your own new run after the regression has succeeded. The Word report already contains reference plots and a summary in the correct positions. Keep the diagrams and charts unless your design changes.

1. Maximize the browser. Zoom so the plot and all signal names fit. Press Windows + Shift + S and draw around the plot. Keep the cycle labels and signal names. Save each PNG using its S number.
2. In Word, open the report and save a working copy. Select the matching plot. Use **Picture Format > Change Picture > From a File**, or delete the old plot and use Insert > Pictures. Keep the picture inline and preserve its aspect ratio. Do not append a second copy of the same figure.
3. Keep the caption beneath each plot. If using GTKWave instead of the supplied plots, revise the note at the bottom of section 8 to describe continuous simulator waveforms and remove the blue-band reference.
4. S8 is already a native table. Keep it editable. For a terminal screenshot, insert the last PASS lines and the final count immediately below Table 16 in section 14. Label it “Regression log for all 297 checked simulations.” A terminal capture is optional if the editable table and CSV are sufficient.
5. If the RTL changes, check the numbers again and update the affected text, figures and presentation. Refresh the document layout before exporting as PDF.

| Capture | Word location | VCD file in results | Signals under check > dut | What must be visible |
|---|---|---|---|---|
| S1 | §8, p. 11, Figure 3 | d_load_use_S.vcd | load_use, issue0, ip0, wb, we, waddr, wdata | At 45 ns load_use = 1. At 85 ns the store writes 118 to address 2. |
| S2 | §8, p. 12, Figure 4 | dependency_A.vcd | issue0, ip0, unit0, issue1, ip1, unit1 | At 45 ns both issue enables are high. PCs 0 and 1 use integer 0 and FP. |
| S3 | §9, p. 12, Figure 5 | d_completion_A.vcd | finish0, fp0, finish1, fp1, ret0, rp0, ret1, rp1 | At 75 ns both operations complete. |
| S4 | §9, p. 13, Figure 6 | d_completion_B.vcd | Same as S3 | At 55 ns PC 1 completes early. At 85 ns PCs 0 and 1 retire together. |
| S5 | §9, p. 13, Figure 7 | renaming_U.vcd | issue0, ip0, tag0, issue1, ip1, tag1 | At 55 ns only PC 1 issues. PC 3 waits until 75 ns. |
| S6 | §10, p. 14, Figure 8 | renaming_C.vcd | Same as S5 | At 55 ns PCs 1 and 3 issue together with tags 33 and 35. |
| S7 | §10, p. 14, Figure 9 | d_taken_C.vcd | blocked, redirect, valid, fetch, issue0, ip0, we | Redirect at 55 ns, PC 3 issues at 85 ns. No memory write. |
| S8 | §14, p. 19, Table 16 | metrics.csv and terminal | No wave signals | PASS count and the six main cycle comparisons. |

These are suggested evidence locations. The brief requires waveform analysis without prescribing eight screenshots. The page numbers refer to the included PDF. The section numbers are more reliable after edits.

## 7. Show a real simulator waveform during the demo

On Ubuntu with a working graphical desktop or WSLg, install GTKWave if needed. From the project root run the following.

~~~bash
sudo apt install -y gtkwave
gtkwave results/renaming_C.vcd
~~~

Expand check, click dut, select the S6 signals in the list and click Append. Add clk and rst. Set buses to unsigned decimal and choose Zoom Full. The testbench uses a 10 ns clock, with the first active rising edge at 25 ns. Place the marker just BEFORE 55 ns, for example 54.9 ns, because the scheduler recomputes after the rising edge. At 64.9 ns, inspect the older reader at PC 2. Then compare with renaming_U.vcd. A disabled lane can show stale values. Always read issue, finish and ret first.

If GTKWave cannot open a display, use the generated HTML for the samples and open the VCD in a native Windows GTKWave installation for continuous waveforms. The page is a view of recorded data. Run the simulator live as well.

## 8. Read or modify the code

| File | Start here to understand |
|---|---|
| rtl/isa.vh and rtl/units.v | Operation codes, integer and FP behavior, pair dependency comparisons and addressing |
| rtl/scalar.v | Decode interlock, MEM and WB forwarding, taken branch and write-back |
| rtl/superscalar.v | Allocation, tag mapping, pending register mask, wakeup, select, result bypass and retirement |
| tb/check.v | Clock, initial images, retirement checks, store checks, counters and trace generation |
| programs/*.asm | Inputs, code and labels. Start with dependency.asm and renaming.asm. |
| scripts/model.py | Assembler and independent sequential reference semantics |
| scripts/run.py | Configurations, single-command regression and metrics |
| scripts/waves.py | Rising-edge VCD sampling and browser evidence |
| scripts/stress.py | Random programs with loops, aliasing addresses and dense register reuse |
| scripts/coverage.py | Functional coverage table and pass/fail check |
| docs/ideal_schedules.txt | Ideal schedules of both programs, excluding HALT |

For a small experiment, copy programs/renaming.asm to programs/mytest.asm. Change .reg R3 6 to .reg R3 9. Run python3 scripts/run.py --test mytest --wave. R7 should finish at 18, R6 at 37 and R8 should stay 18. Check build/mytest/regs.hex. Lines start at slot 0, so R6 is line 7. The file is the golden expectation. PASS confirms the simulated result matches. Move the temporary program outside programs/ before reproducing the original 297-run count.

Trace columns use zero-based PCs. The idle marker is 999. Unit codes 0, 1, 2 and 3 denote the two integer units, FP and LSU. A stall code of 1 means data, 2 means resource, 3 means redirect. The same-cycle issue and retire signals typically refer to different instructions.

Optional tooling is separate from simulation. With Yosys or yowasp-yosys on PATH, python3 scripts/check_rtl.py repeats structural checks. The optional figure and report generators use matplotlib, PyMuPDF and python-docx. Run python3 scripts/figures.py to refresh the plots in docs. scripts/generate.py rebuilds the supplied directed, array and random programs and overwrites edits to those files.

## 9. Rehearse the 15-minute presentation

The slides with speaker notes are in docs/ECE447_Presentation.pptx. Fill in the team names on slide 1. The timing of each slide is at the start of its notes.

| Time | Demonstration |
|---|---|
| 0–2 min | State the design goal. Show Figure 1 and Figure 2 and explain both issue slots. |
| 2–4 min | Distinguish issue from completion and commit. Explain how RAW, WAR and WAW arise. |
| 4–7 min | Walk through the renaming program. Show P33 versus P35. Predict R8 = 18 and R6 = 31. |
| 7–10 min | Run python3 scripts/run.py --test renaming --wave live. Open build/demo/renaming_C.vcd. Compare with U using S5 and S6. |
| 10–12 min | Show the taken-branch trace and the full regression count. Explain the golden model. |
| 12–14 min | Compare array1 and array4. Explain why lower instruction count can beat higher IPC. |
| 14–15 min | Discuss the eight-entry window, the conservative store rule and the limits of cycle-only measurements. |

## Troubleshooting

- No such file scripts/run.py means you are in the wrong directory. Use pwd and ls and enter the folder containing scripts.
- Missing iverilog or vvp means the simulator is absent in this shell. Install it in the same Ubuntu environment where you run Python.
- If a test fails, check the first failing policy, PC and expected value. A previous metrics file can remain after a failed run. Only use a refreshed report after the final success line.
- If you ran only one test, inspect build/demo. A full run writes results. Use the full run for S8.

## References

1. J. E. Smith and G. S. Sohi, "The microarchitecture of superscalar processors," Proceedings of the IEEE, vol. 83, no. 12, pp. 1609-1624, 1995. https://doi.org/10.1109/5.476078
2. IEEE Standard for Floating-Point Arithmetic, IEEE Std 754-2019, 2019. https://doi.org/10.1109/IEEESTD.2019.8766229
3. K. C. Yeager, "The MIPS R10000 superscalar microprocessor," IEEE Micro, vol. 16, no. 2, pp. 28-40, Apr. 1996. https://www.csa.iisc.ac.in/~arkapravab/courses/paper_reading/p4_mips_r10k.pdf
4. R. M. Tomasulo, "An efficient algorithm for exploiting multiple arithmetic units," IBM Journal of Research and Development, vol. 11, no. 1, pp. 25-33, 1967. https://doi.org/10.1147/rd.111.0025
5. J. E. Smith and A. R. Pleszkun, "Implementing precise interrupts in pipelined processors," IEEE Transactions on Computers, vol. 37, no. 5, pp. 562-573, 1988. https://doi.org/10.1109/12.4607
6. Icarus Verilog documentation. https://steveicarus.github.io/iverilog/usage/index.html
