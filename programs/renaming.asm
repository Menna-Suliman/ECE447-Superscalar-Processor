# Renaming test program. The final write to R0 must not affect I3.
.reg R1 4
.reg R0 10
.reg R2 2
.reg R3 6
.reg R10 8
ADDI R5 R1 3
ADDI R7 R5 1
ADD R8 R0 R7
MULI R7 R3 2
ADDI R11 R1 7
ADD R12 R11 R10
ADD R6 R12 R7
ADDI R0 R2 66
HALT
