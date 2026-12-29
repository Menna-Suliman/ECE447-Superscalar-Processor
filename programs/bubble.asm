# Bubble-sort compare-and-swap loop. One inner pass. Word addressing.
.mem 0 5 1 4 2 8 8 -3 10
.reg R4 7
L2: ADDI R3 R7 0
LOAD R8 R3 0
ADDI R3 R3 1
LOAD R9 R3 0
BLE R8 R9 L3
ADDI R3 R7 0
STORE R9 R3 0
ADDI R3 R3 1
STORE R8 R3 0
ADDI R5 R5 1
L3: ADDI R6 R6 1
ADDI R7 R7 1
BLT R6 R4 L2
HALT
