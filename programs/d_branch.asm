# One taken branch and one not-taken branch
# Expected: R1 = 5, R2 = 5, R3 = 0, R4 = 8, R5 = 12
ADDI R1 Z 5
ADDI R2 Z 5
BEQ R1 R2 skip
ADDI R3 Z 99
skip: ADDI R4 Z 8
BEQ R1 R4 end
ADDI R5 Z 12
end: HALT
