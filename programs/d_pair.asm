# RAW and WAW hazards inside one issue pair
# Expected: R1 = 12, R2 = 192, R3 = 180
ADDI R1 Z 6
ADD R1 R1 R1
ADDI R2 R1 4
MUL R2 R2 R1
SUB R3 R2 R1
HALT
