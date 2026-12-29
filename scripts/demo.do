# Live waveform in the ModelSim GUI. Run scripts/run.py once first, then from
# the project root:   vsim -do scripts/demo.do
# Another program or core:
#   vsim -do "set test bubble; set core A; do scripts/demo.do"
if {![info exists test]} {set test renaming}
if {![info exists core]} {set core C}
array set policy {S -1 A 0 B 1 C 2 U 3}
cd build/run/$core/$test
vsim -onfinish stop -voptargs=+acc -lib ../lib -gPOLICY=$policy($core) -gW=8 -gNINT=2 check
add wave /check/clk /check/rst
add wave -radix unsigned /check/cycles
foreach {group signals} {
  Issue      {issue0 ip0 unit0 tag0 issue1 ip1 unit1 tag1}
  Completion {finish0 fp0 finish1 fp1}
  Commit     {ret0 rp0 rv0 ret1 rp1 rv1}
  Control    {fetch redirect stall we waddr wdata halted}
} {
  foreach s $signals {add wave -expand -group $group -radix unsigned /check/dut/$s}
}
run -all
view wave
wave zoom full
