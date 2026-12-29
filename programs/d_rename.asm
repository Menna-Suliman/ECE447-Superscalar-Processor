# R1 is written three times and read after each write
# Expected: R1 = 3, R2 = 10, R3 = 30, R4 = 27
ADDI R1 Z 5
ADD R2 R1 R1
ADDI R1 Z 20
ADD R3 R1 R2
ADDI R1 Z 3
SUB R4 R3 R1
HALT
